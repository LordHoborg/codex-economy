import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

import aider_pilot as pilot

def send(url,key,body):
    request=urllib.request.Request(url+"/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
    with urllib.request.urlopen(request,timeout=10) as response:
        return json.load(response)

def body(content="Change answer to 2"):
    return {"model":pilot.MODEL,"messages":[{"role":"user","content":content}],
            "max_tokens":900,"stream":False}

class FakeRouter:
    mode="free";premium_left=0;public=False;last_model="fixture/local"
    def __init__(self):self.calls=[]
    def run(self,prompt,**kwargs):
        self.calls.append((prompt,kwargs))
        return "main.py\n"+chr(96)*3+"python\n<<<<<<< SEARCH\nanswer = 1\n=======\nanswer = 2\n>>>>>>> REPLACE\n"+chr(96)*3+"\n"

class PilotTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()/"project";self.root.mkdir()
        (self.root/"main.py").write_bytes(b"answer = 1\n")
        (self.root/".env").write_bytes(b"not for editor")
        (self.root/"other.py").write_bytes(b"unselected = True\n")

    def test_selected_snapshot_does_not_read_hidden_unselected_or_linked_files(self):
        root,files=pilot.source_snapshot(self.root,["main.py"])
        self.assertEqual(root,self.root)
        self.assertEqual(files,{"main.py":b"answer = 1\n"})
        for name in (".env","../outside.py","credentials.py","main.py/../other.py"):
            with self.assertRaises((ValueError,OSError)):pilot.source_snapshot(root,[name])
        try:os.link(root/"main.py",root/"link.py")
        except OSError:return
        with self.assertRaises(ValueError):pilot.source_snapshot(root,["link.py"])

    def test_gateway_authentication_request_budget_and_model_allowlist(self):
        calls=[]
        with pilot.Gateway(lambda prompt,limit:calls.append((prompt,limit)) or "ok") as gateway:
            for key,req,status in (("bad",body(),401),(gateway.key,{**body(),"model":"gpt-4o"},400),
                                   (gateway.key,{**body(),"stream":True},400)):
                with self.assertRaises(urllib.error.HTTPError) as err:send(gateway.url,key,req)
                self.assertEqual(err.exception.code,status)
            for _ in range(pilot.MAX_GATEWAY_CALLS):
                data=send(gateway.url,gateway.key,body())
                self.assertEqual(data["choices"][0]["message"]["content"],"ok")
            with self.assertRaises(urllib.error.HTTPError) as err:send(gateway.url,gateway.key,body())
            self.assertEqual(err.exception.code,400)
        self.assertEqual(len(calls),pilot.MAX_GATEWAY_CALLS)

    def test_gateway_stops_after_provider_failure_instead_of_amplifying_retries(self):
        calls=[]
        def unavailable(*args):
            calls.append(args);raise ValueError("provider unavailable")
        with pilot.Gateway(unavailable) as gateway:
            for status in (400,400,400):
                with self.assertRaises(urllib.error.HTTPError) as err:send(gateway.url,gateway.key,body())
                self.assertEqual(err.exception.code,status)
            self.assertTrue(gateway.failed)
        self.assertEqual(len(calls),1)

    def test_route_failures_preserved_in_shareable_report(self):
        class FailedRouter(FakeRouter):
            def run(self,prompt,**kwargs):
                cb=kwargs["on_event"]
                cb("route","fixture/local")
                cb("editor_failure",{"model":"fixture/local","category":"http_429","provider_wide":True})
                cb("editor_route_exhausted",{"estimated_input_tokens":100,"discovered_providers":["fixture"],"eligible_providers":["fixture"],"request_size_limited_providers":[],"untried_providers":[]})
                raise ValueError("private diagnostic detail")
        def fixture(args,cwd,env,**kwargs):
            with self.assertRaises(urllib.error.HTTPError):
                send(env["OPENAI_API_BASE"],env["OPENAI_API_KEY"],body())
            return subprocess.CompletedProcess(args,0)
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer",
                                    executable=sys.executable,router=FailedRouter(),run_editor=fixture)
        self.assertEqual(result["status"],"blocked",result)
        self.assertEqual(result["rounds"][0]["outcome"],"routing_failed")
        self.assertEqual(result["routing_failures"],[{"stage":"edit","model":"fixture/local","category":"http_429","provider_wide":True}])
        self.assertEqual(result["routing_exhausted"][0]["eligible_providers"],["fixture"])
        diagnostics=result.pop("editor_diagnostics")
        self.assertNotIn("private diagnostic detail",str(result))
        self.assertIn("private diagnostic detail",str(diagnostics))
        self.assertEqual(diff,b"")

    def test_proposal_and_original_source_guard(self):
        router=FakeRouter()
        def fixture(args,cwd,env,**kwargs):
            self.assertFalse((cwd/".env").exists())
            self.assertFalse((cwd/"other.py").exists())
            self.assertNotIn("NVIDIA_API_KEY",env)
            self.assertNotIn("OPENROUTER_API_KEY",env)
            self.assertIn("--no-auto-test",args)
            self.assertIn("--no-suggest-shell-commands",args)
            send(env["OPENAI_API_BASE"],env["OPENAI_API_KEY"],body())
            (cwd/"main.py").write_bytes(b"answer = 2\n")
            return subprocess.CompletedProcess(args,0)
        with patch.dict(os.environ,{"NVIDIA_API_KEY":"fixture-key","OPENROUTER_API_KEY":"fixture-key"}):
            result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer to 2",
                                       executable=sys.executable,router=router,run_editor=fixture)
        self.assertEqual(result["status"],"proposal",result)
        self.assertEqual(result["changed_files"],["main.py"])
        self.assertEqual(result["editor_requests"],1)
        self.assertTrue(result["syntax_checked"])
        self.assertFalse(result["tests_executed"])
        self.assertEqual((self.root/"main.py").read_bytes(),b"answer = 1\n")
        self.assertEqual(diff,b"--- a/main.py\n+++ b/main.py\n@@ -1 +1 @@\n-answer = 1\n+answer = 2\n")
        def concurrent(args,cwd,env,**kwargs):
            proc=fixture(args,cwd,env,**kwargs)
            (self.root/"main.py").write_bytes(b"answer = 3\n")
            return proc
        with self.assertRaisesRegex(ValueError,"Original source changed"):
            pilot.run_pilot(self.root,["main.py"],"Change answer to 2",
                            executable=sys.executable,router=router,run_editor=concurrent)

    def test_no_model_response_is_not_a_successful_edit(self):
        def fixture(args,cwd,env,**kwargs):
            (cwd/"main.py").write_bytes(b"answer = 2\n")
            return subprocess.CompletedProcess(args,0)
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer to 2",
                                  executable=sys.executable,router=FakeRouter(),run_editor=fixture)
        self.assertEqual(result["status"],"blocked")
        self.assertEqual(diff,b"")
        self.assertEqual((self.root/"main.py").read_bytes(),b"answer = 1\n")

    def test_direct_local_dependency_discovery_returns_only_paths(self):
        package=self.root/"studio";package.mkdir()
        (package/"ai.py").write_text("from .rubric import SCHEMA\nfrom . import store\nimport json\nfrom .credentials import KEY\n",encoding="utf-8")
        (package/"rubric.py").write_text("SCHEMA = {}\n",encoding="utf-8")
        (package/"store.py").write_text("def save(): pass\n",encoding="utf-8")
        (package/"credentials.py").write_text("KEY = 'fixture'\n",encoding="utf-8")
        rows=pilot.dependency_candidates(self.root,["studio/ai.py"])
        self.assertEqual([x["path"] for x in rows],["studio/rubric.py","studio/store.py"])
        self.assertTrue(all(set(x)=={"path","imported_by","bytes","eligible_size"} for x in rows))

    def test_reference_is_not_editable_and_source_is_preserved(self):
        (self.root/"contract.py").write_bytes(b"ANSWER = 2\n")
        class ReferenceRouter(FakeRouter):
            def run(self,prompt,**kwargs):
                self.calls.append((prompt,kwargs))
                self.last_model="fixture/"+str(len(self.calls))
                kwargs["on_event"]("route",self.last_model)
                return "edit block"
        router=ReferenceRouter()
        def fixture(args,cwd,env,**kwargs):
            self.assertIn("--read",args)
            self.assertEqual(args[args.index("--read")+1],"contract.py")
            self.assertEqual((cwd/"contract.py").read_bytes(),b"ANSWER = 2\n")
            send(env["OPENAI_API_BASE"],env["OPENAI_API_KEY"],body())
            (cwd/"main.py").write_bytes(b"answer = 2\n")
            (cwd/"contract.py").write_bytes(b"ANSWER = 3\n")
            return subprocess.CompletedProcess(args,0)
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer",
                                    executable=sys.executable,router=router,run_editor=fixture,
                                    reference_names=["contract.py"])
        self.assertEqual(result["status"],"blocked",result)
        self.assertTrue(all(x["outcome"]=="invalid_edit" for x in result["rounds"]))
        self.assertEqual(result["reference_files"],["contract.py"])
        self.assertEqual(diff,b"")
        self.assertEqual((self.root/"contract.py").read_bytes(),b"ANSWER = 2\n")
        self.assertEqual((self.root/"main.py").read_bytes(),b"answer = 1\n")

    def test_reference_cannot_overlap_editable_or_acceptance_file(self):
        with self.assertRaises(ValueError):
            pilot.run_pilot(self.root,["main.py"],"Change answer",executable=sys.executable,
                            router=FakeRouter(),reference_names=["main.py"])

    def test_newline_conversion_alone_is_not_an_edit(self):
        self.assertEqual(pilot.preserve_line_endings(b"one\ntwo\n",b"one\r\ntwo\r\n"),b"one\ntwo\n")
        self.assertEqual(pilot.preserve_line_endings(b"one\r\ntwo\r\n",b"one\nthree\n"),b"one\r\nthree\r\n")
        self.assertEqual(pilot.preserve_line_endings(b"one\ntwo\n",b"one\r\nthree\r\n"),b"one\nthree\n")
        before={"main.py":b"answer = 1\n"}
        after={"main.py":pilot.preserve_line_endings(before["main.py"],b"answer = 2\r\n")}
        self.assertEqual(pilot.patch_bytes(before,after),b"--- a/main.py\n+++ b/main.py\n@@ -1 +1 @@\n-answer = 1\n+answer = 2\n")

    def test_independent_reviewer_flags_logical_regression_without_claiming_tests(self):
        (self.root/"contract.py").write_bytes(b"ANSWER = 1\n")
        class ReviewingRouter(FakeRouter):
            def run(self,prompt,**kwargs):
                self.calls.append((prompt,kwargs))
                if self.editor_excluded_models:
                    self.last_model="fixture/reviewer"
                    self.assert_excluded=set(self.editor_excluded_models)
                    self.review_prompt=prompt
                    kwargs["on_event"]("route",self.last_model)
                    return kwargs["validate"]('{"verdict":"concerns","findings":["The value contradicts the supplied contract."]}')
                self.last_model="fixture/editor"
                kwargs["on_event"]("route",self.last_model)
                return "edit block"
        router=ReviewingRouter()
        def fixture(args,cwd,env,**kwargs):
            send(env["OPENAI_API_BASE"],env["OPENAI_API_KEY"],body())
            (cwd/"main.py").write_bytes(b"answer = 2\n")
            return subprocess.CompletedProcess(args,0)
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer",
                                    executable=sys.executable,router=router,run_editor=fixture,
                                    reference_names=["contract.py"],independent_review=True)
        self.assertEqual(result["status"],"review_required",result)
        self.assertEqual(result["semantic_review"]["status"],"concerns")
        self.assertEqual(result["semantic_review"]["model"],"fixture/reviewer")
        self.assertEqual(result["models"],["fixture/editor"])
        self.assertEqual(result["route_attempts"],2)
        self.assertEqual(router.assert_excluded,{"fixture/editor"})
        self.assertIn("contract.py",router.review_prompt)
        self.assertIn("+answer = 2",router.review_prompt)
        self.assertFalse(result["tests_executed"])
        self.assertTrue(diff)

    def test_review_cannot_accept_editing_model_as_independent(self):
        class SameModelRouter(FakeRouter):
            def run(self,prompt,**kwargs):
                self.calls.append((prompt,kwargs))
                self.last_model="fixture/same"
                kwargs["on_event"]("route",self.last_model)
                if self.editor_excluded_models:
                    return kwargs["validate"]('{"verdict":"no_concerns","findings":[]}')
                return "edit block"
        def fixture(args,cwd,env,**kwargs):
            send(env["OPENAI_API_BASE"],env["OPENAI_API_KEY"],body())
            (cwd/"main.py").write_bytes(b"answer = 2\n")
            return subprocess.CompletedProcess(args,0)
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer",
                                    executable=sys.executable,router=SameModelRouter(),
                                    run_editor=fixture,independent_review=True)
        self.assertEqual(result["status"],"review_required",result)
        self.assertEqual(result["semantic_review"]["status"],"unavailable")
        self.assertTrue(diff)

    def test_independent_review_uses_full_output_and_remaining_route_budget(self):
        class ReviewRouter(FakeRouter):
            def run(self,prompt,**kwargs):
                self.calls.append(kwargs)
                self.last_model="fixture/reviewer"
                kwargs["on_event"]("route",self.last_model)
                return kwargs["validate"]('{"verdict":"no_concerns","findings":[]}')
        router=ReviewRouter()
        routes=["fixture/editor"]
        report=pilot.review_candidate("Change answer",{"main.py":b"answer = 1\n"},
                    b"example patch",router,{"fixture/editor"},routes,[],[],[])
        self.assertEqual(report["status"],"no_concerns_reported")
        self.assertEqual(router.attempts,pilot.MAX_REVIEW_ATTEMPTS)
        self.assertEqual(router.calls[0]["output_tokens"],pilot.smart.EDITOR_MAX_OUTPUT)
        self.assertEqual(routes,["fixture/editor","fixture/reviewer"])
        routes=["fixture/editor"]*5
        pilot.review_candidate("Change answer",{"main.py":b"answer = 1\n"},
                    b"example patch",router,{"fixture/editor"},routes,[],[],[])
        self.assertEqual(router.attempts,1)
        self.assertEqual(len(routes),pilot.MAX_ROUTE_ATTEMPTS)

    def test_review_parser_refuses_invalid_or_inconsistent_verdicts(self):
        self.assertEqual(pilot.parse_semantic_review('{"verdict":"no_concerns","findings":[]}')["verdict"],"no_concerns")
        for value in ('looks good','{"verdict":"no_concerns","findings":["bad"]}',
                      '{"verdict":"concerns","findings":[]}'):
            with self.assertRaises(ValueError):pilot.parse_semantic_review(value)

    def test_no_change_switches_model_on_fresh_snapshot(self):
        class AlternatingRouter(FakeRouter):
            def run(self,prompt,**kwargs):
                self.calls.append((prompt,kwargs))
                self.last_model="fixture/second" if self.editor_excluded_models else "fixture/first"
                kwargs["on_event"]("route",self.last_model)
                if self.last_model=="fixture/first":return "I can suggest an edit, but no patch."
                self.assert_excluded=set(self.editor_excluded_models)
                return "main.py\n<<<<<<< SEARCH\nanswer = 1\n=======\nanswer = 2\n>>>>>>> REPLACE\n"
        router=AlternatingRouter()
        seen=[]
        def fixture(args,cwd,env,**kwargs):
            self.assertEqual((cwd/"main.py").read_bytes(),b"answer = 1\n")
            seen.append(cwd)
            response=send(env["OPENAI_API_BASE"],env["OPENAI_API_KEY"],body())
            if "<<<<<<< SEARCH" in response["choices"][0]["message"]["content"]:
                (cwd/"main.py").write_bytes(b"answer = 2\n")
            kwargs["stdout"].write(b"Local diagnostic "+env["OPENAI_API_KEY"].encode()+b"\n")
            return subprocess.CompletedProcess(args,0)
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer to 2",
                                    executable=sys.executable,router=router,run_editor=fixture)
        self.assertEqual(result["status"],"proposal",result)
        self.assertEqual(result["models"],["fixture/first","fixture/second"])
        self.assertEqual(result["route_attempts"],2)
        self.assertEqual(result["editor_requests"],2)
        self.assertEqual(router.assert_excluded,{"fixture/first"})
        self.assertEqual([x["outcome"] for x in result["rounds"]],["no_change","proposal"])
        self.assertEqual(result["rounds"][0]["reason"],"no_edit_blocks")
        self.assertIn("no patch",result["editor_diagnostics"][0]["responses"][0]["excerpt"])
        self.assertIn("[temporary credential withheld]",result["editor_diagnostics"][0]["editor_output"])
        self.assertNotEqual(seen[0],seen[1])
        self.assertTrue(diff)
        self.assertEqual((self.root/"main.py").read_bytes(),b"answer = 1\n")

    def test_no_change_stops_after_three_rounds_even_if_all_models_respond(self):
        class NoEditRouter(FakeRouter):
            def run(self,prompt,**kwargs):
                self.calls.append((prompt,kwargs))
                self.last_model="fixture/"+str(len(self.calls))
                kwargs["on_event"]("route",self.last_model)
                return "No edits."
        router=NoEditRouter()
        def fixture(args,cwd,env,**kwargs):
            send(env["OPENAI_API_BASE"],env["OPENAI_API_KEY"],body())
            return subprocess.CompletedProcess(args,0)
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer",
                                    executable=sys.executable,router=router,run_editor=fixture)
        self.assertEqual(result["status"],"no_change",result)
        self.assertEqual(result["editor_requests"],pilot.MAX_EDITOR_ROUNDS)
        self.assertEqual(result["route_attempts"],pilot.MAX_EDITOR_ROUNDS)
        self.assertFalse(result["syntax_checked"])
        self.assertEqual(result["changed_files"],[])
        self.assertEqual(diff,b"")

    def test_global_route_budget_across_rounds(self):
        class ExpensiveRouter(FakeRouter):
            def run(self,prompt,**kwargs):
                self.calls.append((prompt,kwargs))
                for i in range(self.attempts):
                    self.last_model="fixture/"+str(len(self.calls))+"-"+str(i)
                    kwargs["on_event"]("route",self.last_model)
                return "No patch."
        router=ExpensiveRouter()
        def fixture(args,cwd,env,**kwargs):
            send(env["OPENAI_API_BASE"],env["OPENAI_API_KEY"],body())
            return subprocess.CompletedProcess(args,0)
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer",
                                    executable=sys.executable,router=router,run_editor=fixture)
        self.assertEqual(result["route_attempts"],pilot.MAX_ROUTE_ATTEMPTS)
        self.assertEqual(result["editor_requests"],2)
        self.assertEqual(result["status"],"no_change")
        self.assertEqual(diff,b"")

    def test_invalid_python_edit_retried_without_mutating_original(self):
        class InvalidThenValidRouter(FakeRouter):
            def run(self,prompt,**kwargs):
                self.calls.append((prompt,kwargs))
                self.last_model="fixture/"+str(len(self.calls))
                kwargs["on_event"]("route",self.last_model)
                return "edit block"
        router=InvalidThenValidRouter()
        def fixture(args,cwd,env,**kwargs):
            send(env["OPENAI_API_BASE"],env["OPENAI_API_KEY"],body())
            (cwd/"main.py").write_bytes(b"answer = \n" if len(router.calls)==1 else b"answer = 2\n")
            return subprocess.CompletedProcess(args,0)
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer",
                                    executable=sys.executable,router=router,run_editor=fixture)
        self.assertEqual([x["outcome"] for x in result["rounds"]],["invalid_edit","proposal"])
        self.assertEqual(result["status"],"proposal")
        self.assertEqual((self.root/"main.py").read_bytes(),b"answer = 1\n")
        self.assertTrue(diff)

    def test_acceptance_files_cannot_be_edited_and_results_are_independent(self):
        (self.root/"test_answer.py").write_bytes(b"import unittest\n")
        router=FakeRouter()
        with self.assertRaisesRegex(ValueError,"must not be editable"):
            pilot.run_pilot(self.root,["main.py","test_answer.py"],"Change answer",
                            executable=sys.executable,router=router,acceptance_names=["test_answer.py"])
        class Gate:
            tests={"test_answer.py":{"content":"import unittest\n"}}
            def check(self,edits,originals):
                self.seen=edits
                self.assert_originals=originals
                raise pilot.verification.AcceptanceFailure("Fixture rejection")
        gate=Gate()
        def fixture(args,cwd,env,**kwargs):
            self.assertFalse((cwd/"test_answer.py").exists())
            send(env["OPENAI_API_BASE"],env["OPENAI_API_KEY"],body())
            (cwd/"main.py").write_bytes(b"answer = 2\n")
            return subprocess.CompletedProcess(args,0)
        with patch.object(pilot.verification,"PythonGate",return_value=gate):
            result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer",
                         executable=sys.executable,router=router,run_editor=fixture,acceptance_names=["test_answer.py"])
        self.assertEqual(result["status"],"review_required",result)
        self.assertTrue(result["tests_executed"])
        self.assertEqual(result["acceptance"]["status"],"failed")
        self.assertEqual(gate.seen,{"main.py":"answer = 2\n"})
        self.assertTrue(diff)
        self.assertEqual((self.root/"main.py").read_bytes(),b"answer = 1\n")

    @unittest.skipUnless(os.environ.get("ECONOMY_AIDER_DOCKER_TEST")=="1","optional real editor plus Docker")
    def test_real_editor_and_docker_benchmark(self):
        class BenchmarkRouter(FakeRouter):
            def run(self,prompt,**kwargs):
                self.calls.append((prompt,kwargs))
                return ("tags.py\n"+chr(96)*3+"python\n<<<<<<< SEARCH\n"
                        "    return [tag.strip().lower() for tag in tags]\n"
                        "=======\n"
                        "    return list(dict.fromkeys(tag.strip().lower() for tag in tags if tag.strip()))\n"
                        ">>>>>>> REPLACE\n"+chr(96)*3+"\n")
        result=pilot.run_benchmark(router=BenchmarkRouter(),executable=shutil.which("aider"))
        self.assertTrue(result["benchmark_passed"],result)
        self.assertEqual(result["acceptance"]["status"],"passed")
        self.assertEqual(result["data_scope"],"synthetic")

    @unittest.skipUnless(os.environ.get("ECONOMY_AIDER_REAL_TEST")=="1","optional real Aider integration")
    def test_real_aider_no_change_then_distinct_model_edits(self):
        class SecondModelRouter(FakeRouter):
            def run(self,prompt,**kwargs):
                self.last_model="fixture/second" if self.editor_excluded_models else "fixture/first"
                kwargs["on_event"]("route",self.last_model)
                if self.last_model=="fixture/first":
                    self.calls.append((prompt,kwargs))
                    return "No changes made."
                return super().run(prompt,**kwargs)
        router=SecondModelRouter()
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer to 2",
                                    executable=shutil.which("aider"),router=router)
        self.assertEqual(result["status"],"proposal",result)
        self.assertEqual([x["outcome"] for x in result["rounds"]],["no_change","proposal"])
        self.assertEqual(result["models"],["fixture/first","fixture/second"])
        self.assertTrue(diff)

    @unittest.skipUnless(os.environ.get("ECONOMY_AIDER_REAL_TEST")=="1","optional real Aider integration")
    def test_real_aider_keeps_nested_paths_at_snapshot_root_and_denies_new_files(self):
        source = self.root / "studio" / "main.py"
        source.parent.mkdir()
        source.write_bytes(b"answer = 1\n")

        class ExtraFileRouter(FakeRouter):
            def run(self, prompt, **kwargs):
                return "studio/" + super().run(prompt, **kwargs) + (
                    "draft.py\n```python\n<<<<<<< SEARCH\n=======\ndraft = True\n>>>>>>> REPLACE\n```\n")

        def editor(args, **kwargs):
            result = subprocess.run(args, **kwargs)
            self.assertFalse((kwargs["cwd"] / "draft.py").exists())
            return result

        result, diff = pilot.run_pilot(self.root, ["studio/main.py"], "Change answer to 2",
                                       executable=shutil.which("aider"), router=ExtraFileRouter(), run_editor=editor)
        self.assertEqual(result["status"], "proposal", result)
        self.assertEqual(result["changed_files"], ["studio/main.py"])
        self.assertIn(b"+answer = 2", diff)

    @unittest.skipUnless(os.environ.get("ECONOMY_AIDER_REAL_TEST")=="1","optional real Aider integration")
    def test_real_aider_reads_reference_and_preserves_line_endings(self):
        (self.root/"contract.py").write_bytes(b"ANSWER = 2\n")
        router=FakeRouter()
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer using contract.py",
                                  executable=shutil.which("aider"),router=router,reference_names=["contract.py"])
        self.assertEqual(result["status"],"proposal",result)
        self.assertEqual(result["reference_files"],["contract.py"])
        self.assertIn("ANSWER = 2",router.calls[0][0])
        self.assertIn("contract.py",router.calls[0][0])
        self.assertEqual(diff,b"--- a/main.py\n+++ b/main.py\n@@ -1 +1 @@\n-answer = 1\n+answer = 2\n")
        self.assertEqual((self.root/"contract.py").read_bytes(),b"ANSWER = 2\n")

    @unittest.skipUnless(os.environ.get("ECONOMY_AIDER_REAL_TEST")=="1","optional real Aider integration")
    def test_real_aider_binary_applies_edit_to_snapshot_and_patch_is_applicable(self):
        exe=shutil.which("aider")
        self.assertIsNotNone(exe,"Install the pinned Aider dependency in the test environment")
        router=FakeRouter()
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer to 2",
                                  executable=exe,router=router)
        self.assertEqual(result["status"],"proposal",result)
        self.assertEqual(result["changed_files"],["main.py"])
        self.assertEqual((self.root/"main.py").read_bytes(),b"answer = 1\n")
        self.assertTrue(router.calls)
        self.assertIn("answer = 1",router.calls[0][0])
        subprocess.run(["git","apply","--check","-"],input=diff,cwd=self.root,check=True)
        subprocess.run(["git","apply","-"],input=diff,cwd=self.root,check=True)
        subprocess.run([sys.executable,"-c","import main; assert main.answer == 2"],
                       cwd=self.root,check=True)
