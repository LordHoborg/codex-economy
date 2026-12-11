import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch, MagicMock

import desktop
import history
import integrations
import native_runtime
import tool_gateway

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.home=self.root/"home"
        self.home.mkdir()
        self.codex=self.home/".codex"
        self.codex.mkdir()
        self.workspace=self.root/"project"
        self.workspace.mkdir()
        self.env=patch.dict(os.environ,{"CODEX_ECONOMY_HOME":str(self.root/"state"),"CODEX_HOME":str(self.codex)})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.hp=patch.object(Path,"home",return_value=self.home)
        self.hp.start()
        self.addCleanup(self.hp.stop)
        self.identifier=history.create_chat("Test project",str(self.workspace))
        self.native_id="12345678-1234-1234-1234-123456789abc"

    def test_inventory_is_passive_and_never_returns_credentials(self):
        (self.codex/"auth.json").write_text('{"token":"never-read-this"}')
        (self.codex/"config.toml").write_text('[mcp_servers.github]\ncommand="fixture"\nenv={TOKEN="do-not-return"}\n')
        (self.codex/"AGENTS.md").write_text("Project memory fixture",encoding="utf-8")
        (self.home/".ssh").mkdir()
        (self.home/".ssh"/"config").write_text("Host my-vps\n HostName example.test\n IdentityFile ~/.ssh/private\nHost *\n")
        with patch.object(integrations.subprocess,"run") as run:
            result=integrations.inventory(str(self.workspace))
            run.assert_not_called()
        self.assertEqual(result["global_config"]["mcp"],["github"])
        self.assertEqual(result["ssh_aliases"],["my-vps"])
        self.assertIn("Codex global instructions",[m["label"] for m in result["memory"]])
        self.assertNotIn("do-not-return",json.dumps(result))
        self.assertNotIn("never-read-this",json.dumps(result))
        self.assertEqual(integrations.preview_memory("Codex global instructions")["text"],"Project memory fixture")
        with self.assertRaises(ValueError):
            integrations.preview_memory("auth.json")

    def test_ssh_history_and_explicit_probe(self):
        sessions=self.codex/"sessions"
        sessions.mkdir()
        path=sessions/"rollout.jsonl"
        rows=[{"type":"response_item","payload":{"type":"function_call","name":"exec_command","arguments":json.dumps({"cmd":"ssh -i private-key user@example.test echo secret"})}},
              {"type":"response_item","payload":{"type":"function_call_output","output":"ssh other.example"}}]
        path.write_text("\n".join(json.dumps(row) for row in rows),encoding="utf-8")
        chat={"source":"Codex","native_id":self.native_id,"locator":str(path)}
        self.assertEqual(integrations.ssh_history(chat),["user@example.test"])
        self.assertIsNone(integrations.ssh_target("sshpass -p secret ssh root@example.test"))
        self.assertEqual(integrations.ssh_profile_hint("ssh -p 2222 user@example.test 'cd /opt/project && git status'","user@example.test"),{"target":"user@example.test","port":2222,"root":"/opt/project"})
        with patch.object(integrations.shutil,"which",return_value="ssh"),patch.object(integrations.subprocess,"run",return_value=MagicMock(returncode=0,stdout=b"economy-studio-ok")) as run:
            self.assertTrue(integrations.probe_ssh("user@example.test",chat)["ok"])
            args=run.call_args.args[0]
            self.assertIn("StrictHostKeyChecking=yes",args)
            self.assertIn("BatchMode=yes",args)
            self.assertNotIn("private-key",args)
            self.assertNotIn("secret",args)
            with self.assertRaises(ValueError):
                integrations.probe_ssh("unlisted.example",chat)

    def test_gateway_requires_approval_and_limits_paths(self):
        (self.workspace/"main.py").write_text("answer=42",encoding="utf-8")
        app=desktop.Application()
        p={"tool":"read_file","path":"main.py"}
        with self.assertRaises(ValueError):
            app.dispatch({"action":"tool-execute","id":self.identifier,"proposal":p})
        self.assertEqual(app.dispatch({"action":"tool-execute","id":self.identifier,"proposal":p,"confirm":True})["text"],"answer=42")
        for invalid in [{"tool":"shell","command":"echo bad"},{"tool":"read_file","path":"../outside.py"},{"tool":"read_file","path":".env"},{"tool":"git_status","command":"anything"}]:
            with self.assertRaises(ValueError):
                tool_gateway.validate(invalid,history.get_chat(self.identifier))

    def test_free_tool_planning_never_uses_model_as_destination(self):
        chat=history.get_chat(self.identifier)
        router=MagicMock()
        router.run.side_effect=lambda prompt,validate,**kwargs:validate('{"tool":"read_file","path":"../private.py"}')
        with patch.object(tool_gateway,"available",return_value={"read_file":"read one file"}):
            result=tool_gateway.propose(chat,"Read the project file",router)
        self.assertEqual(result,{"tool":"read_file","path":"SELECT_IN_UI"})
        self.assertNotIn(str(self.workspace),router.run.call_args.args[0])

    def test_native_runtime_protocol_and_approval_denial(self):
        events=[]
        r=native_runtime.Runtime(lambda kind,value:events.append((kind,value)),threading.Event())
        # Exercise real JSON-RPC response/event loop with deterministic wire messages.
        with patch.object(r,"send") as send:
            r.queue.put({"id":1,"result":{"thread":{"id":self.native_id,"status":{"type":"idle"}},"sandbox":{"type":"readOnly","networkAccess":False},"modelProvider":"openai"}})
            r.resume(self.native_id,str(self.workspace))
            self.assertEqual(send.call_args.args[0]["method"],"thread/resume")
            r.queue.put({"id":2,"result":{"turn":{"id":"turn-1"}}})
            r.queue.put({"id":"approval-1","method":"item/commandExecution/requestApproval","params":{"threadId":self.native_id}})
            r.queue.put({"method":"item/agentMessage/delta","params":{"threadId":self.native_id,"turnId":"turn-1","delta":"Native answer"}})
            r.queue.put({"method":"item/completed","params":{"threadId":self.native_id,"turnId":"turn-1","item":{"id":"answer","type":"agentMessage","text":"Native answer"}}})
            r.queue.put({"method":"turn/completed","params":{"threadId":self.native_id,"turn":{"id":"turn-1","status":"completed"}}})
            result=r.run_turn("Continue original")
            self.assertEqual(result["answer"],"Native answer")
            self.assertIn({"id":"approval-1","result":{"decision":"decline"}},[x.args[0] for x in send.call_args_list])
            turn=[x.args[0] for x in send.call_args_list if x.args[0].get("method")=="turn/start"][0]
            self.assertEqual(turn["params"]["threadId"],self.native_id)
            self.assertEqual(turn["params"]["sandboxPolicy"],{"type":"readOnly","networkAccess":False})
            self.assertIn(("delta","Native answer"),events)

    def test_native_refuses_active_or_unverified_policy(self):
        r=native_runtime.Runtime()
        for result in [{"thread":{"id":self.native_id,"status":{"type":"active"}},"sandbox":{"type":"readOnly","networkAccess":False}},
                       {"thread":{"id":self.native_id,"status":{"type":"idle"}},"sandbox":{"type":"dangerFullAccess"}}]:
            with patch.object(r,"call",return_value=result):
                with self.assertRaises(ValueError):
                    r.resume(self.native_id,str(self.workspace))

    def test_native_memory_requires_no_inference(self):
        chat={"source":"Codex","native_id":self.native_id,"root":str(self.workspace)}
        with patch.object(native_runtime,"Runtime") as cls:
            runtime=cls.return_value.__enter__.return_value
            runtime.call.return_value={"summary":"Existing native memory"}
            self.assertEqual(native_runtime.read_memory(chat)["text"],"Existing native memory")
            runtime.call.assert_called_once_with("thread/memory/read",{"threadId":self.native_id})
            runtime.run_turn.assert_not_called()

    def _linked_context(self):
        record=history.make_record("Codex",self.native_id,str(self.workspace),
                                   [{"role":"user","text":"Original native message"}],"Linked")
        identifier=history.store_import(record,"Personal")
        history.add_message(identifier,"user","Studio question")
        history.add_message(identifier,"assistant","External reply","groq/model")
        return identifier

    def test_context_preview_transfer_and_incremental_receipt(self):
        identifier=self._linked_context()
        app=desktop.Application()
        preview=app.dispatch({"action":"native-context-preview","id":identifier})
        self.assertEqual(preview["count"],2)
        self.assertIn("groq/model",preview["text"])
        self.assertNotIn("Original native message",preview["text"])
        with self.assertRaises(ValueError):
            app.dispatch({"action":"native-context-transfer","id":identifier,"token":preview["token"]})
        with patch.object(native_runtime,"Runtime") as cls, patch.object(native_runtime.codex_reader,"read_thread",return_value={"messages":[]}):
            runtime=cls.return_value.__enter__.return_value
            runtime.call.side_effect=[{"account":{"type":"chatgpt"}},{}]
            runtime.resume.return_value={"modelProvider":"openai"}
            result=app.dispatch({"action":"native-context-transfer","id":identifier,"token":preview["token"],"confirm":True})
            self.assertTrue(result["accepted"])
            self.assertFalse(result["visible_in_official_read"])
            self.assertEqual(app.premium_left,0)
            method,params=runtime.call.call_args.args
            self.assertEqual(method,"thread/inject_items")
            self.assertEqual(params["threadId"],self.native_id)
            self.assertEqual(params["items"],[{"type":"message","role":"user","content":[{"type":"input_text","text":preview["text"]}]}])
            runtime.run_turn.assert_not_called()
        self.assertEqual(history.native_context_preview(identifier)["count"],0)
        history.add_message(identifier,"user","Next question")
        newer=history.native_context_preview(identifier)
        self.assertEqual(newer["count"],1)
        self.assertNotIn("External reply",newer["text"])
        self.assertEqual(len(history.get_chat(identifier)["messages"]),3)

    def test_context_uncertain_blocks_retry_and_stale_review(self):
        identifier=self._linked_context()
        preview=history.native_context_preview(identifier)
        history.add_message(identifier,"user","Newer question")
        with self.assertRaises(ValueError):
            history.reserve_native_context(identifier,preview["token"])
        preview=history.native_context_preview(identifier)
        with patch.object(native_runtime,"Runtime") as cls:
            runtime=cls.return_value.__enter__.return_value
            runtime.call.side_effect=[{"account":{"type":"chatgpt"}},ValueError("Lost RPC reply")]
            runtime.resume.return_value={"modelProvider":"openai"}
            with self.assertRaisesRegex(ValueError,"outcome uncertain"):
                native_runtime.transfer_context(history.get_chat(identifier),preview["token"])
        with self.assertRaisesRegex(ValueError,"uncertain outcome"):
            history.native_context_preview(identifier)

    def test_context_secret_and_wrong_provider_fail_closed(self):
        identifier=self._linked_context()
        preview=history.native_context_preview(identifier)
        with patch.object(native_runtime,"Runtime") as cls:
            runtime=cls.return_value.__enter__.return_value
            runtime.call.return_value={"account":{"type":"chatgpt"}}
            runtime.resume.return_value={"modelProvider":"other"}
            with self.assertRaisesRegex(ValueError,"provider not confirmed"):
                native_runtime.transfer_context(history.get_chat(identifier),preview["token"])
            runtime.call.assert_called_once_with("account/read",{"refreshToken":False})
        history.add_message(identifier,"user","password=abcdefghijk123456")
        with self.assertRaisesRegex(ValueError,"Possible secret"):
            history.native_context_preview(identifier)

    def test_project_workflow_requires_confirmation_and_separate_codex_budget(self):
        (self.workspace/"main.py").write_text("answer=1\n",encoding="utf-8")
        app=desktop.Application()
        data={"action":"project-workflow","id":self.identifier,"task":"Update answer","files":["main.py"],"mode":"free","codex_supervisor":True}
        with self.assertRaisesRegex(ValueError,"Confirm"):
            app.dispatch(data)
        with self.assertRaisesRegex(ValueError,"two authorized"):
            app.dispatch({**data,"confirm":True})
        data.update({"confirm":True,"codex_supervisor":False})
        with patch.object(desktop.workspace,"prepare_multistep",return_value={"version":1,"root":str(self.workspace),"files":{"main.py":{"content":"answer=1\n","exists":True}},"edits":{"main.py":"answer=2\n"},"workflow":{"steps":[]}}) as prepare:
            result=app.dispatch(data)
            self.assertTrue(result["plan"])
            worker=prepare.call_args.args[5]
            self.assertEqual(worker.mode,"free")
            self.assertEqual(worker.premium_left,0)
        self.assertEqual((self.workspace/"main.py").read_text(),"answer=1\n")

    def test_smart_project_continues_when_codex_quota_is_exhausted(self):
        app=desktop.Application()
        app.premium_left=2
        data={"action":"project-workflow","id":self.identifier,"task":"Update the project",
              "files":["main.py"],"mode":"smart","confirm":True,"codex_supervisor":True}
        plan={"version":1,"root":str(self.workspace),"files":{"main.py":{"content":"x=1\n","exists":True}},
              "edits":{"main.py":"x=2\n"},"workflow":{"steps":[]}}
        with patch.object(desktop.economy,"quota_status",return_value={
            "allowed":False,"weekly_remaining":73,"five_hour_remaining":0
        }),patch.object(desktop.workspace,"prepare_multistep",return_value=plan) as prepare:
            result=app.dispatch(data)
        supervisor,worker=prepare.call_args.args[4:6]
        self.assertIs(supervisor,worker)
        self.assertEqual(worker.mode,"free")
        self.assertIn("Codex quota exhausted",prepare.call_args.kwargs["checkpoint"]["routing_notice"])
        self.assertEqual(result["premium"],2)

    def test_free_only_lock_blocks_premium_and_codex_supervision(self):
        app = desktop.Application()
        app.premium_left = 2
        app.dispatch({"action":"save-preferences","values":{"mode":"quality","auto_quota":True}})
        locked = app.dispatch({"action":"save-preferences","values":{"free_only":True}})
        self.assertEqual(locked["mode"], "free")
        self.assertFalse(locked["auto_quota"])
        self.assertEqual(app.premium_left, 0)
        actual = app.routed({"mode":"quality"}, lambda router: (router.mode, router.premium_left))
        self.assertEqual(actual, ("free", 0))
        for action in ("native-turn","queue-handoff","grant"):
            with self.subTest(action=action), self.assertRaisesRegex(ValueError, "Free-only lock"):
                app.dispatch({"action":action,"id":self.identifier,"confirm":True,"calls":2})
        with self.assertRaisesRegex(ValueError, "Free-only lock"):
            app.dispatch({"action":"project-workflow","id":self.identifier,"task":"Update the project",
                          "files":["main.py"],"mode":"quality","confirm":True,"codex_supervisor":True})
        unlocked = app.dispatch({"action":"save-preferences","values":{"free_only":False}})
        self.assertEqual(unlocked["mode"], "quality")
        self.assertTrue(unlocked["auto_quota"])

    def test_project_workflow_keeps_the_full_long_brief(self):
        app=desktop.Application()
        brief="a"*13331+" FINAL REQUIREMENT"
        plan={"root":str(self.workspace),"files":{},"edits":{},"workflow":{}}
        with patch.object(desktop.workspace,"prepare_multistep",return_value=plan) as prepare:
            app.dispatch({"action":"project-workflow","id":self.identifier,"task":brief,"files":["main.py"],
                          "mode":"free","confirm":True})
        self.assertIn(brief,prepare.call_args.args[1])
        self.assertTrue(prepare.call_args.kwargs["objective"].startswith(brief))

    def test_free_workflow_auto_resume_requires_known_cooldown_and_opt_in(self):
        app=desktop.Application()
        state={"chat_id":self.identifier,"id":"a"*32,"codex":False,"public":False,"phase":"implementation"}
        import time
        with patch.object(app,"_quota_due",return_value=time.time()+60),patch.object(app,"_provider_stamp",return_value=("fixture",)),patch.object(app,"_arm_workflow") as arm:
            app._schedule_workflow(state,{},ValueError("HTTP 429"))
            self.assertFalse(app.workflow_auto)
            app._schedule_workflow(state,{"auto_resume":True},ValueError("validation failed"))
            self.assertFalse(app.workflow_auto)
            app._schedule_workflow({**state,"codex":True},{"auto_resume":True},ValueError("HTTP 429"))
            self.assertFalse(app.workflow_auto)
            app._schedule_workflow(state,{"auto_resume":True},ValueError("HTTP 429"))
            self.assertIn(self.identifier,app.workflow_auto)
            arm.assert_called_once()
            app._auto_cancel(self.identifier)
            self.assertFalse(app.workflow_auto)

    def test_native_cannot_spend_without_quota(self):
        chat={"source":"Codex","native_id":self.native_id,"root":str(self.workspace)}
        with patch.object(native_runtime.economy,"quota_status",return_value={"allowed":False}),patch.object(native_runtime,"Runtime") as cls:
            with self.assertRaises(ValueError):
                native_runtime.continue_chat(chat,"task",lambda *_:None,threading.Event())
            cls.assert_not_called()

    def test_interrupt_requests_only_current_thread_and_turn(self):
        r=native_runtime.Runtime()
        r.thread_id=self.native_id
        r.turn_id="turn-1"
        with patch.object(r,"send") as send:
            r.interrupt()
            r.interrupt()
            send.assert_called_once()
            self.assertEqual(send.call_args.args[0]["params"],{"threadId":self.native_id,"turnId":"turn-1"})
