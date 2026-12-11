import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys

import agent_runtime
import history
import desktop
import smart

class AgentRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base=Path(self.temp.name)
        env=patch.dict(os.environ,{"CODEX_ECONOMY_HOME":str(base/"state")})
        env.start();self.addCleanup(env.stop)
        self.root=base/"project";self.root.mkdir()
        (self.root/"main.py").write_text("answer=1\n",encoding="utf-8")
        self.chat=history.get_chat(history.create_chat("Agent test",str(self.root)))
        self.scope={"kind":"local","target":"","root":str(self.root),"write":True,
                    "commands":[[sys.executable,"-c","from pathlib import Path; assert Path('main.py').read_text() == 'answer=2\\n'"]]}
    def test_real_local_read_write_test(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        read=agent_runtime.transport(scope,{"op":"read","path":"main.py"})
        self.assertTrue(read["ok"],read)
        result=agent_runtime.transport(scope,{"op":"write","path":"main.py","expected":read["sha256"],"text":"answer=2\n"})
        self.assertTrue(result["verified"],result)
        test=agent_runtime.transport(scope,{"op":"command","index":0})
        self.assertTrue(test["ok"],test)
        self.assertEqual(test["exit_code"],0)
        self.assertEqual((self.root/"main.py").read_text(),"answer=2\n")
        stale=agent_runtime.transport(scope,{"op":"write","path":"main.py","expected":read["sha256"],"text":"answer=3\n"})
        self.assertFalse(stale["ok"])
        self.assertEqual((self.root/"main.py").read_text(),"answer=2\n")
    def test_large_file_range_patch_and_permission_guards(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        path=self.root/"large.py"
        original="".join("value_"+str(i)+" = "+str(i)+"\n" for i in range(1500))
        path.write_bytes(original.encode())
        self.assertGreater(path.stat().st_size,12000)
        self.assertFalse(agent_runtime.transport(scope,{"op":"read","path":"large.py"})["ok"])
        observed=agent_runtime.transport(scope,{"op":"read_range","path":"large.py","start":701,"end":720})
        self.assertTrue(observed["ok"],observed)
        self.assertEqual(observed["start"],701)
        self.assertTrue(observed["partial"])
        self.assertIn("value_705 = 705\n",observed["text"])
        edit={"op":"patch","path":"large.py","expected":observed["sha256"],"old":"value_705 = 705\n","new":"value_705 = 999\n"}
        readonly=agent_runtime.effective_scope(scope,"read")
        with self.assertRaises(ValueError):agent_runtime.parse_action(json.dumps(edit),readonly,{"large.py":observed["sha256"]},{})
        with self.assertRaises(ValueError):agent_runtime.transport(readonly,edit)
        with self.assertRaises(ValueError):agent_runtime.parse_action(json.dumps(edit),scope,{}, {})
        result=agent_runtime.transport(scope,agent_runtime.parse_action(json.dumps(edit),scope,{"large.py":observed["sha256"]},{}))
        self.assertTrue(result["verified"],result)
        self.assertEqual(path.read_bytes(),original.replace("value_705 = 705\n","value_705 = 999\n").encode())
        self.assertFalse(agent_runtime.transport(scope,edit)["ok"])
        invalid={**edit,"expected":result["sha256"],"old":"value_705 = 999\n","new":"value_705 =\n"}
        self.assertFalse(agent_runtime.transport(scope,invalid)["ok"])
        ambiguous={**edit,"expected":result["sha256"],"old":"value_","new":"other_"}
        self.assertFalse(agent_runtime.transport(scope,ambiguous)["ok"])
        self.assertIn("value_705 = 999",path.read_text())

    def test_range_read_resolves_whole_file_size_failure_in_real_loop(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        path=self.root/"large.py"
        original="".join("value_"+str(i)+" = "+str(i)+"\n" for i in range(1500))
        path.write_bytes(original.encode())
        observed=agent_runtime.transport(scope,{"op":"read_range","path":"large.py","start":1,"end":10})
        proposals=iter([{"op":"read","path":"large.py"},
                        {"op":"read_range","path":"large.py","start":1,"end":10},
                        {"op":"patch","path":"large.py","expected":observed["sha256"],"old":"value_2 = 2\n","new":"value_2 = 9\n"},
                        {"op":"final","status":"done","text":"Updated."}])
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):return validate(json.dumps(next(proposals)))
        result=agent_runtime.run(self.chat,"Update value_2",scope,Model())
        self.assertEqual(result["status"],"done",result)
        self.assertIn("Verified file writes: 1",result["answer"])
        self.assertNotIn("Some operations failed or remain unresolved",result["answer"])
        self.assertEqual(path.read_bytes(),original.replace("value_2 = 2\n","value_2 = 9\n").encode())

    def test_verified_write_supersedes_bad_patch_anchor_before_successful_test(self):
        scope = agent_runtime.validate_scope(self.scope, self.chat)
        read = agent_runtime.transport(scope, {"op": "read", "path": "main.py"})
        proposals = iter([
            {"op": "read", "path": "main.py"},
            {"op": "patch", "path": "main.py", "expected": read["sha256"], "old": "answer = 1", "new": "answer=2"},
            {"op": "read", "path": "main.py"},
            {"op": "write", "path": "main.py", "expected": read["sha256"], "text": "answer=2\n"},
            {"op": "command", "index": 0},
            {"op": "read", "path": "main.py"},
            {"op": "read", "path": "main.py"},
            {"op": "read", "path": "main.py"},
            {"op": "final", "status": "done", "text": "Updated and checked."},
        ])

        class Model:
            mode = "free"
            premium_left = 0
            public = False
            last_model = "fixture"

            def run(model, prompt, validate, **kwargs):
                candidate = validate(json.dumps(next(proposals)))
                try:
                    model.agent_progress_check(model.last_model, candidate)
                except smart.ActionValidationError as exc:
                    self.assertIs(type(exc), smart.ActionValidationError)
                    self.assertIn("repeats verified work", str(exc))
                    return validate(json.dumps(next(proposals)))
                return candidate

        result = agent_runtime.run(self.chat, "Update main.py and run approved command 0", scope, Model())
        self.assertEqual(result["status"], "done", result)
        self.assertFalse(next(step for step in result["steps"] if step["op"] == "patch")["ok"])
        self.assertEqual(next(step for step in result["steps"] if step["op"] == "command")["exit_code"], 0)
        self.assertNotIn("Some operations failed or remain unresolved", result["answer"])

    def test_runtime_auto_recovers_large_read_and_missing_directory(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        path=self.root/"large.py"
        original="".join("value_"+str(i)+" = "+str(i)+"\n" for i in range(1500))
        path.write_bytes(original.encode("utf-8"))
        observed=agent_runtime.transport(scope,{"op":"read_range","path":"large.py","start":1,"end":10})
        proposals=iter([{"op":"list","path":"not-a-real-directory"},
                        {"op":"read","path":"large.py"},
                        {"op":"patch","path":"large.py","expected":observed["sha256"],
                         "old":"value_2 = 2\n","new":"value_2 = 9\n"},
                        {"op":"final","status":"done","text":"Updated."}])
        prompts=[]
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):
                prompts.append(prompt)
                return validate(json.dumps(next(proposals)))
        result=agent_runtime.run(self.chat,"Update value_2",scope,Model())
        self.assertEqual(result["status"],"done",result)
        self.assertEqual([x["op"] for x in result["steps"]],["list","list","read","patch"])
        self.assertEqual(result["steps"][1]["path"],".")
        self.assertEqual(result["steps"][2]["actual_range"][0],1)
        self.assertIn("Original directory",prompts[1])
        self.assertIn("Large file inspected",prompts[2])
        self.assertIn("value_2 = 9",path.read_text(encoding="utf-8"))
        self.assertNotIn("Some operations failed or remain unresolved",result["answer"])

    def test_local_inventory_and_literal_search_are_scoped(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        folder=self.root/"studio";folder.mkdir()
        (folder/"ai.py").write_text("class StrategicAIOrchestrator:\n    pass\n",encoding="utf-8")
        (self.root/".env").write_text("StrategicAIOrchestrator",encoding="utf-8")
        hidden=self.root/"credentials";hidden.mkdir()
        (hidden/"hidden.py").write_text("StrategicAIOrchestrator",encoding="utf-8")
        inventory=agent_runtime.transport(scope,{"op":"inspect","path":".","query":""})
        self.assertTrue(inventory["ok"],inventory)
        self.assertIn("studio/ai.py",[x["path"] for x in inventory["files"]])
        result=agent_runtime.transport(scope,{"op":"inspect","path":".","query":"strategicaiorchestrator"})
        self.assertEqual(result["matches"],[{"path":"studio/ai.py","lines":[1]}],result)
        self.assertNotIn(".env",[x["path"] for x in result["files"]])
        self.assertNotIn("credentials/hidden.py",[x["path"] for x in result["files"]])
        self.assertFalse(agent_runtime.transport(scope,{"op":"inspect","path":"..","query":""})["ok"])
        self.assertFalse(agent_runtime.transport(scope,{"op":"inspect","path":"missing","query":""})["ok"])

    def test_adaptive_read_has_outline_and_advances_on_whole_file_request(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        path=self.root/"large.py"
        original="".join("value_"+str(i)+" = "+str(i)+"\n" for i in range(1500))+"class Target:\n    pass\n"
        path.write_bytes(original.encode("utf-8"))
        proposals=iter([{"op":"read","path":"large.py"},{"op":"read","path":"large.py"},
                        {"op":"final","status":"done","text":"Inspected."}])
        prompts=[]
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):
                prompts.append(prompt)
                return validate(json.dumps(next(proposals)))
        result=agent_runtime.run(self.chat,"Inspect large.py",scope,Model())
        self.assertEqual(result["status"],"done",result)
        self.assertEqual([x["op"] for x in result["steps"]],["read","read_range"])
        self.assertEqual(result["steps"][0]["actual_range"],[1,120])
        self.assertEqual(result["steps"][1]["actual_range"][0],121)
        self.assertIn('"name": "Target"',prompts[1])
        self.assertEqual(result["steps"][0]["sha256"],result["steps"][1]["sha256"])

    def test_bootstrap_inspects_before_first_model_request(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        calls=[]
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):
                calls.append("model")
                self.assert_inventory= "project_inventory" in prompt and "main.py" in prompt
                return validate('{"op":"final","status":"blocked","text":"A prerequisite is missing."}')
        def execute(s,a):
            calls.append(a["op"])
            return agent_runtime.transport(s,a)
        model=Model()
        result=agent_runtime.run(self.chat,"Update answer",scope,model,execute=execute,bootstrap=True)
        self.assertEqual(calls,["inspect","model"])
        self.assertTrue(model.assert_inventory)
        self.assertEqual(result["steps"],[])
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertTrue(receipt["preflight"]["ok"])

    def test_real_router_rejects_repeated_listing_before_credit(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        smart=agent_runtime.smart
        c=smart.Candidate(smart.Provider("cloudflare","https://example.test","","catalog",private=True),"@cf/zai-org/glm-4.7-flash")
        router=smart.Router("free",0,False,attempts=3)
        calls=[]
        def fixture(provider,endpoint,body):
            calls.append(body)
            return {"choices":[{"finish_reason":"tool_calls","message":{"content":None,"tool_calls":[{"type":"function","function":{"name":"list","arguments":json.dumps({"path":"."})}}]}}]}
        with patch.object(router,"candidates",return_value=[c]),patch.object(smart,"transport",side_effect=fixture):
            result=agent_runtime.run(self.chat,"Inspect project",scope,router)
        self.assertEqual(result["status"],"blocked",result)
        self.assertEqual(len(result["steps"]),1)
        self.assertEqual(len(calls),2)
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertEqual(receipt["model_request_attempts"],2)
        self.assertEqual(receipt["suppressed"][0]["key"],["list","."])
        self.assertEqual(router.health[c.id]["agent_ok"],1)

    def test_checkpoint_retains_historical_ranges_without_hashes_or_commands(self):
        receipt={"steps":[{"op":"read_range","path":"main.py","ok":True,"actual_range":[1,20],"sha256":"old-hash"},
                          {"op":"terminal","ok":True,"exit_code":0,"argv":["python","secret-argument"]},
                          {"op":"write","path":"main.py","ok":False}]}
        checkpoint=agent_runtime.continuation_checkpoint(receipt)
        self.assertIn("main.py",checkpoint)
        self.assertIn("actual_range",checkpoint)
        self.assertNotIn("old-hash",checkpoint)
        self.assertNotIn("secret-argument",checkpoint)
        self.assertNotIn('"op":"write"',checkpoint)

    def test_inspect_accepts_specific_file_and_returns_only_locations(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        result=agent_runtime.transport(scope,{"op":"inspect","path":"main.py","query":"answer"})
        self.assertTrue(result["ok"],result)
        self.assertEqual(result["matches"],[{"path":"main.py","lines":[1]}])
        self.assertNotIn("text",result)

    def test_batch_is_read_only_and_validates_every_path_before_execution(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        for bad in ({"op":"write","path":"main.py","expected":"missing","text":"bad"},
                    {"op":"read","path":"../outside.py"},{"op":"command","index":0},
                    {"op":"read_batch","actions":[{"op":"list","path":"."}]}):
            with self.assertRaises(agent_runtime.smart.ActionValidationError):
                agent_runtime.parse_action(json.dumps({"op":"read_batch","actions":[{"op":"read","path":"main.py"},bad]}),scope,{}, {})

    def test_native_read_batch_executes_two_reads_with_one_model_request(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        (self.root/"second.py").write_text("value=2\n",encoding="utf-8")
        smart=agent_runtime.smart
        c=smart.Candidate(smart.Provider("cloudflare","https://example.test","","catalog",private=True),"@cf/zai-org/glm-4.7-flash")
        router=smart.Router("free",0,False,attempts=3)
        requests=[]
        def fixture(provider,endpoint,body):
            requests.append(body)
            if len(requests)==1:
                actions=[("read",{"path":"main.py"}),("read",{"path":"second.py"})]
            else:
                actions=[("final",{"status":"done","text":"Inspected both files."})]
            return {"choices":[{"finish_reason":"tool_calls","message":{"content":None,"tool_calls":[{"type":"function","function":{"name":name,"arguments":json.dumps(args)}} for name,args in actions]}}]}
        with patch.object(router,"candidates",return_value=[c]),patch.object(smart,"transport",side_effect=fixture):
            result=agent_runtime.run(self.chat,"Inspect two files",scope,router)
        self.assertEqual(result["status"],"done",result)
        self.assertEqual(len(requests),2)
        self.assertEqual([x["path"] for x in result["steps"]],["main.py","second.py"])
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertEqual(receipt["model_request_attempts"],2)
        self.assertEqual(len(receipt["read_batches"]),1)

    def test_generic_blocked_final_after_inspection_is_recovered(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        observed=agent_runtime.transport(scope,{"op":"read","path":"main.py"})
        proposals=iter([{"op":"read","path":"main.py"},
                        {"op":"final","status":"blocked","text":"I'm ready to help. Which of these would you like to start with?"},
                        {"op":"patch","path":"main.py","expected":observed["sha256"],"old":"answer=1","new":"answer=2"},
                        {"op":"final","status":"done","text":"Updated."}])
        prompts=[]
        stalled=[]
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):
                prompts.append(prompt)
                stalled.append(set(self.agent_stalled_models))
                return validate(json.dumps(next(proposals)))
        result=agent_runtime.run(self.chat,"Update answer",scope,Model())
        self.assertEqual(result["status"],"done",result)
        self.assertIn("current objective is already supplied",prompts[2])
        self.assertIn("fixture",stalled[2])
        self.assertEqual((self.root/"main.py").read_text(),"answer=2\n")
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertEqual(receipt["suppressed"][0]["op"],"final")

    def test_unverified_mutation_claim_is_bounded_and_not_done(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):
                return validate('{"op":"final","status":"done","text":"Updated."}')
        result=agent_runtime.run(self.chat,"Update answer",scope,Model())
        self.assertEqual(result["status"],"blocked",result)
        self.assertIn("repeatedly attempted to stop",result["answer"])
        self.assertEqual((self.root/"main.py").read_text(),"answer=1\n")

    def test_terminal_failure_feedback_without_automatic_command_replay(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        calls=[]
        proposals=iter([{"op":"command","index":0},
                        {"op":"final","status":"blocked","text":"I'm ready to help. Which of these would you like to start with?"},
                        {"op":"final","status":"blocked","text":"The approved check failed; the required dependency is missing."}])
        prompts=[]
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):
                prompts.append(prompt)
                return validate(json.dumps(next(proposals)))
        def execute(scope,action):
            calls.append(action)
            return {"ok":False,"exit_code":2,"output":"missing dependency","uncertain":False}
        result=agent_runtime.run(self.chat,"Check project",scope,Model(),execute=execute)
        self.assertEqual(result["status"],"blocked")
        self.assertEqual(calls,[{"op":"command","index":0}])
        self.assertIn("Command failed (exit code 2)",prompts[1])
        self.assertIn("missing dependency",prompts[2])
        self.assertIn("required dependency is missing",result["answer"])

    def test_false_unlinked_final_is_rejected_after_successful_read(self):
        scope=agent_runtime.effective_scope(agent_runtime.validate_scope({**self.scope,"full_allowed":True},self.chat),"full")
        raw=agent_runtime.transport(scope,{"op":"read","path":"main.py"})
        proposals=iter([{"op":"read","path":"main.py"},{"op":"final","status":"blocked","text":"workspace در Studio هنوز به صورت فعال مرتبط نشده است."},
                        {"op":"patch","path":"main.py","expected":raw["sha256"],"old":"answer=1","new":"answer=2"},
                        {"op":"final","status":"done","text":"Updated."}])
        rejected=[]
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):
                proposal=next(proposals)
                try:return validate(json.dumps(proposal))
                except agent_runtime.smart.ActionValidationError as e:
                    rejected.append(str(e));return validate(json.dumps(next(proposals)))
        result=agent_runtime.run(self.chat,"Update answer",scope,Model())
        self.assertEqual(result["status"],"done",result)
        self.assertIn("Workspace IS linked",rejected[0])
        self.assertEqual((self.root/"main.py").read_text(),"answer=2\n")
        self.assertIn("Verified file writes: 1",result["answer"])
        self.assertIn("file edits: allowed; full terminal: allowed",result["answer"])

    def test_agent_real_loop_and_receipt(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        sha=agent_runtime.transport(scope,{"op":"read","path":"main.py"})["sha256"]
        actions=iter([{"op":"read","path":"main.py"},
                      {"op":"write","path":"main.py","expected":sha,"text":"answer=2\n"},
                      {"op":"command","index":0},{"op":"final","status":"done","text":"Changed answer and checked it."}])
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):return validate(json.dumps(next(actions)))
        r=agent_runtime.run(self.chat,"Change answer",scope,Model())
        self.assertEqual(r["status"],"done")
        self.assertEqual((self.root/"main.py").read_text(),"answer=2\n")
        receipt=json.loads(agent_runtime.journal_path(r["run_id"]).read_text())
        self.assertEqual([x["op"] for x in receipt["steps"]],["read","write","command"])
        self.assertTrue(all(x["ok"] for x in receipt["steps"]))
        self.assertIn("Verified file writes: 1",r["answer"])
    def test_linked_normal_chat_executes_and_revocation_restores_text(self):
        app=desktop.Application()
        identifier=self.chat["id"]
        scope=app.dispatch({"action":"agent-scope-save","id":identifier,"scope":self.scope,"confirm":True})["scope"]
        self.assertEqual(history.execution_scope(identifier)[0],scope)
        self.assertTrue(history.chat_page(identifier)["execution_scope"]["write"])
        sha=agent_runtime.transport(scope,{"op":"read","path":"main.py"})["sha256"]
        actions=iter([{"op":"read","path":"main.py"},{"op":"write","path":"main.py","expected":sha,"text":"answer=2\n"},
                      {"op":"command","index":0},{"op":"final","status":"done","text":"Changed and verified."},
                      {"op":"final","status":"answer","text":"Two is an integer."}])
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):return validate(json.dumps(next(actions)))
        with patch.object(desktop.smart,"Router",return_value=Model()):
            result=app.dispatch({"action":"chat","id":identifier,"task":"Update answer","mode":"smart"})
            self.assertEqual(result["status"],"done")
            self.assertEqual((self.root/"main.py").read_text(),"answer=2\n")
            plain=app.dispatch({"action":"chat","id":identifier,"task":"What is two?","mode":"free"})
            self.assertEqual(plain["status"],"answer")
            self.assertEqual(plain["answer"],"Two is an integer.")
            self.assertEqual(plain["steps"],[])
        with self.assertRaisesRegex(ValueError,"replay"):
            app.dispatch({"action":"chat","id":identifier,"task":"Update answer","retry":True})
        other=history.create_chat("Other",str(self.root))
        self.assertIsNone(history.execution_scope(other)[0])
        app.dispatch({"action":"agent-scope-revoke","id":identifier,"confirm":True})
        self.assertIsNone(history.execution_scope(identifier)[0])
        self.assertIsNone(history.chat_page(identifier)["execution_scope"])
    def test_scope_requires_explicit_save_and_revokes_on_workspace_change(self):
        app=desktop.Application();identifier=self.chat["id"]
        with self.assertRaises(ValueError):
            app.dispatch({"action":"agent-scope-save","id":identifier,"scope":self.scope})
        app.dispatch({"action":"agent-scope-save","id":identifier,"scope":self.scope,"confirm":True})
        new=self.root/"other";new.mkdir()
        history.update_chat(identifier,str(new),"")
        self.assertIsNone(history.execution_scope(identifier)[0])

    def test_full_selection_survives_save_and_can_be_reused_for_same_project(self):
        app=desktop.Application()
        identifier=self.chat["id"]
        scope={**self.scope,"full_allowed":True,"full_auto":True}
        save={"action":"agent-scope-save","id":identifier,"scope":scope,"confirm":True}
        self.assertEqual(app.dispatch({**save,"access":"full"})["access"],"full")
        self.assertEqual(app.dispatch(save)["access"],"full")
        other=history.create_chat("Same project",str(self.root))
        action={"action":"agent-full-reuse","id":other}
        self.assertTrue(app.dispatch(action)["available"])
        self.assertEqual(history.execution_access(other),"none")
        granted=app.dispatch({**action,"confirm":True,"root":str(self.root.resolve())})
        self.assertEqual(granted["access"],"full")
        self.assertEqual(granted["scope"]["commands"],[])
        different=self.root/"other"
        different.mkdir()
        other_project=history.create_chat("Different project",str(different))
        self.assertFalse(app.dispatch({**action,"id":other_project})["available"])
    def test_read_only_never_inherits_commands_or_writes(self):
        app=desktop.Application();identifier=self.chat["id"]
        saved={**self.scope,"ask_commands":True}
        app.dispatch({"action":"agent-scope-save","id":identifier,"scope":saved,"confirm":True})
        app.dispatch({"action":"agent-access-set","id":identifier,"access":"read"})
        self.assertEqual(history.chat_page(identifier)["execution_access"],"read")
        captured=[]
        def fake(c,task,scope):
            captured.append(scope)
            return {"status":"answer","answer":"read only"}
        with patch.object(app,"_run_chat_agent",side_effect=fake):
            app.dispatch({"action":"chat","id":identifier,"task":"Inspect"})
            app.dispatch({"action":"chat","id":identifier,"task":"Inspect","agent_access":"workspace"})
        self.assertFalse(captured[0]["write"])
        self.assertEqual(captured[0]["commands"],[])
        self.assertFalse(captured[0]["ask_commands"])
        self.assertTrue(captured[1]["write"])
        self.assertEqual(captured[1]["commands"],self.scope["commands"])
        for obj in [{"op":"mkdir","path":"new"},{"op":"write","path":"main.py","expected":"missing","text":"x=2"},
                    {"op":"command","index":0},{"op":"request_command","argv":["git","status"]}]:
            with self.assertRaises(ValueError):
                agent_runtime.parse_action(json.dumps(obj),captured[0],{"main.py":"missing"},{})
    def test_full_terminal_requires_ceiling_and_exact_approval(self):
        scope=agent_runtime.validate_scope({**self.scope,"full_allowed":True},self.chat)
        outside=Path(self.temp.name).resolve()
        obj={"op":"terminal","cwd":str(outside),"argv":[sys.executable,"-c","print('fixture')"]}
        for access in ("read","workspace"):
            with self.assertRaises(ValueError):agent_runtime.parse_action(json.dumps(obj),agent_runtime.effective_scope(scope,access),{}, {})
        full=agent_runtime.effective_scope(scope,"full")
        self.assertEqual(agent_runtime.parse_action(json.dumps(obj),full,{},{}),obj)
        with self.assertRaises(ValueError):agent_runtime.transport(full,obj)
        value=agent_runtime.transport({**full,"approved_terminal":True},obj)
        self.assertTrue(value["ok"],value)
        self.assertIn("fixture",value["output"])
        with self.assertRaises(ValueError):agent_runtime.effective_scope(self.scope,"full")

    def test_full_auto_commands_do_not_ask_for_each_ordinary_command(self):
        scope=agent_runtime.effective_scope(agent_runtime.validate_scope({**self.scope,"full_allowed":True,"full_auto":True},self.chat),"full")
        actions=iter([{"op":"request_command","argv":["git","status"]},
                      {"op":"terminal","cwd":".","argv":["python3","-m","pytest","-q"]},
                      {"op":"terminal","cwd":".","argv":["sudo","systemctl","restart","fixture"]},
                      {"op":"final","status":"done","text":"Checked."}])
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):return validate(json.dumps(next(actions)))
        approvals=[];executed=[]
        def approve(argv,cwd=None):
            approvals.append(argv);return True
        def execute(s,a):
            executed.append(a);return {"ok":True,"exit_code":0}
        result=agent_runtime.run(self.chat,"Check project",scope,Model(),execute=execute,approve=approve)
        self.assertEqual(result["status"],"done",result)
        self.assertEqual(approvals,[["sudo","systemctl","restart","fixture"]])
        self.assertEqual(len(executed),3)
        self.assertEqual([x["approval"] for x in result["steps"]],["saved_full_access","saved_full_access","allow_once"])

    def test_automatic_policy_respects_explicit_grant_and_scope(self):
        raw={**self.scope,"full_allowed":True,"full_auto":True}
        full=agent_runtime.effective_scope(agent_runtime.validate_scope(raw,self.chat),"full")
        root=full["root"]
        for argv in (["git","status","--short"],["npm","run","build"],["docker","ps"],["python3","-m","unittest"]):
            self.assertTrue(agent_runtime.automatic_command(full,argv,root),argv)
        for argv in (["rm","-rf","/"],["bash","-c","echo test"],["python3","-c","print(1)"],["git","push"],["git","-c","core.pager=sh","status"],["docker","compose","down"],["npm","install"],["/tmp/git","status"]):
            self.assertFalse(agent_runtime.automatic_command(full,argv,root),argv)
        self.assertFalse(agent_runtime.automatic_command(full,["npm","test"],str(Path(root).parent)))
        self.assertFalse(agent_runtime.automatic_command({**full,"full_auto":False},["git","status"],root))
        for mode in ("read","workspace"):
            self.assertFalse(agent_runtime.automatic_command(agent_runtime.effective_scope(raw,mode),["git","status"],root))

    def test_focused_source_is_preloaded_once_with_full_text_and_real_hash(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        path=self.root/"large.py"
        original="".join("value_"+str(i)+" = "+str(i)+" # source fixture\n" for i in range(516))
        path.write_bytes(original.encode())
        self.assertGreater(path.stat().st_size,12000)
        self.assertLessEqual(path.stat().st_size,32000)
        import hashlib
        sha=hashlib.sha256(original.encode()).hexdigest()
        task="ابتدا فایل large.py را بررسی کن و تغییر ضروری را واقعاً پیاده‌سازی کن."
        proposals=iter([{"op":"patch","path":"large.py","expected":sha,
                         "old":"value_515 = 515","new":"value_515 = 999"},
                        {"op":"final","status":"done","text":"Updated."}])
        prompts=[];calls=[]
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):
                prompts.append(prompt)
                if len(prompts)==1:
                    self.first_fallback=kw.get("fallback_prompt")
                return validate(json.dumps(next(proposals)))
        def execute(s,a):
            calls.append(a["op"])
            return agent_runtime.transport(s,a)
        model=Model()
        result=agent_runtime.run(self.chat,task,scope,model,execute=execute,bootstrap=True)
        self.assertEqual(result["status"],"done",result)
        self.assertEqual(calls,["read_focus","patch"])
        self.assertIn("COMPLETE FOCUSED SOURCE",prompts[0])
        self.assertIn("value_0 = 0",prompts[0])
        self.assertIn("value_515 = 515",prompts[0])
        self.assertIn(sha,prompts[0])
        if model.first_fallback:
            self.assertIn("value_515 = 515",model.first_fallback)
        self.assertNotIn("COMPLETE FOCUSED SOURCE",prompts[1])
        self.assertIn("value_515 = 999",path.read_text())
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text(encoding="utf-8"))
        self.assertEqual(receipt["preflight"]["mode"],"focused_source")
        self.assertNotIn("text",receipt["preflight"])

    def test_focused_read_repetitions_do_not_execute_or_extend(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        calls=[]
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):
                return validate('{"op":"inspect","path":"main.py","query":"answer"}')
        def execute(s,a):
            calls.append(a["op"])
            return agent_runtime.transport(s,a)
        result=agent_runtime.run(self.chat,"Update main.py",scope,Model(),execute=execute,bootstrap=True)
        self.assertEqual(result["status"],"blocked",result)
        self.assertEqual(calls,["read_focus"])
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertEqual(receipt["budget_extensions"],[])
        self.assertTrue(receipt["suppressed"])

    def test_changing_inspect_query_without_new_results_is_not_progress(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            n=0
            def run(self,prompt,validate,**kw):
                self.n+=1
                return validate(json.dumps({"op":"inspect","path":"main.py","query":"query"+str(self.n)}))
        def execute(s,a):
            return {"ok":True,"files":[{"path":"main.py","bytes":9}],"matches":[{"path":"main.py","lines":[1]}]}
        result=agent_runtime.run(self.chat,"Update answer",scope,Model(),execute=execute)
        self.assertEqual(result["status"],"blocked")
        self.assertLessEqual(len(result["steps"]),1+agent_runtime.MAX_IDLE_STEPS)
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertEqual(receipt["budget_extensions"],[])

    def test_overlapping_read_ranges_do_not_count_as_new_progress(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            n=0
            def run(self,prompt,validate,**kw):
                self.n+=1
                return validate(json.dumps({"op":"read_range","path":"main.py","start":self.n,"end":120}))
        def execute(s,a):
            return {"ok":True,"text":"fixture\n","sha256":"abc","partial":True,
                    "start":a["start"],"end":a["end"],"total_lines":516,"next_start":121}
        result=agent_runtime.run(self.chat,"Update answer",scope,Model(),execute=execute)
        self.assertEqual(result["status"],"blocked")
        self.assertLessEqual(len(result["steps"]),1+agent_runtime.MAX_IDLE_STEPS)
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertEqual(receipt["budget_extensions"],[])

    def test_edit_discovery_does_not_extend_even_with_unique_reads(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            n=0
            def run(self,prompt,validate,**kw):
                self.n+=1
                kw["on_event"]("agent_request",self.last_model)
                return validate(json.dumps({"op":"read","path":"file"+str(self.n)+".py"}))
        def execute(s,a):return {"ok":True,"text":"fixture","sha256":"abc"}
        result=agent_runtime.run(self.chat,"Update answer",scope,Model(),execute=execute)
        self.assertEqual(result["status"],"blocked",result)
        self.assertEqual(len(result["steps"]),agent_runtime.MAX_EDIT_DISCOVERY_DECISIONS)
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertEqual(receipt["budget_extensions"],[])
        self.assertIn("No verified edit",receipt["stop_reason"])

    def test_edit_request_budget_stops_before_another_upstream_call(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        calls=[]
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):
                for i in range(agent_runtime.MAX_EDIT_DISCOVERY_REQUESTS+1):
                    kw["on_event"]("agent_request",self.last_model)
                    calls.append(i)
                raise AssertionError("Budget should stop before this point")
        result=agent_runtime.run(self.chat,"Update answer",scope,Model())
        self.assertEqual(result["status"],"blocked",result)
        self.assertEqual(len(calls),agent_runtime.MAX_EDIT_DISCOVERY_REQUESTS)
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertEqual(receipt["model_request_attempts"],agent_runtime.MAX_EDIT_DISCOVERY_REQUESTS)
        self.assertEqual(receipt["steps"],[])
        self.assertEqual(receipt["budget_extensions"],[])

    def test_progress_extends_past_sixteen_decisions_without_reapproval(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        actions=iter([{"op":"read","path":"file"+str(i)+".py"} for i in range(20)]+[
            {"op":"final","status":"done","text":"Inspected twenty files."}])
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):return validate(json.dumps(next(actions)))
        calls=[]
        def execute(s,a):
            calls.append(a)
            return {"ok":True,"text":"fixture","sha256":"abc"}
        result=agent_runtime.run(self.chat,"Inspect twenty files",scope,Model(),execute=execute)
        self.assertEqual(result["status"],"done",result)
        self.assertEqual(len(calls),20)
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertEqual(receipt["decision_budget"],32)
        self.assertEqual(len(receipt["budget_extensions"]),1)

    def test_identical_denied_command_never_prompts_again_and_stalls(self):
        scope={**self.scope,"ask_commands":True}
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):return validate('{"op":"request_command","argv":["git","push"]}')
        approvals=[]
        def approve(argv):
            approvals.append(argv);return False
        def execute(s,a):self.fail("Denied command must not run")
        result=agent_runtime.run(self.chat,"Inspect project",scope,Model(),execute=execute,approve=approve)
        self.assertEqual(approvals,[["git","push"]])
        self.assertEqual(result["status"],"blocked")
        self.assertIn("without new successful progress",result["answer"])
        self.assertEqual(result["steps"],[])

    def test_repeat_inspection_is_bounded_even_if_model_never_finishes(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):return validate('{"op":"list","path":"."}')
        calls=[]
        def execute(s,a):
            calls.append(a);return {"ok":True,"entries":[]}
        result=agent_runtime.run(self.chat,"Inspect project",scope,Model(),execute=execute)
        self.assertEqual(len(calls),1)
        self.assertEqual(result["status"],"blocked")
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertEqual(receipt["budget_extensions"],[])
        self.assertTrue(receipt["suppressed"])

    def test_repeated_discovery_preserves_source_and_next_range_for_switched_models(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        actions=iter([{"op":"list","path":"."},
                      {"op":"read_range","path":"main.py","start":1,"end":120}]
                     +[{"op":"list","path":"."} for _ in range(5)]
                     +[{"op":"final","status":"done","text":"Inspected."}])
        prompts=[]
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):
                prompts.append(prompt)
                self.last_model="fixture-"+str(len(prompts))
                return validate(json.dumps(next(actions)))
        calls=[]
        def execute(s,a):
            calls.append(a)
            if a["op"]=="list":
                return {"ok":True,"entries":[{"name":"main.py","type":"file"}]}
            return {"ok":True,"text":"answer=1\n","sha256":"abc","start":1,"end":1,
                    "total_lines":500,"next_start":2}
        result=agent_runtime.run(self.chat,"Inspect main.py",scope,Model(),execute=execute)
        self.assertEqual(result["status"],"done",result)
        self.assertEqual(len(calls),2)
        self.assertIn("answer=1",prompts[-1])
        self.assertIn('"next_start": 2',prompts[-1])
        self.assertIn("directory_memory",prompts[-1])
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertEqual(len(receipt["suppressed"]),5)
        self.assertEqual(receipt["suppressed"][0]["key"],["list","."])
        self.assertIn("model",receipt["suppressed"][0])

    def test_directory_memory_invalidates_after_command(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        proposals=iter([{"op":"list","path":"."},{"op":"command","index":0},
                        {"op":"list","path":"."},{"op":"final","status":"done","text":"Checked."}])
        calls=[]
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):return validate(json.dumps(next(proposals)))
        def execute(s,a):
            calls.append(a)
            return {"ok":True,"exit_code":0} if a["op"]=="command" else {"ok":True,"entries":[]}
        result=agent_runtime.run(self.chat,"Check project",scope,Model(),execute=execute)
        self.assertEqual(result["status"],"done",result)
        self.assertEqual([x["op"] for x in calls],["list","command","list"])

    def test_oversized_range_is_safely_narrowed(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        proposed={"op":"read_range","path":"main.py","start":101,"end":1000}
        action=agent_runtime.parse_action(json.dumps(proposed),scope,{}, {})
        self.assertEqual(action["start"],101)
        self.assertEqual(action["end"],220)
        with self.assertRaises(ValueError):
            agent_runtime.parse_action(json.dumps({**proposed,"start":0}),scope,{}, {})

    def test_persian_continuation_does_not_accept_read_only_completion(self):
        task="هر کاری نصفه مونده انجام بده."
        action={"op":"final","status":"done","text":"Done"}
        self.assertTrue(agent_runtime.premature_final(action,task,[{"op":"list"}],0,0))

    def test_persian_handoff_after_file_inspection_is_rejected(self):
        action = {"op":"final", "status":"blocked", "text":"آیا مایلید با خواندن فایل‌ها شروع کنیم تا لحن را تصحیح کنم؟"}
        self.assertTrue(agent_runtime.premature_final(action, "لحن را اصلاح کن", [{"op":"read"}], 0, 0))

    def test_compact_context_prefers_recent_historical_requirements(self):
        reference="old history "*1000+"RECENT REQUIREMENT: implement strategist"
        prompt=agent_runtime.compact_context("Continue the task",self.scope,{},[],[],reference)
        self.assertIn("RECENT REQUIREMENT: implement strategist",prompt)
        self.assertIn("Continue the task",prompt)

    def test_followup_diagnosis_is_local_and_continuation_keeps_original_objective(self):
        app=desktop.Application()
        identifier=self.chat["id"]
        app.dispatch({"action":"agent-scope-save","id":identifier,"scope":self.scope,"confirm":True})
        original="Inspect main.py and explain its value"
        actions=iter([{"op":"read","path":"main.py"},{"op":"final","status":"blocked","text":"Fixture stopped."},
                      {"op":"read","path":"main.py"},{"op":"final","status":"done","text":"Inspected."}])
        prompts=[]
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):
                prompts.append(prompt)
                return validate(json.dumps(next(actions)))
        with patch.object(desktop.smart,"Router",return_value=Model()) as make:
            result=app.dispatch({"action":"chat","id":identifier,"task":original})
            self.assertEqual(result["status"],"blocked")
            count=make.call_count
            diagnosis=app.dispatch({"action":"chat","id":identifier,"task":"چرا نمیتونی کارو پیش ببری؟"})
            self.assertEqual(diagnosis["status"],"answer")
            self.assertEqual(make.call_count,count)
            self.assertIn("Fixture stopped.",diagnosis["answer"])
            legacy_id = "a" * 32
            receipt = {"id":legacy_id, "chat":identifier, "status":"blocked", "scope":agent_runtime.validate_scope(self.scope,self.chat),
                       "objective":"ببین میتونی الان تغییری اعمال کنی؟", "steps":[]}
            agent_runtime.journal_path(legacy_id).write_text(json.dumps(receipt), encoding="utf-8")
            history.add_message(identifier, "assistant", "Execution status: blocked\nRun ID: " + legacy_id, "fixture")
            result=app.dispatch({"action":"chat","id":identifier,"task":"ببین میتونی الان تغییری اعمال کنی؟"})
            self.assertEqual(result["status"],"done",result)
            self.assertIn("CURRENT USER OBJECTIVE:\n"+original,prompts[-1])
            self.assertEqual((self.root/"main.py").read_text(),"answer=1\n")

    def test_action_decoder_accepts_single_fence_not_ambiguous_commands(self):
        raw='{"op":"read","path":"main.py"}'
        fence=chr(96)*3
        self.assertEqual(agent_runtime.parse_action(fence+"json\n"+raw+"\n"+fence,self.scope,{},{}),json.loads(raw))
        for bad in (raw+raw,'{"op":"read","op":"write","path":"main.py"}',
                    "Explanation: "+raw, '{"op":"read","path":"../other.py"}'):
            with self.assertRaises(agent_runtime.smart.ActionValidationError):
                agent_runtime.parse_action(bad,self.scope,{}, {})
        with self.assertRaisesRegex(agent_runtime.smart.ActionValidationError,"Read that exact file"):
            agent_runtime.parse_action('{"op":"write","path":"main.py","expected":"missing","text":"x=2"}',self.scope,{},{})

    def test_native_tool_schema_respects_access(self):
        readonly=agent_runtime.effective_scope(self.scope,"read")
        names=[t["function"]["name"] for t in agent_runtime.agent_tools(readonly,{},0)]
        self.assertEqual(names,["list","inspect","read","read_range","final"])
        names=[t["function"]["name"] for t in agent_runtime.agent_tools(self.scope,{0:2},0)]
        self.assertNotIn("command",names)
        self.assertIn("write",names)

    def test_real_native_agent_loop_recovers_and_writes_file(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        smart=agent_runtime.smart
        c=smart.Candidate(smart.Provider("cloudflare","https://example.test","","catalog",private=True),"@cf/zai-org/glm-4.7-flash")
        router=smart.Router("free",0,False,attempts=3)
        observed=[]
        def fixture(provider,endpoint,body):
            index=len(observed)
            observed.append(body)
            self.assertEqual(endpoint,"/chat/completions")
            self.assertIn("tools",body)
            if index==0:name,args="read",{"path":"main.py"}
            elif index==1:
                name,args="write",{"path":"main.py","expected":"wrong-hash","text":"answer=999\n"}
            elif index==2:
                prompt=body["messages"][-1]["content"]
                self.assertIn("Expected hash does not match",prompt)
                self.assertNotIn("answer=999",prompt)
                self.assertEqual((self.root/"main.py").read_text(),"answer=1\n")
                name,args="write",{"path":"main.py","expected":agent_runtime.hashlib.sha256((self.root/"main.py").read_bytes()).hexdigest(),"text":"answer=2\n"}
            elif index==3:name,args="command",{"index":0}
            elif index==4:name,args="final",{"status":"done","text":"Changed and tested."}
            else:self.fail("Unexpected repeated operation")
            return {"choices":[{"finish_reason":"tool_calls","message":{"content":None,"tool_calls":[{"type":"function","function":{"name":name,"arguments":json.dumps(args)}}]}}]}
        with patch.object(router,"candidates",return_value=[c]),patch.object(smart,"transport",side_effect=fixture):
            result=agent_runtime.run(self.chat,"Change answer to 2 and test it",scope,router)
        self.assertEqual(result["status"],"done",result)
        self.assertEqual((self.root/"main.py").read_text(),"answer=2\n")
        self.assertEqual(len(observed),5)
        self.assertEqual([x["op"] for x in result["steps"]],["read","write","command"])
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertIn("Expected hash does not match",receipt["decision_errors"][0]["reason"])
        self.assertNotIn("answer=999",json.dumps(receipt))
        self.assertEqual(router.premium_left,0)

    def test_missing_read_recovers_without_executing_proposed_write(self):
        scope=agent_runtime.validate_scope(self.scope,self.chat)
        actions=iter([{"op":"write","path":str(Path(scope["root"])/"main.py"),"expected":"missing","text":"answer=999\n"},
                      {"op":"write","path":"./main.py","expected":agent_runtime.hashlib.sha256((self.root/"main.py").read_bytes()).hexdigest(),"text":"answer=2\n"},
                      {"op":"final","status":"done","text":"Updated."}])
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):
                self_prompt=next(actions)
                return validate(json.dumps(self_prompt))
        result=agent_runtime.run(self.chat,"Change answer to 2",scope,Model())
        self.assertEqual(result["status"],"done",result)
        self.assertEqual([x["op"] for x in result["steps"]],["read","write"])
        self.assertEqual((self.root/"main.py").read_text(),"answer=2\n")
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text())
        self.assertEqual(receipt["recoveries"][0]["kind"],"read_before_write")
        self.assertNotIn("answer=999",json.dumps(receipt))

    def test_terminal_project_relative_cwd_and_absolute_path_scope(self):
        scope={**self.scope,"full":True}
        obj={"op":"terminal","cwd":".","argv":["git","status"]}
        result=agent_runtime.parse_action(json.dumps(obj),scope,{}, {})
        self.assertEqual(result["cwd"],str(self.root))
        remote={**scope,"kind":"ssh","root":"/opt/my-project"}
        result=agent_runtime.parse_action(json.dumps({**obj,"cwd":"src"}),remote,{}, {})
        self.assertEqual(result["cwd"],"/opt/my-project/src")
        for path in ("../outside.py","/other-project/main.py"):
            with self.assertRaises(agent_runtime.smart.ActionValidationError):
                agent_runtime.parse_action(json.dumps({"op":"read","path":path}),remote,{}, {})
        with self.assertRaises(agent_runtime.smart.ActionValidationError):
            agent_runtime.parse_action(json.dumps({**obj,"cwd":"../outside"}),remote,{}, {})

    def test_compact_context_retains_objective_and_marks_omitted_source(self):
        scope=self.scope
        task="Current objective: change only the requested file."
        menu={"project_root":str(self.root),"write_enabled":True}
        latest={"action":{"op":"read","path":"main.py"},"result":{"ok":True,"text":"x"*11999,"sha256":"abc"}}
        prompt=agent_runtime.compact_context(task,scope,menu,[],[latest],"history "*2000)
        self.assertIn(task,prompt)
        self.assertIn("source_omitted",prompt)
        self.assertNotIn("x"*100,prompt)
        self.assertLess(agent_runtime.smart.estimate_tokens(prompt),7000)
        self.assertIn(str(self.root).replace("\\","\\\\"),prompt)

    def test_scope_and_approval(self):
        with self.assertRaises(ValueError):
            desktop.Application().dispatch({"action":"agent-run","id":self.chat["id"],"scope":self.scope,"task":"Edit"})
        for obj in [{"op":"read","path":"../other.py"},{"op":"read","path":".env"},
                    {"op":"write","path":"main.py","expected":"missing","text":"x=1"},
                    {"op":"command","index":99},{"op":"shell","command":"echo bad"}]:
            with self.assertRaises(ValueError):agent_runtime.parse_action(json.dumps(obj),self.scope,{}, {})
        self.assertFalse(agent_runtime.transport(self.scope,{"op":"read","path":"../other.py"})["ok"])
    def test_proposed_command_needs_exact_approval(self):
        scope={**self.scope,"ask_commands":True}
        actions=iter([{"op":"request_command","argv":["git","status"]},
                      {"op":"request_command","argv":["git","diff"]},
                      {"op":"final","status":"done","text":"Checked approved command."}])
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):return validate(json.dumps(next(actions)))
        executed=[]
        def execute(s,a):
            executed.append((s["commands"],a))
            return {"ok":True,"exit_code":0}
        r=agent_runtime.run(self.chat,"Check project",scope,Model(),execute=execute,
                            approve=lambda argv:argv==["git","diff"])
        self.assertEqual(executed,[([["git","diff"]],{"op":"command","index":0})])
        self.assertEqual(r["status"],"done")
    @unittest.skipUnless(os.environ.get("ECONOMY_TEST_SSH_ALIAS"),"real SSH fixture not enabled")
    def test_real_ssh_read_write_command(self):
        alias=os.environ["ECONOMY_TEST_SSH_ALIAS"]
        remote={**self.scope,"kind":"ssh","target":alias,
                "commands":[["python3","-c","from pathlib import Path; assert Path('main.py').read_text() == 'answer=2\\n'"]]}
        remote=agent_runtime.validate_scope(remote,self.chat)
        read=agent_runtime.transport(remote,{"op":"read","path":"main.py"})
        self.assertTrue(read["ok"],read)
        written=agent_runtime.transport(remote,{"op":"write","path":"main.py","expected":read["sha256"],"text":"answer=2\n"})
        self.assertTrue(written.get("verified"),written)
        result=agent_runtime.transport(remote,{"op":"command","index":0})
        self.assertTrue(result["ok"],result)
        self.assertEqual((self.root/"main.py").read_text(),"answer=2\n")

    @unittest.skipUnless(os.environ.get("ECONOMY_TEST_SSH_ALIAS"),"real SSH fixture not enabled")
    def test_linked_chat_executes_over_real_ssh(self):
        remote={**self.scope,"kind":"ssh","target":os.environ["ECONOMY_TEST_SSH_ALIAS"],
                "commands":[["python3","-c","from pathlib import Path; assert Path('main.py').read_text() == 'answer=2\\n'"]]}
        app=desktop.Application();identifier=self.chat["id"]
        scope=app.dispatch({"action":"agent-scope-save","id":identifier,"scope":remote,"confirm":True})["scope"]
        sha=agent_runtime.transport(scope,{"op":"read","path":"main.py"})["sha256"]
        actions=iter([{"op":"read","path":"main.py"},
                      {"op":"write","path":"main.py","expected":sha,"text":"answer=2\n"},
                      {"op":"command","index":0},{"op":"final","status":"done","text":"Changed on SSH."}])
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):return validate(json.dumps(next(actions)))
        with patch.object(desktop.smart,"Router",return_value=Model()):
            result=app.dispatch({"action":"chat","id":identifier,"task":"Update project on SSH","agent_access":"workspace"})
        self.assertEqual(result["status"],"done")
        self.assertEqual((self.root/"main.py").read_text(),"answer=2\n")
    def test_ssh_fixed_command_and_uncertain_stop(self):
        remote={**self.scope,"kind":"ssh","target":"fixture","root":"/opt/project"}
        with patch.object(agent_runtime.integrations,"ssh_aliases",return_value=["fixture"]),patch.object(agent_runtime.integrations,"ssh_history",return_value=[]):
            remote=agent_runtime.validate_scope(remote,self.chat)
        with patch.object(agent_runtime.shutil,"which",return_value="ssh"),patch.object(agent_runtime.subprocess,"run") as call:
            call.return_value.returncode=0;call.return_value.stdout=b'{"ok":true,"entries":[]}'
            self.assertTrue(agent_runtime.transport(remote,{"op":"list","path":"."})["ok"])
            args=call.call_args.args[0]
            self.assertEqual(args[-2:],["fixture","python3 -I -"])
            self.assertIn("StrictHostKeyChecking=yes",args)
            self.assertIn("ForwardAgent=no",args)
            self.assertNotIn("/opt/project",args)
        class Model:
            mode="free";premium_left=0;public=False;last_model="fixture"
            def run(self,prompt,validate,**kw):return validate('{"op":"command","index":0}')
        calls=[]
        def execute(scope,action):
            calls.append(action)
            return {"ok":False,"uncertain":True}
        result=agent_runtime.run(self.chat,"Run approved test",remote,Model(),execute=execute)
        self.assertEqual(result["status"],"uncertain")
        self.assertEqual(len(calls),1)
