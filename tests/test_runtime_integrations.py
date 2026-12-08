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
