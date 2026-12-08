import json
import os
from pathlib import Path
import tempfile
import sqlite3
from contextlib import closing
import threading
import unittest
from unittest.mock import patch
import urllib.request
import urllib.error

import economy
import history
import codex_reader
import project_index
import desktop

class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.env = patch.dict(os.environ, {"CODEX_ECONOMY_HOME": str(self.root / "state")})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(self.temp.cleanup)

    def jsonl(self, name, rows):
        path = self.root / name
        path.write_text("\n".join(json.dumps(x) for x in rows), encoding="utf-8")
        return path

    def codex(self, answer="old answer"):
        return self.jsonl("rollout.jsonl", [
            {"type": "session_meta", "payload": {"id": "test-codex-id", "cwd": str(self.root)}},
            {"type": "event_msg", "payload": {"type": "user_message", "message": "Fix this"}},
            {"type": "event_msg", "payload": {"type": "agent_message", "message": answer}},
            {"type": "response_item", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": answer}]}},
            {"type": "response_item", "payload": {"type": "message", "role": "developer", "content": [{"type": "input_text", "text": "hidden instructions"}]}}
        ])

    def test_codex_refresh_preserves_studio_turns(self):
        path = self.codex()
        before = path.read_bytes()
        identifier = history.store_import(history.parse_codex(path), "Account A")
        history.add_message(identifier, "user", "Continue this")
        history.add_message(identifier, "assistant", "New answer", "groq/test")
        history.update_chat(identifier, str(self.root), "Keep this decision.")
        self.assertEqual(len(history.get_chat(identifier)["imported"]), 2)
        self.assertEqual(path.read_bytes(), before)
        newpath = self.codex("refreshed source")
        self.assertEqual(history.store_import(history.parse_codex(newpath), "Account A"), identifier)
        c = history.get_chat(identifier)
        self.assertEqual(c["imported"][-1]["text"], "refreshed source")
        self.assertEqual(c["messages"][-1]["text"], "New answer")
        self.assertEqual(c["notes"], "Keep this decision.")
        self.assertIn("refreshed source", history.context(identifier, "Next step"))
        self.assertEqual(history.native_command(identifier), (["codex", "resume", "test-codex-id"], str(self.root)))

    def test_native_title_and_injected_context_repair(self):
        path=self.jsonl("rollout.jsonl",[
            {"type":"session_meta","payload":{"id":"real-thread","cwd":str(self.root)}},
            {"type":"event_msg","payload":{"type":"user_message","message":"<environment_context><cwd>private</cwd></environment_context>","kind":"environment_context"}},
            {"type":"response_item","payload":{"type":"message","role":"user","content":[{"type":"input_text","text":"<environment_context>private</environment_context>"}]}},
            {"type":"response_item","payload":{"type":"message","role":"user","content":[{"type":"input_text","text":"Fix the actual project"}]}},
            {"type":"response_item","payload":{"type":"message","role":"assistant","content":[{"type":"output_text","text":"Actual answer"}]}}
        ])
        self.jsonl("session_index.jsonl",[
            {"id":"real-thread","thread_name":"Old title"},
            {"id":"real-thread","thread_name":"Correct native title","updated_at":"2026-12-01T10:00:00Z"}])
        record=history.parse_codex(path)
        self.assertEqual([m["text"] for m in record["messages"]],["Fix the actual project","Actual answer"])
        identifier=history.store_import(record)
        history.add_message(identifier,"assistant","Studio continuation")
        history.update_chat(identifier,str(self.root),"Keep notes")
        with patch.dict(os.environ,{"CODEX_HOME":str(self.root)}):
            result=history.repair_codex_history()
        self.assertEqual(result["repaired"],1)
        c=history.get_chat(identifier)
        self.assertEqual(c["title"],"Correct native title")
        self.assertEqual(c["messages"][-1]["text"],"Studio continuation")
        self.assertEqual(c["notes"],"Keep notes")
        self.assertEqual(history.visible_text("<environment_context>scaffold</environment_context>\nActual task"),"Actual task")

    def test_context_only_session_is_not_a_chat(self):
        path=self.jsonl("empty.jsonl",[
            {"type":"session_meta","payload":{"id":"empty"}},
            {"type":"response_item","payload":{"type":"message","role":"user","content":[{"type":"input_text","text":"<environment_context>nothing</environment_context>"}]}}
        ])
        with self.assertRaises(ValueError):
            history.parse_codex(path)

    def test_native_scan_all_pages_including_old_and_archived(self):
        home=self.root/"codex"
        active=home/"sessions"
        archived=home/"archived_sessions"
        active.mkdir(parents=True)
        archived.mkdir()
        for i in range(75):
            target=(archived if i<10 else active)/("rollout-"+str(i)+".jsonl")
            rows=[{"type":"session_meta","payload":{"id":"session-"+str(i),"cwd":str(self.root)}},
                  {"type":"event_msg","payload":{"type":"user_message","message":"Actual task "+str(i)}}]
            target.write_text("\n".join(json.dumps(r) for r in rows),encoding="utf-8")
            os.utime(target,(100000+i,100000+i))
        (active/"invalid.jsonl").write_text("{}",encoding="utf-8")
        with patch.dict(os.environ,{"CODEX_HOME":str(home)}):
            first=history.scan_native("Codex",limit=60)
            self.assertEqual(first["total"],76)
            self.assertEqual(first["next_offset"],60)
            self.assertEqual(first["reasons"],{"unsupported metadata":1})
            second=history.scan_native("Codex",limit=60,offset=first["next_offset"])
            self.assertIsNone(second["next_offset"])
        self.assertEqual(len(history.list_chats()),75)
        self.assertTrue(any(x["native_id"]=="session-0" for x in history.list_chats()))

    def test_codex_oversized_tool_record_does_not_discard_whole_chat(self):
        path=self.jsonl("large.jsonl",[
            {"type":"session_meta","payload":{"id":"large"}},
            {"type":"event_msg","payload":{"type":"user_message","message":"Original task"}},
            {"type":"response_item","payload":{"type":"function_call_output","output":"x"*4000}},
            {"type":"event_msg","payload":{"type":"agent_message","message":"Actual answer"}}])
        with patch.object(history,"MAX_LINE",1024):
            record=history.parse_codex(path)
        self.assertTrue(record["partial"])
        self.assertEqual([x["text"] for x in record["messages"]],["Original task","Actual answer"])

    def test_catalog_stable_ids_and_projection_recovery(self):
        home=self.root/"codex"
        active=home/"sessions"
        active.mkdir(parents=True)
        for i in range(2):
            rows=[{"type":"session_meta","payload":{"id":"shared-rollout-id"}},
                  {"type":"event_msg","payload":{"type":"user_message","message":"Real question "+str(i)}}]
            (active/("rollout-"+str(i)+".jsonl")).write_text("\n".join(json.dumps(r) for r in rows),encoding="utf-8")
        state=home/"state_5.sqlite"
        with closing(sqlite3.connect(state)) as db, db:
            db.execute("CREATE TABLE threads(id TEXT,rollout_path TEXT,title TEXT,cwd TEXT,source TEXT,updated_at INTEGER)")
            db.executemany("INSERT INTO threads VALUES(?,?,?,?,?,?)",[
                ("thread-"+str(i),str(active/("rollout-"+str(i)+".jsonl")),"Title "+str(i),str(self.root),"vscode",1700000000+i) for i in range(2)]+[
                ("thread-projected","","Projected chat",str(self.root),"vscode",1700000003),
                ("thread-missing","","Missing chat",str(self.root),"vscode",1700000004)])
        with closing(sqlite3.connect(home/"thread_history_1.sqlite")) as db, db:
            db.execute("CREATE TABLE thread_items(thread_id TEXT,rollout_ordinal INTEGER,item_type TEXT,item_json TEXT)")
            db.executemany("INSERT INTO thread_items VALUES(?,?,?,?)",[
                ("thread-projected",1,"userMessage",json.dumps({"type":"userMessage","content":[{"type":"text","text":"Projected question"}]})),
                ("thread-projected",2,"agentMessage",json.dumps({"type":"agentMessage","text":"Projected answer"})),
                ("thread-projected",3,"commandExecution",json.dumps({"type":"commandExecution","text":"Do not import"}))])
        before=state.read_bytes()
        with patch.dict(os.environ,{"CODEX_HOME":str(home)}):
            result=history.scan_native("Codex")
            self.assertEqual(set(result["identities"]),{"thread-0","thread-1"})
            self.assertEqual(len(history.list_chats()),2)
            result=history.recover_projection()
            self.assertEqual(result["recovered"],1)
            report=history.catalog_report()
            self.assertEqual(report["catalog_count"],4)
            self.assertEqual(report["matched"],3)
            self.assertEqual(report["missing"][0]["id"],"thread-missing")
            projected=next(c for c in history.list_chats() if c["native_id"]=="thread-projected")
            chat=history.get_chat(projected["id"])
            self.assertTrue(chat["partial"])
            self.assertEqual([m["text"] for m in chat["imported"]],["Projected question","Projected answer"])
            self.assertEqual(history.repair_codex_history()["visible"],3)
        self.assertEqual(before,state.read_bytes())

    def test_duplicate_rollout_files_are_not_distinct_threads(self):
        home=self.root/"codex"
        active=home/"sessions"
        active.mkdir(parents=True)
        for i in range(2):
            rows=[{"type":"session_meta","payload":{"id":"same-thread"}},
                  {"type":"event_msg","payload":{"type":"user_message","message":"Question "+str(i)}}]
            p=active/("rollout-"+str(i)+".jsonl")
            p.write_text("\n".join(json.dumps(r) for r in rows),encoding="utf-8")
            os.utime(p,(100000+i,100000+i))
        with patch.dict(os.environ,{"CODEX_HOME":str(home)}):
            r=history.scan_native("Codex")
            self.assertEqual(r["imported"],2)
            self.assertEqual(len(set(r["identities"])),1)
            c=history.get_chat(history.list_chats()[0]["id"])
            self.assertEqual(c["imported"][0]["text"],"Question 1")

    def test_completed_lifecycle_records(self):
        p=self.jsonl("modern.jsonl",[
            {"type":"session_meta","payload":{"id":"modern"}},
            {"type":"event_msg","payload":{"type":"item_completed","item":{"type":"UserMessage","id":"u","content":[{"type":"text","text":"Real user"}]}}},
            {"type":"event_msg","payload":{"type":"item_completed","item":{"type":"AgentMessage","id":"a","text":"Real answer"}}}])
        self.assertEqual([m["text"] for m in history.parse_codex(p)["messages"]],["Real user","Real answer"])

    def test_account_separation(self):
        record = history.parse_codex(self.codex())
        self.assertNotEqual(history.store_import(record, "A"), history.store_import(record, "B"))
        self.assertEqual(len(history.list_chats()), 2)

    def test_claude_code_visible_messages_only(self):
        path = self.jsonl("claude.jsonl", [
            {"type": "user", "sessionId": "session-one", "cwd": str(self.root), "message": {"content": "Hello"}},
            {"type": "assistant", "sessionId": "session-one", "message": {"content": [{"type": "thinking", "thinking": "private"}, {"type": "text", "text": "Hi"}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ignore"}]}},
            {"type": "assistant", "isSidechain": True, "message": {"content": "ignore"}}
        ])
        record = history.parse_claude_code(path)
        self.assertEqual([m["text"] for m in record["messages"]], ["Hello", "Hi"])
        identifier = history.store_import(record)
        self.assertEqual(history.native_command(identifier)[0], ["claude", "--resume", "session-one"])

    def test_claude_json_and_chatgpt_branch(self):
        path = self.root / "export.json"
        path.write_text(json.dumps([{"uuid":"claude-one", "name":"My project", "chat_messages":[{"sender":"human","text":"Hello"},{"sender":"assistant","text":"Reply"}]}]), encoding="utf-8")
        self.assertEqual(history.import_export(path, "Claude", "A")["imported"], 1)
        path.write_text(json.dumps([{"id":"chat-one","current_node":"b","mapping":{
            "a":{"parent":None,"message":{"author":{"role":"user"},"content":{"parts":["Hello"]}}},
            "b":{"parent":"a","message":{"author":{"role":"assistant"},"content":{"parts":["Reply"]}}},
            "c":{"parent":"a","message":{"author":{"role":"assistant"},"content":{"parts":["Other branch"]}}}
        }}]), encoding="utf-8")
        self.assertEqual(history.import_export(path, "ChatGPT", "B")["imported"], 1)
        c = next(c for c in history.list_chats() if c["source"] == "ChatGPT")
        self.assertEqual([m["text"] for m in history.get_chat(c["id"])["imported"]], ["Hello", "Reply"])

    def test_long_context_recalls_old_relevant_messages(self):
        identifier = history.create_chat("Long running project")
        history.add_message(identifier, "user", "Why is frobnicator configured on port 6319?")
        history.add_message(identifier, "assistant", "The frobnicator uses a pinned legacy endpoint.")
        for n in range(25):
            history.add_message(identifier, "user", "Unrelated message " + str(n) + " " + "x"*600)
        result = history.context_details(identifier,"Fix frobnicator",max_chars=8000)
        self.assertIn("pinned legacy endpoint",result["prompt"])
        self.assertLessEqual(result["characters"],8000)
        self.assertGreater(result["omitted_messages"],0)
        self.assertIn("Unrelated message 24",result["prompt"])

    def test_refresh_native_preserves_new_turns(self):
        p=self.codex()
        identifier=history.store_import(history.parse_codex(p),"Personal")
        history.add_message(identifier,"assistant","Studio continuation")
        self.codex("New native response")
        c=history.refresh_native(identifier)
        self.assertEqual(c["imported"][-1]["text"],"New native response")
        self.assertEqual(c["messages"][-1]["text"],"Studio continuation")
        handoff=history.native_handoff(identifier)
        self.assertIn("Studio continuation",handoff)
        self.assertNotIn("New native response",handoff)

    def test_queue_requires_budget_and_official_uuid(self):
        app=desktop.Application()
        p=self.codex()
        record=history.parse_codex(p)
        record["native_id"]="11111111-2222-3333-4444-555555555555"
        identifier=history.store_import(record)
        with self.assertRaises(ValueError):
            app.dispatch({"action":"queue-handoff","id":identifier,"message":"Reviewed","confirm":True})
        app.dispatch({"action":"grant","calls":1,"confirm":True})
        with patch.object(economy,"quota_status",return_value={"allowed":True}), patch.object(history.shutil,"which",return_value="codex"), patch.object(history.subprocess,"run") as call:
            call.return_value.returncode=0
            self.assertTrue(app.dispatch({"action":"queue-handoff","id":identifier,"message":"Reviewed","confirm":True})["queued"])
            self.assertEqual(call.call_args.args[0],["codex","queue","--thread",record["native_id"],"--message","Reviewed"])
        self.assertEqual(app.premium_left,0)

    def test_context_limit_and_local_deletion(self):
        identifier = history.create_chat("Test")
        for _ in range(5):
            history.add_message(identifier, "user", "a" * 10000)
        self.assertLessEqual(len(history.context(identifier, "Next", max_chars=5000)), 5000)
        history.delete_chat(identifier)
        self.assertEqual(history.list_chats(), [])

    def test_local_scan(self):
        path = self.codex()
        original = path.read_bytes()
        result = history.scan_native("Codex", "A", directory=self.root)
        self.assertEqual(result["imported"], 1)
        self.assertEqual(path.read_bytes(), original)

    def test_project_suggestions(self):
        (self.root / "calculator.py").write_text("def calculate(): return 1\n", encoding="utf-8")
        (self.root / "other.py").write_text("x = 0\n", encoding="utf-8")
        (self.root / ".env").write_text("secret", encoding="utf-8")
        files = project_index.suggest(self.root, "Fix calculator")
        self.assertEqual(files[0]["path"], "calculator.py")
        self.assertNotIn(".env", [f["path"] for f in files])

    def test_native_list_pagination_and_account_scope(self):
        with patch.object(codex_reader, "Reader") as reader:
            rpc = reader.return_value.__enter__.return_value
            rpc.call.return_value = {"data":[{"id":"thread-a","name":"Existing","cwd":"/project"}],"nextCursor":"page2"}
            first = codex_reader.list_threads(search="Existing", archived=True)
            self.assertEqual(first["next_cursor"], "page2")
            self.assertEqual(first["threads"][0]["id"], "thread-a")
            self.assertTrue(rpc.call.call_args.args[1]["currentAccountOnly"])
            self.assertTrue(rpc.call.call_args.args[1]["archived"])
            self.assertEqual(rpc.call.call_args.args[1]["searchTerm"],"Existing")
            rpc.call.return_value = {"data":[],"nextCursor":"page2"}
            self.assertIsNone(codex_reader.list_threads(cursor="page2")["next_cursor"])

    def test_live_quota_parser(self):
        sample = {"rateLimits":{"primary":{"usedPercent":20,"windowDurationMins":300,"resetsAt":1200},
                                "secondary":{"usedPercent":40,"windowDurationMins":10080,"resetsAt":1000+86400*3}}}
        self.assertEqual(codex_reader.quota_from_reply(sample, now=1000), (60, 80, 3))
        with self.assertRaises(ValueError):
            codex_reader.quota_from_reply({"rateLimits":{}}, now=1000)

    def test_app_premium_allowance_is_not_reset_per_request(self):
        app = desktop.Application()
        app.dispatch({"action":"grant","calls":2,"confirm":True})
        def spend(router):
            router.premium_left -= 1
            return router.premium_left
        self.assertEqual(app.routed({"mode":"smart"}, spend), 1)
        self.assertEqual(app.routed({"mode":"smart"}, spend), 0)
        with self.assertRaises(ValueError):
            app.dispatch({"action":"grant","calls":3,"confirm":False})

    def test_app_history_continuation_and_plan_apply(self):
        app = desktop.Application()
        root = str(self.root)
        identifier = history.create_chat("Work", root)
        (self.root / "app.py").write_text("x = 1\n", encoding="utf-8")
        with patch("smart.Router.run", return_value="Continue with x") as run:
            history.add_message(identifier,"assistant","Old project context")
            app.dispatch({"action":"chat","id":identifier,"task":"Continue","mode":"free"})
            self.assertIn("Old project context", run.call_args.args[0])
        def result(router, prompt, validate=None, task_hint=None, **kwargs):
            return validate('{"edits":[{"path":"app.py","content":"x = 2\\n"}]}')
        with patch("smart.Router.run", autospec=True, side_effect=result):
            p = app.dispatch({"action":"plan","id":identifier,"task":"Set x","files":["app.py"],"mode":"free"})
        self.assertEqual((self.root / "app.py").read_text(), "x = 1\n")
        reopened = desktop.Application()
        self.assertEqual(reopened.dispatch({"action":"plans","id":identifier})["plans"][0]["id"],p["plan"])
        self.assertIn("+x = 2", reopened.dispatch({"action":"plan-read","id":identifier,"plan":p["plan"]})["diff"])
        with self.assertRaises(ValueError):
            app.dispatch({"action":"apply","id":identifier,"plan":p["plan"]})
        app.dispatch({"action":"apply","id":identifier,"plan":p["plan"],"confirm":True})
        self.assertEqual((self.root / "app.py").read_text(), "x = 2\n")
        self.assertIn("applied changes", history.get_chat(identifier)["messages"][-1]["text"])
        self.assertTrue(reopened.dispatch({"action":"plan-read","id":identifier,"plan":p["plan"]})["applied"])

    def test_local_server_requires_token_and_origin(self):
        server = desktop.make_server()
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            url = "http://" + server.host
            def call(token, origin):
                req = urllib.request.Request(url + "/api", data=b'{"action":"list"}',
                    headers={"Content-Type":"application/json","Origin":origin,"X-Economy-Token":token})
                return urllib.request.urlopen(req, timeout=5)
            for token, origin in [("bad",url),(server.token,"https://other.invalid")]:
                with self.assertRaises(urllib.error.HTTPError) as error:
                    call(token, origin)
                self.assertEqual(error.exception.code, 403)
            with call(server.token,url) as response:
                self.assertEqual(json.load(response)["premium"],0)
            with urllib.request.urlopen(url,timeout=5) as response:
                html = response.read().decode()
                self.assertIn('id="conversation"', html)
                self.assertIn("optgroup", html)
                self.assertNotIn(server.token, html)
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=5)

if __name__ == "__main__":
    unittest.main()
