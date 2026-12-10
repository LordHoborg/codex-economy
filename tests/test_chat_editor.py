import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import shutil
import subprocess

import agent_runtime
import aider_pilot
import chat_editor
import desktop
import history

class ChatEditorTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base=Path(self.temp.name).resolve()
        env=patch.dict(os.environ,{"CODEX_ECONOMY_HOME":str(base/"state")})
        env.start();self.addCleanup(env.stop)
        self.root=base/"project";self.root.mkdir()
        (self.root/"main.py").write_bytes(b"from contract import LIMIT\nanswer = 1\n")
        (self.root/"contract.py").write_bytes(b"LIMIT = 2\n")
        (self.root/"test_main.py").write_bytes(
            b"import unittest\nfrom main import answer\nfrom contract import LIMIT\nclass TestAnswer(unittest.TestCase):\n    def test_answer(self):\n        self.assertEqual(answer, LIMIT)\n")
        self.chat=history.get_chat(history.create_chat("Chat editor fixture",str(self.root)))
        self.saved={"kind":"local","target":"","root":str(self.root),"write":True,
                    "commands":[["python","-m","unittest","test_main"]]}
        self.scope={**self.saved,"pinned":True}
        self.task="Fix main.py so answer equals LIMIT; run tests."
        self.approvals=[]

    def candidate(self,root,names,task,**kwargs):
        self.assertEqual(names,["main.py"])
        self.assertEqual(kwargs["reference_names"],["contract.py"])
        self.assertFalse(kwargs["independent_review"])
        before={n:(root/n).read_bytes() for n in [*names,*kwargs["reference_names"]]}
        after={"main.py":before["main.py"].replace(b"answer = 1",b"answer = LIMIT")}
        kwargs["candidate_sink"](before,after)
        return {"status":"proposal","changed_files":["main.py"],"syntax_checked":True,
                "reference_files":kwargs["reference_names"],"models":["fixture/editor"],
                "semantic_review":{"status":"not_requested"},
                "patch_replay":{"status":"passed"},"ruff":{"status":"no_new_critical_diagnostics"},
                "route_attempts":1},aider_pilot.patch_bytes({"main.py":before["main.py"]},after)

    def approve(self,details):
        self.approvals.append(details)
        self.assertIn("+answer = LIMIT",details["patch"])
        self.assertIn("contract.py",details["references"])
        self.assertEqual((self.root/"main.py").read_bytes(),b"from contract import LIMIT\nanswer = 1\n")
        return True

    def run_fixture(self,**kwargs):
        options={"pilot":self.candidate,"approve":self.approve,"preflight":lambda *a:{"status":"passed","baseline":"failed_or_incomplete"}}
        options.update(kwargs)
        return chat_editor.run(self.chat,self.task,self.scope,"main.py",**options)

    def test_real_scoped_write_and_existing_test_after_one_approval(self):
        result=self.run_fixture()
        self.assertEqual(result["status"],"done",result)
        self.assertEqual(len(self.approvals),1)
        self.assertEqual(self.approvals[0]["test_argv"],["python","-m","unittest","test_main"])
        self.assertEqual([x["op"] for x in result["steps"]],["patch","command"])
        self.assertTrue(result["steps"][0]["verified"])
        self.assertIn("Behavioral test: passed",result["answer"])
        self.assertEqual((self.root/"main.py").read_bytes(),b"from contract import LIMIT\nanswer = LIMIT\n")
        self.assertEqual((self.root/"contract.py").read_bytes(),b"LIMIT = 2\n")
        receipt=json.loads(agent_runtime.journal_path(result["run_id"]).read_text(encoding="utf-8"))
        self.assertEqual(receipt["engine"],"aider")
        self.assertEqual(receipt["behavioral_test"],"passed")
        self.assertNotIn("editor_diagnostics",receipt["editor_report"])
        self.assertNotIn("text",receipt["steps"][0])

    def test_denial_never_changes_original_or_executes_test(self):
        result=self.run_fixture(approve=lambda details:False)
        self.assertEqual(result["status"],"blocked",result)
        self.assertEqual(result["steps"],[])
        self.assertEqual((self.root/"main.py").read_bytes(),b"from contract import LIMIT\nanswer = 1\n")

    def test_routing_failure_is_visible_without_claiming_review_ran(self):
        def pilot(*args,**kwargs):
            return {"status":"blocked","rounds":[{"outcome":"routing_failed"}],
                    "successful_editor_responses":0,"routing_failures":[{"stage":"edit","model":"fixture/local","category":"timeout","provider_wide":False}],
                    "routing_exhausted":[{"stage":"edit","estimated_input_tokens":20000,"discovered_providers":["fixture"],"eligible_providers":["fixture"],"request_size_limited_providers":[],"untried_providers":[]}],
                    "semantic_review":{"status":"not_run"},"patch_replay":{"status":"not_applicable"},"ruff":{"status":"not_applicable"}},b""
        result=self.run_fixture(pilot=pilot,approve=lambda _:self.fail("No candidate to approve"))
        self.assertEqual(result["status"],"blocked")
        self.assertIn("did not receive a usable model response",result["answer"])
        self.assertIn("fixture/local / timeout",result["answer"])
        self.assertIn("independent review=not_run",result["answer"])
        self.assertIn("Eligible providers (edit): fixture",result["answer"])
        self.assertEqual(result["steps"],[])

    def test_reviewer_concern_prevents_approval_and_mutation(self):
        def pilot(*args,**kwargs):
            report,diff=self.candidate(*args,**kwargs)
            report["status"]="review_required"
            report["semantic_review"]={"status":"concerns"}
            report["editor_diagnostics"]=[{"review_findings":["Missing schema contract."]}]
            return report,diff
        result=self.run_fixture(pilot=pilot,approve=lambda _:self.fail("Do not approve an unsuitable candidate"))
        self.assertEqual(result["status"],"blocked",result)
        self.assertIn("Missing schema contract",result["answer"])
        self.assertEqual(result["steps"],[])
        self.assertEqual((self.root/"main.py").read_bytes(),b"from contract import LIMIT\nanswer = 1\n")

    def test_changed_reference_after_approval_blocks_write(self):
        def approve(details):
            (self.root/"contract.py").write_bytes(b"LIMIT = 3\n")
            return True
        result=self.run_fixture(approve=approve)
        self.assertEqual(result["status"],"blocked",result)
        self.assertEqual(result["steps"],[])
        self.assertEqual((self.root/"main.py").read_bytes(),b"from contract import LIMIT\nanswer = 1\n")

    def test_no_test_is_not_task_completion(self):
        (self.root/"test_main.py").unlink()
        result=self.run_fixture(pilot=lambda *a, **k: self.fail("Requested test must be selected before editing"))
        self.assertEqual(result["status"],"blocked",result)
        self.assertEqual(result["steps"],[])
        self.assertIn("No matching authorized test",result["answer"])
        self.assertEqual(self.approvals,[])
        self.assertIn(b"answer = 1",(self.root/"main.py").read_bytes())

    def test_failed_isolated_candidate_never_touches_original(self):
        def preflight(root,before,after,test):
            self.assertEqual(len(self.approvals),1)
            self.assertEqual((root/"main.py").read_bytes(),before["main.py"])
            self.assertIn(b"answer = LIMIT",after["main.py"])
            return {"status":"failed","baseline":"passed","reason":"Fixture regression"}
        result=self.run_fixture(preflight=preflight)
        self.assertEqual(result["status"],"blocked",result)
        self.assertEqual(result["steps"],[])
        self.assertIn("Isolated pre-apply test: failed",result["answer"])
        self.assertIn(b"answer = 1",(self.root/"main.py").read_bytes())

    def test_unavailable_isolated_test_never_touches_original(self):
        result=self.run_fixture(preflight=lambda *args:{"status":"unavailable","reason":"Fixture missing image"})
        self.assertEqual(result["status"],"blocked",result)
        self.assertEqual(result["steps"],[])
        self.assertIn("Fixture missing image",result["answer"])
        self.assertIn(b"answer = 1",(self.root/"main.py").read_bytes())

    def test_snapshot_distinguishes_python_calls_from_credential_literals(self):
        source = ("password = request.form.get('password', '')\n"
                  "if current_password:\n"
                  "    do_something.call()\n")
        verify = chat_editor.verification.project_source_has_secret
        self.assertFalse(verify(source, python=True))
        for secret in ('password = "example-test-value"', 'password = example_test_value',
                       'data = """password:\n    example_test_value()\n"""',
                       '# password = example_test_value()'):
            with self.subTest(secret=secret):
                self.assertTrue(verify(secret, python=True))
        self.assertTrue(verify(source, python=False))

    def test_preapply_uses_original_test_snapshot_and_checks_both_versions(self):
        test=chat_editor.test_for(self.root,"main.py",self.task,self.scope)
        before={n:(self.root/n).read_bytes() for n in ("main.py","contract.py")}
        after={"main.py":before["main.py"].replace(b"answer = 1",b"answer = LIMIT")}
        calls=[]
        class Gate:
            def __init__(self,root,names,local_only=False):
                self.tests={names[0]:{"sha256":test["sha256"]}}
                if not local_only:raise AssertionError("Must use a verified local engine")
            def check(self,edits,records):
                calls.append((edits,records))
                if not edits:raise chat_editor.verification.AcceptanceFailure("Baseline fails")
        with patch.object(chat_editor.verification,"PythonGate",Gate):
            result=chat_editor.preapply_test(self.root,before,after,test)
        self.assertEqual(result,{"status":"passed","baseline":"failed_or_incomplete"})
        self.assertEqual(len(calls),2)
        self.assertEqual(calls[0][0],{})
        self.assertIn("answer = LIMIT",calls[1][0]["main.py"])
        self.assertEqual((self.root/"main.py").read_bytes(),before["main.py"])

    @unittest.skipUnless(os.environ.get("ECONOMY_AIDER_DOCKER_TEST")=="1","optional real local Docker gate")
    def test_real_docker_preapply_pass_and_regression_without_original_write(self):
        test=chat_editor.test_for(self.root,"main.py",self.task,self.scope)
        before={n:(self.root/n).read_bytes() for n in ("main.py","contract.py")}
        after={"main.py":before["main.py"].replace(b"answer = 1",b"answer = LIMIT")}
        result=chat_editor.preapply_test(self.root,before,after,test)
        self.assertEqual(result,{"status":"passed","baseline":"failed_or_incomplete"},result)
        bad={"main.py":before["main.py"].replace(b"answer = 1",b"answer = 3")}
        result=chat_editor.preapply_test(self.root,before,bad,test)
        self.assertEqual(result["status"],"failed",result)
        self.assertEqual((self.root/"main.py").read_bytes(),before["main.py"])

    def test_failed_or_zero_test_result_is_not_completion(self):
        (self.root/"test_main.py").write_bytes(
            b"import unittest\nclass TestWrong(unittest.TestCase):\n    def test_wrong(self): self.assertEqual(1,2)\n")
        result=self.run_fixture()
        self.assertEqual(result["status"],"blocked",result)
        self.assertIn("Behavioral test: failed_or_unverified",result["answer"])
        self.assertTrue(result["steps"][0]["verified"])
        self.assertFalse(chat_editor.test_evidence({"ok":True,"output":"Ran 0 tests\nOK"}))
        self.assertFalse(chat_editor.test_evidence({"ok":True,"output":"Ran 2 tests\nOK (skipped=2)"}))

    def test_read_only_and_nonfocused_messages_do_not_route_to_editor(self):
        self.assertIsNone(chat_editor.target_for("Explain main.py",self.scope))
        self.assertIsNone(chat_editor.target_for(self.task,{**self.scope,"write":False}))
        self.assertIsNone(chat_editor.target_for(self.task,{**self.scope,"kind":"ssh"}))
        self.assertIsNone(chat_editor.target_for("Fix main.py and contract.py",self.scope))
        self.assertEqual(chat_editor.target_for(self.task,self.scope),"main.py")
        self.assertEqual(chat_editor.target_for("Fix main.py and run test_main.py",self.scope),"main.py")
        persian = "ابتدا main.py را بررسی و اصلاح کن، قرارداد داده‌های contract.py را رعایت کن و تست test_main.py را اجرا کن."
        self.assertEqual(chat_editor.target_for(persian, self.scope), "main.py")
        self.assertEqual(chat_editor.references_for(self.root, "main.py", persian), ["contract.py"])
        self.assertIsNone(chat_editor.target_for(persian + " همچنین contract.py را ویرایش کن.", self.scope))

    def test_internal_reviewed_write_cannot_be_proposed_by_model_or_read_only_scope(self):
        raw=(self.root/"main.py").read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        action={"op":"apply_reviewed_candidate","path":"main.py","expected":digest,
                "guards":{"main.py":digest},"text":"answer=2\n"}
        with self.assertRaises(ValueError):agent_runtime.parse_action(json.dumps(action),self.scope,{}, {})
        with self.assertRaises(ValueError):agent_runtime.transport({**self.scope,"write":False},action)
        with self.assertRaises(ValueError):agent_runtime.transport({**self.scope,"pinned":False},action)

    def test_ordinary_chat_routes_directly_to_specialist_not_native_discovery(self):
        app=desktop.Application()
        app.dispatch({"action":"agent-scope-save","id":self.chat["id"],"scope":self.saved,"confirm":True})
        task = self.task + " Respect the contract in contract.py."
        actual=chat_editor.run
        def run(*args,**kwargs):return actual(*args,**kwargs,pilot=self.candidate,preflight=lambda *a:{"status":"passed"})
        with patch.object(chat_editor,"run",side_effect=run),patch.object(app,"_approve_chat_patch",side_effect=lambda i,s,d,stopped:self.approve(d)),patch.object(agent_runtime,"run",side_effect=AssertionError("Native discovery must not run")):
            result=app.dispatch({"action":"chat","id":self.chat["id"],"task":task})
        self.assertEqual(result["status"],"done",result)
        self.assertIn("Engine: Aider",result["answer"])
        receipt,objective=agent_runtime.prior_run(history.get_chat(self.chat["id"]),self.scope)
        self.assertEqual(objective,task)
        self.assertEqual(receipt["engine"],"aider")
        self.assertEqual(receipt["model_request_attempts"], 1)

    def saved_review_receipt(self):
        original={"main.py":(self.root/"main.py").read_bytes()}
        candidate={"main.py":original["main.py"].replace(b"answer = 1",b"answer = LIMIT")}
        report={"status":"review_required","changed_files":["main.py"],"syntax_checked":True,
                "reference_files":["contract.py"],"models":["fixture/editor"],
                "semantic_review":{"status":"unavailable"},"patch_replay":{"status":"passed"},
                "ruff":{"status":"no_new_critical_diagnostics"}}
        aider_pilot.save_proposal(report,aider_pilot.patch_bytes(original,candidate))
        return {"id":"a"*32,"chat":self.chat["id"],"scope":{"kind":"local","root":self.scope["root"],"target":"","port":0},
                "objective":self.task,"engine":"aider","status":"blocked","steps":[],"editor_report":report}

    def test_resume_rejects_other_chat_or_completed_mutation(self):
        receipt=self.saved_review_receipt()
        self.assertTrue(chat_editor.can_resume_review(receipt,self.chat,self.task,self.scope,"main.py"))
        self.assertFalse(chat_editor.can_resume_review({**receipt,"chat":"other"},self.chat,self.task,self.scope,"main.py"))
        self.assertFalse(chat_editor.can_resume_review({**receipt,"steps":[{"op":"patch"}]},self.chat,self.task,self.scope,"main.py"))

    def test_saved_patch_hash_tamper_refused_before_any_model_request(self):
        receipt=self.saved_review_receipt()
        report=receipt["editor_report"]
        Path(report["patch_path"]).write_bytes(b"tampered patch")
        with self.assertRaisesRegex(ValueError,"Saved proposal changed"):
            aider_pilot.resume_review(self.root,"main.py",self.task,report,router=object())
        self.assertIn(b"answer = 1",(self.root/"main.py").read_bytes())

    def test_saved_source_hash_change_refused_before_any_model_request(self):
        receipt=self.saved_review_receipt()
        report=receipt["editor_report"]
        report["source_hashes"]={n:hashlib.sha256((self.root/n).read_bytes()).hexdigest() for n in ("main.py","contract.py")}
        (self.root/"contract.py").write_bytes(b"LIMIT = 3\n")
        with self.assertRaisesRegex(ValueError,"source or reference changed"):
            aider_pilot.resume_review(self.root,"main.py",self.task,report,router=object())

    @unittest.skipUnless(os.environ.get("ECONOMY_AIDER_REAL_TEST")=="1","optional actual Git and Ruff integration")
    def test_continue_reuses_legacy_patch_without_editing_model(self):
        class FixtureReviewRouter:
            mode="free";premium_left=0;public=False;last_model=""
            def __init__(self):self.calls=[]
            def run(self,prompt,**kwargs):
                self.calls.append((prompt,kwargs))
                if self.editor_excluded_models!={"fixture/editor"}:raise AssertionError("Original editor must be excluded.")
                self.last_model="fixture/reviewer"
                kwargs["on_event"]("route",self.last_model)
                return kwargs["validate"]('{"verdict":"no_concerns","findings":[]}')
        router=FixtureReviewRouter()
        receipt=self.saved_review_receipt()
        app=desktop.Application()
        app.dispatch({"action":"agent-scope-save","id":self.chat["id"],"scope":self.saved,"confirm":True})
        # Use the same receipt format saved by 0.25.1 (no original fingerprints).
        # Explicit continuation must review the original candidate, not regenerate it.
        import economy
        economy.atomic_write(agent_runtime.journal_path(receipt["id"]),json.dumps(receipt))
        history.add_message(self.chat["id"],"user",self.task)
        history.add_message(self.chat["id"],"assistant","Execution status: blocked\nRun ID: "+receipt["id"],"fixture/editor")
        actual=chat_editor.run
        def resume_pilot(*args,**kwargs):
            return aider_pilot.resume_review(*args,**kwargs,router=router)
        def run(*args,**kwargs):
            return actual(*args,**kwargs,pilot=lambda *a,**k:self.fail("Must not regenerate"),resume_pilot=resume_pilot,preflight=lambda *a:{"status":"passed"})
        with patch.object(chat_editor,"run",side_effect=run),patch.object(app,"_approve_chat_patch",side_effect=lambda i,s,d,stopped:self.approve(d)),patch.object(agent_runtime,"run",side_effect=AssertionError("No native discovery")):
            result=app.dispatch({"action":"chat","id":self.chat["id"],"task":"continue"})
        self.assertEqual(result["status"],"done",result)
        self.assertIn("Saved patch reused",result["answer"])
        self.assertEqual(len(router.calls),1)
        self.assertIn("LIMIT = 2",router.calls[0][0])
        self.assertIn("+answer = LIMIT",router.calls[0][0])
        saved=json.loads(agent_runtime.journal_path(result["run_id"]).read_text(encoding="utf-8"))
        self.assertEqual(saved["resumed_from"],receipt["id"])
        self.assertEqual(saved["editor_report"]["editor_requests"],0)
        self.assertEqual(saved["editor_report"]["route_attempts"],1)
        self.assertEqual(saved["behavioral_test"],"passed")
        self.assertEqual((self.root/"main.py").read_bytes(),b"from contract import LIMIT\nanswer = LIMIT\n")

    @unittest.skipUnless(os.environ.get("ECONOMY_AIDER_REAL_TEST")=="1","optional actual Aider, Git and Ruff integration")
    def test_real_aider_to_normal_chat_write_and_behavioral_test(self):
        class FixtureRouter:
            mode="free";premium_left=0;public=False;last_model=""
            def run(self,prompt,**kwargs):
                if kwargs.get("validate"):
                    self.last_model="fixture/reviewer"
                    kwargs["on_event"]("route",self.last_model)
                    return kwargs["validate"]('{"verdict":"no_concerns","findings":[]}')
                self.last_model="fixture/editor"
                kwargs["on_event"]("route",self.last_model)
                return "main.py\n"+chr(96)*3+"python\n<<<<<<< SEARCH\nanswer = 1\n=======\nanswer = LIMIT\n>>>>>>> REPLACE\n"+chr(96)*3+"\n"
        actual=chat_editor.run
        def real_pilot(*args,**kwargs):
            return aider_pilot.run_pilot(*args,**kwargs,executable=shutil.which("aider"),router=FixtureRouter())
        def run(*args,**kwargs):return actual(*args,**kwargs,pilot=real_pilot,preflight=lambda *a:{"status":"passed"})
        app=desktop.Application()
        app.dispatch({"action":"agent-scope-save","id":self.chat["id"],"scope":self.saved,"confirm":True})
        with patch.object(chat_editor,"run",side_effect=run),patch.object(app,"_approve_chat_patch",side_effect=lambda i,s,d,stopped:self.approve(d)),patch.object(agent_runtime,"run",side_effect=AssertionError("No native discovery")):
            result=app.dispatch({"action":"chat","id":self.chat["id"],"task":self.task})
        self.assertEqual(result["status"],"done",result)
        self.assertIn("Behavioral test: passed",result["answer"])
        self.assertEqual((self.root/"main.py").read_bytes(),b"from contract import LIMIT\nanswer = LIMIT\n")


class ProjectEnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base=Path(self.temp.name).resolve()
        env=patch.dict(os.environ,{"CODEX_ECONOMY_HOME":str(base/"state")})
        env.start();self.addCleanup(env.stop)
        self.root=base/"project";self.root.mkdir()
        (self.root/"studio").mkdir();(self.root/"tests").mkdir()
        (self.root/"studio"/"__init__.py").write_bytes(b"")
        (self.root/"tests"/"__init__.py").write_bytes(b"")
        (self.root/"studio"/"ai.py").write_text("from .rubric import LIMIT\nanswer = 1\n",encoding="utf-8")
        (self.root/"studio"/"rubric.py").write_text("LIMIT = 2\n",encoding="utf-8")
        (self.root/"studio"/"web.py").write_text("from flask import Flask\napp = Flask(__name__)\n",encoding="utf-8")
        test=("import unittest\nfrom studio import ai, web\nfrom jsonschema import validate\n"
              "class TestStudio(unittest.TestCase):\n"
              "    def test_contract(self):\n"
              "        validate(ai.answer, {'type':'integer','const':2})\n"
              "        self.assertEqual(web.app.name, 'studio.web')\n")
        # A project-wide test larger than the old 12 and 32 KiB limits.
        (self.root/"tests"/"test_studio.py").write_text(test+"# "+("x"*40000)+"\n",encoding="utf-8")
        (self.root/"requirements.txt").write_text("Flask==3.1.3\njsonschema==4.26.0\n",encoding="utf-8")
        (self.root/"untracked.py").write_text("raise RuntimeError('not part of snapshot')\n",encoding="utf-8")
        (self.root/".env").write_text("PRIVATE_VALUE=hidden\n",encoding="utf-8")
        git=shutil.which("git")
        if not git:self.skipTest("Git required")
        def command(*args):subprocess.run([git,"-C",str(self.root),*args],check=True,capture_output=True,timeout=15)
        command("init")
        command("add","studio","tests","requirements.txt",".env")
        self.target="studio/ai.py";self.test_path="tests/test_studio.py"
        self.task="Fix studio/ai.py to use LIMIT; run tests."
        self.scope={"kind":"local","root":str(self.root),"target":"","port":0,"pinned":True,"write":True,"full":True}
        self.verification=chat_editor.verification

    def test_exact_requirements_only(self):
        f=self.verification.pinned_requirements
        self.assertEqual(f(b"# note\nFlask==3.1.3\njsonschema==4.26.0\n"),["flask==3.1.3","jsonschema==4.26.0"])
        for bad in (b"flask>=3",b"-r extra.txt",b"--index-url https://example.com",b"a @ https://example.com/a.whl",
                    b"git+https://example.com/a",b"flask==3; os_name=='posix'",b"flask==3\nFlask==4"):
            with self.assertRaises(ValueError):f(bad)

    def test_project_wide_test_and_tracked_snapshot(self):
        test=chat_editor.test_for(self.root,self.target,self.task,self.scope)
        self.assertEqual(test["path"],self.test_path)
        plan=self.verification.project_test_plan(self.root,self.target,self.test_path)
        self.assertGreater(len(plan["records"][self.test_path]["content"]),32000)
        self.assertIn("studio/web.py",plan["records"])
        self.assertNotIn(".env",plan["records"])
        self.assertNotIn("untracked.py",plan["records"])
        self.assertNotIn("requirements.txt",plan["records"])
        self.verification.check_project_plan(self.root,plan)
        (self.root/"studio"/"web.py").write_bytes(b"changed=1\n")
        with self.assertRaisesRegex(ValueError,"input changed"):
            self.verification.check_project_plan(self.root,plan)

    def test_approval_names_dependencies_before_install_and_denial_stops(self):
        def pilot(root,names,task,**kwargs):
            before={n:(root/n).read_bytes() for n in [*names,*kwargs["reference_names"]]}
            after={self.target:before[self.target].replace(b"answer = 1",b"answer = LIMIT")}
            kwargs["candidate_sink"](before,after)
            return {"status":"proposal","changed_files":[self.target],"syntax_checked":True,
                    "models":["fixture/editor"],"semantic_review":{"status":"not_requested"},
                    "patch_replay":{"status":"passed"},"ruff":{"status":"no_new_critical_diagnostics"}},aider_pilot.patch_bytes({self.target:before[self.target]},after)
        def deny(details):
            self.assertIn("flask==3.1.3",details["test_note"])
            self.assertIn("jsonschema==4.26.0",details["test_note"])
            self.assertIn("no test code runs directly on the host",details["test_note"])
            return False
        chat={"id":"project-environment-fixture"}
        with patch.object(self.verification,"dependency_image",side_effect=AssertionError("No install before approval")):
            result=chat_editor.run(chat,self.task,self.scope,self.target,deny,pilot=pilot)
        self.assertEqual(result["status"],"blocked",result)
        self.assertIn("answer = 1",(self.root/self.target).read_text())

    @unittest.skipUnless(os.environ.get("ECONOMY_AIDER_DOCKER_TEST")=="1","optional real Docker dependency image")
    def test_real_project_dependencies_baseline_candidate_cache_and_final_write(self):
        test=chat_editor.test_for(self.root,self.target,self.task,self.scope)
        test["project_plan"]=self.verification.project_test_plan(self.root,self.target,self.test_path)
        before={n:(self.root/n).read_bytes() for n in (self.target,"studio/rubric.py")}
        after={self.target:before[self.target].replace(b"answer = 1",b"answer = LIMIT")}
        first=chat_editor.preapply_test(self.root,before,after,test)
        self.assertEqual(first["status"],"passed",first)
        self.assertEqual(first["baseline"],"failed_or_incomplete",first)
        self.assertEqual(first["candidate_evidence"]["ran"],1)
        self.assertEqual((self.root/self.target).read_bytes(),before[self.target])
        def pilot(root,names,task,**kwargs):
            kwargs["candidate_sink"](before,after)
            return {"status":"proposal","changed_files":[self.target],"syntax_checked":True,
                    "models":["fixture/editor"],"semantic_review":{"status":"not_requested"},
                    "patch_replay":{"status":"passed"},"ruff":{"status":"no_new_critical_diagnostics"}},aider_pilot.patch_bytes({self.target:before[self.target]},after)
        original_execute=chat_editor.agent_runtime.transport
        def execute(scope,action):
            if action["op"]=="command":self.fail("Project-environment tests must not run on the host.")
            return original_execute(scope,action)
        result=chat_editor.run({"id":"project-env-real"},self.task,self.scope,self.target,
                                lambda details:True,pilot=pilot,execute=execute)
        self.assertEqual(result["status"],"done",result)
        self.assertIn("Behavioral test: passed_isolated",result["answer"])
        self.assertIn("cached dependencies: True",result["answer"])
        self.assertEqual((self.root/self.target).read_bytes(),after[self.target])
