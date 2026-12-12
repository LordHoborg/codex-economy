import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import economy
import smart
import workspace
import studio
import verification

def candidate(name, billing="catalog", private=False):
    return smart.Candidate(smart.Provider(name, "https://example.test", "", billing, private=private), "test:free")

class SmartTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"CODEX_ECONOMY_HOME": self.temp.name})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(self.temp.cleanup)

    def test_editor_routing_excludes_previous_models_and_requires_complete_answer(self):
        r=smart.Router("free",0,False,attempts=2)
        first=candidate("first",private=True)
        second=candidate("second",private=True)
        r.editor_mode=True
        r.editor_excluded_models={first.id}
        events=[]
        with patch.object(r,"candidates",return_value=[first,second]),patch.object(smart,"complete",return_value="edit") as complete:
            self.assertEqual(r.run("Edit source",on_event=lambda k,v:events.append((k,v))),"edit")
            complete.assert_called_once()
            self.assertEqual(complete.call_args.args[0],second)
            self.assertFalse(complete.call_args.kwargs.get("allow_partial",False))
        self.assertEqual(r.last_model,second.id)
        self.assertEqual(events,[("route",second.id)])

    def test_editor_failure_prefers_other_approved_provider_including_fallback(self):
        from dataclasses import replace
        router=smart.Router("free",0,False,attempts=2)
        router.editor_mode=True
        first=candidate("first",private=True)
        other=smart.Candidate(first.provider,"other:free")
        alternative=candidate("alternate",private=True)
        alternative=smart.Candidate(replace(alternative.provider,access="fallback"),alternative.model)
        unapproved=candidate("unapproved",private=False)
        calls=[];events=[]
        def complete(c,*args):
            calls.append(c.provider.name)
            if c.provider.name=="first":raise smart.Unavailable("Timeout waiting for completion; request may have been counted")
            return "edit"
        with patch.object(router,"candidates",return_value=[first,other,alternative,unapproved]),patch.object(smart,"score",side_effect=lambda c,*_:10 if c.provider.name=="first" else 0),patch.object(smart,"complete",side_effect=complete):
            self.assertEqual(router.run("Edit source",on_event=lambda k,v:events.append((k,v))),"edit")
        self.assertEqual(calls,["first","alternate"])
        failures=[v for k,v in events if k=="editor_failure"]
        self.assertEqual(len(failures),1)
        self.assertEqual(failures[0]["category"],"timeout")

    def test_editor_exhaustion_reports_fixed_categories_without_raw_errors(self):
        router=smart.Router("free",0,False,attempts=2)
        router.editor_mode=True
        a=candidate("first",private=True)
        b=candidate("second",private=True)
        events=[]
        with patch.object(router,"candidates",return_value=[a,b]),patch.object(smart,"complete",side_effect=smart.Unavailable("HTTP 503: private upstream details")):
            with self.assertRaises(ValueError):
                router.run("Edit source",on_event=lambda k,v:events.append((k,v)))
        failures=[v for k,v in events if k=="editor_failure"]
        self.assertEqual([x["category"] for x in failures],["http_503","http_503"])
        exhausted=[v for k,v in events if k=="editor_route_exhausted"][0]
        self.assertEqual(exhausted["eligible_providers"],["first","second"])
        self.assertNotIn("private upstream details",str(failures))
        self.assertNotIn("private upstream details",str(exhausted))

    def test_documented_nvidia_editor_uses_one_strict_stream_with_larger_output(self):
        import streaming
        from dataclasses import replace
        p=smart.Provider("nvidia","https://example.test","",
                         "verified-free",private=True,verified_until=str(dt.date.today()))
        c=smart.Candidate(p,"poolside/laguna-xs-2.1",262144)
        router=smart.Router("free",0,False,attempts=1)
        router.editor_mode=True
        events=[]
        with patch.object(router,"candidates",return_value=[c]),patch.object(streaming,"stream_complete",return_value="complete edit") as stream,patch.object(smart,"complete") as plain:
            result=router.run("Edit source",output_tokens=8192,on_event=lambda k,v:events.append((k,v)))
        self.assertEqual(result,"complete edit")
        self.assertEqual(stream.call_args.args[2],8192)
        self.assertTrue(stream.call_args.kwargs["strict_editor"])
        self.assertEqual(events,[("route",c.id)])
        plain.assert_not_called()

    def test_other_editor_providers_keep_original_output_ceiling(self):
        c=candidate("other",private=True)
        router=smart.Router("free",0,False,attempts=1)
        router.editor_mode=True
        with patch.object(router,"candidates",return_value=[c]),patch.object(smart,"complete",return_value="edit") as plain:
            self.assertEqual(router.run("Edit source",output_tokens=8192),"edit")
        self.assertEqual(plain.call_args.args[2],smart.MAX_OUTPUT)
        router.editor_mode=False
        with self.assertRaises(ValueError):router.run("Edit source",output_tokens=8192)

    def test_cloudflare_gpt_oss_editor_uses_low_reasoning(self):
        provider = smart.Provider("cloudflare", "https://example.test", "", "verified-free",
                                  private=True, verified_until=str(dt.date.today()))
        model = smart.Candidate(provider, "@cf/openai/gpt-oss-20b")
        router = smart.Router("free", 0, False, attempts=1)
        router.editor_mode = True
        response = {"choices": [{"finish_reason": "stop", "message": {"content": "edit"}}]}
        with patch.object(router, "candidates", return_value=[model]), patch.object(smart, "transport", return_value=response) as send:
            self.assertEqual(router.run("Edit source", output_tokens=8192), "edit")
            body = send.call_args.args[2]
        self.assertEqual(body["reasoning_effort"], "low")
        self.assertEqual(body["max_tokens"], smart.MAX_OUTPUT)

    def test_editor_ranking_uses_patch_and_test_outcomes_separately_from_api_health(self):
        r=smart.Router("free",0,False,attempts=1)
        first=candidate("first",private=True)
        second=candidate("second",private=True)
        r.editor_mode=True
        smart.record_editor_outcome(r.health,[first.id],"no_change")
        smart.record_editor_outcome(r.health,[second.id],"proposal","passed")
        self.assertEqual(r.health[first.id]["editor_no_change"],1)
        self.assertEqual(r.health[second.id]["editor_test_ok"],1)
        self.assertNotIn("failure",r.health[first.id])
        smart.record_editor_outcome(r.health,[first.id,second.id],"proposal","passed")
        self.assertEqual(r.health[second.id]["editor_checked"],1)
        with patch.object(r,"candidates",return_value=[first,second]),patch.object(smart,"complete",return_value="edit") as complete:
            self.assertEqual(r.run("Edit source"),"edit")
            self.assertEqual(complete.call_args.args[0],second)

    def test_agent_native_tool_proposal_and_local_repair(self):
        import agent_runtime
        c=smart.Candidate(smart.Provider("cloudflare","https://example.test","","catalog",private=True),"@cf/zai-org/glm-4.7-flash")
        scope={"kind":"local","write":True,"commands":[]}
        router=smart.Router("free",0,False,attempts=3)
        router.agent_tools=agent_runtime.agent_tools(scope,{},0)
        def response(name,args):
            return {"choices":[{"finish_reason":"tool_calls","message":{"content":None,"tool_calls":[{"type":"function","function":{"name":name,"arguments":json.dumps(args)}}]}}]}
        events=[]
        with patch.object(router,"candidates",return_value=[c]),patch.object(smart,"transport",side_effect=[
            response("write",{"path":"main.py","expected":"missing","text":"x=2"}),
            response("read",{"path":"main.py"})]) as send:
            result=router.run("Change file",validate=lambda x:agent_runtime.parse_action(x,scope,{},{}),on_event=lambda k,v:events.append((k,v)))
            self.assertEqual(result,{"op":"read","path":"main.py"})
            self.assertEqual(send.call_count,2)
            self.assertIn("Read that exact file",send.call_args.args[2]["messages"][-1]["content"])
            self.assertIn("tools",send.call_args.args[2])
            self.assertNotIn("x=2",send.call_args.args[2]["messages"][-1]["content"])
            self.assertTrue(any(k=="validation" for k,v in events))
            self.assertEqual(router.premium_left,0)

    def test_agent_native_compatibility_and_no_permission_bypass(self):
        import agent_runtime
        c=smart.Candidate(smart.Provider("groq","https://example.test","","catalog",private=True),"openai/gpt-oss-120b")
        scope={"kind":"local","write":False,"commands":[]}
        def configured():
            router=smart.Router("free",0,False,attempts=3)
            router.agent_tools=agent_runtime.agent_tools(scope,{},0)
            return router
        validate=lambda x:agent_runtime.parse_action(x,scope,{}, {})
        router=configured()
        with patch.object(router,"candidates",return_value=[c]),patch.object(smart,"complete_agent",side_effect=smart.Unavailable("HTTP 400")),patch.object(smart,"complete",return_value='{"op":"list","path":"."}') as fallback:
            self.assertEqual(router.run("List files",validate=validate)["op"],"list")
            fallback.assert_called_once()
        router=configured()
        with patch.object(router,"candidates",return_value=[c]),patch.object(smart,"complete_agent",side_effect=smart.Unavailable("HTTP 403",3600,True)),patch.object(smart,"complete") as fallback:
            with self.assertRaisesRegex(ValueError,"403"):router.run("List files",validate=validate)
            fallback.assert_not_called()

    def test_cloudflare_invalid_native_response_switches_to_validated_json_mode(self):
        import agent_runtime
        candidate=smart.Candidate(smart.Provider("cloudflare","https://example.test","","catalog",private=True),
                                  "@cf/zai-org/glm-4.7-flash")
        scope={"kind":"local","write":False,"commands":[]}
        router=smart.Router("free",0,False,attempts=1)
        router.agent_tools=agent_runtime.agent_tools(scope,{},0)
        validate=lambda text:agent_runtime.parse_action(text,scope,{}, {})
        malformed={"choices":[{"message":{"content":"I will inspect the project first."}}]}
        fixed={"choices":[{"message":{"content":'{"op":"list","path":"."}'}}]}
        with patch.object(router,"candidates",return_value=[candidate]),patch.object(smart,"transport",side_effect=[malformed,fixed]) as send:
            self.assertEqual(router.run("List files",validate=validate),{"op":"list","path":"."})
        self.assertIn("tools",send.call_args_list[0].args[2])
        self.assertNotIn("tools",send.call_args.args[2])
        self.assertEqual(send.call_args.args[2]["response_format"],{"type":"json_object"})
        self.assertIn(candidate.id,router.native_agent_disabled)
        self.assertTrue(agent_runtime.task_requests_change("میتونی برای اکانت reviewer یه مثال ایجاد کنی؟"))

    def test_cloudflare_workflow_plan_requests_structured_json(self):
        candidate = smart.Candidate(smart.Provider("cloudflare", "https://example.test", "", "catalog", private=True),
                                    "@cf/zai-org/glm-4.7-flash")
        router = smart.Router("free", 0, False, attempts=1)
        plan = '{"steps":[{"task":"Update the answer","files":["main.py"]}]}'
        response = {"choices": [{"finish_reason": "stop", "message": {"content": plan}}]}
        with patch.object(router, "candidates", return_value=[candidate]), patch.object(smart, "transport", return_value=response) as send:
            self.assertEqual(router.run("Return a project plan", validate=json.loads), json.loads(plan))
        self.assertEqual(send.call_args.args[2]["response_format"], {"type": "json_object"})

    def test_workspace_agent_uses_local_json_after_cloud_quota_failure(self):
        import agent_runtime
        cloud = smart.Candidate(smart.Provider("cloudflare", "https://example.test", "", "catalog", quality=1, private=True),
                                "@cf/zai-org/glm-4.7-flash")
        local = smart.Candidate(smart.parse_provider("local", {"models":["qwen3:4b"]}), "qwen3:4b")
        scope = {"kind":"local", "write":False, "commands":[]}
        router = smart.Router("free", 0, False, attempts=2)
        router.agent_tools = agent_runtime.agent_tools(scope, {}, 0)
        response = {"choices":[{"finish_reason":"stop", "message":{"content":'{"op":"list","path":"."}'}}]}
        with patch.object(router, "candidates", return_value=[cloud, local]), \
             patch.object(smart, "transport", side_effect=[smart.Unavailable("HTTP 429", 60), response]) as send:
            result = router.run("List project files", validate=lambda text:agent_runtime.parse_action(text, scope, {}, {}))
        self.assertEqual(result, {"op":"list", "path":"."})
        self.assertEqual(router.last_model, local.id)
        self.assertEqual(router.premium_left, 0)
        response_format = send.call_args.args[2]["response_format"]
        self.assertEqual(response_format["type"], "json_schema")
        actions = response_format["json_schema"]["schema"]["oneOf"]
        self.assertEqual({action["properties"]["op"]["const"] for action in actions},
                         {"list", "inspect", "read", "read_range", "final"})

    def test_manual_local_reviewer_is_available_only_when_selected(self):
        provider = smart.parse_provider("local", {"url":"http://127.0.0.1:11435/v1",
                                                   "models":["qwen3.5:9B", "gemma-4:A4B"],
                                                   "manual_models":["gemma-4:A4B"]})
        candidates = [smart.Candidate(provider, model) for model in provider.models]
        router = smart.Router("free", 0, False)
        router.health = {}
        with patch.object(smart, "providers", return_value=[provider]), patch.object(router, "discover_one", return_value=candidates):
            self.assertEqual([c.model for c in router.candidates()], ["qwen3.5:9B"])
            router.select_local_model("gemma-4:A4B")
            self.assertEqual([c.model for c in router.candidates()], ["gemma-4:A4B"])
        with self.assertRaisesRegex(ValueError, "loopback"):
            smart.parse_provider("local", {"url":"http://example.test:11435/v1", "models":["qwen3.5:9B"]})

    def test_groq_json_action_mode_is_used_for_qwen_and_gpt_oss(self):
        for model in ("qwen/qwen3.8-27b","openai/gpt-oss-20b"):
            c=smart.Candidate(smart.Provider("groq","https://example.test","","verified-free",private=True),model)
            with patch.object(smart,"transport",return_value={"choices":[{"finish_reason":"stop","message":{"content":'{"op":"list","path":"."}'}}]}) as request:
                self.assertEqual(json.loads(smart.complete(c,"Return a JSON object.",128,action_json=True))["op"],"list")
                body=request.call_args.args[2]
                self.assertEqual(body["response_format"],{"type":"json_object"})
                self.assertEqual(body["reasoning_effort"],"none" if model.startswith("qwen/") else "low")

    def test_agent_tries_independent_provider_before_second_model(self):
        import agent_runtime
        groq=smart.Provider("groq","https://example.test","","verified-free",private=True,quality=1)
        nv=smart.Provider("nvidia","https://example.test","","verified-free",private=True,quality=0)
        from dataclasses import replace
        groq=replace(groq,verified_until=str(dt.date.today()))
        nv=replace(nv,verified_until=str(dt.date.today()))
        candidates=[smart.Candidate(groq,"openai/gpt-oss-20b"),smart.Candidate(groq,"openai/gpt-oss-120b"),
                    smart.Candidate(nv,"nvidia/nemotron-3.5-lightning-30b-a3b")]
        scope={"kind":"local","write":False,"commands":[]}
        router=smart.Router("free",0,False,attempts=2)
        router.agent_tools=agent_runtime.agent_tools(scope,{},0)
        calls=[]
        def proposal(c,*args):
            calls.append(c.provider.name)
            if c.provider.name=="groq":raise smart.Unavailable("HTTP 500")
            return '{"op":"list","path":"."}'
        with patch.object(router,"candidates",return_value=candidates),patch.object(smart,"complete_agent",side_effect=proposal):
            self.assertEqual(router.run("List files",validate=lambda x:agent_runtime.parse_action(x,scope,{},{}))["op"],"list")
        self.assertEqual(calls,["groq","nvidia"])

    def test_agent_groq_uses_compact_prompt_when_full_is_too_large(self):
        import agent_runtime
        c=smart.Candidate(smart.Provider("groq","https://example.test","","catalog",private=True),"openai/gpt-oss-20b")
        scope={"kind":"local","write":False,"commands":[]}
        router=smart.Router("free",0,False,attempts=1)
        router.agent_tools=agent_runtime.agent_tools(scope,{},0)
        with patch.object(router,"candidates",return_value=[c]),patch.object(smart,"complete_agent",return_value='{"op":"list","path":"."}') as send:
            result=router.run("Original objective\n"+"history "*3000,validate=lambda s:agent_runtime.parse_action(s,scope,{},{}),
                              fallback_prompt="Original objective\nCompact history.")
        self.assertEqual(result["op"],"list")
        self.assertIn("Original objective",send.call_args.args[1])
        self.assertIn("Compact history",send.call_args.args[1])
        self.assertNotIn("history "*100,send.call_args.args[1])
        self.assertEqual(router.premium_left,0)

    def test_agent_disconnect_recovers_once_with_complete_stream(self):
        import agent_runtime
        import streaming
        c=smart.Candidate(smart.Provider("cloudflare","https://example.test","","catalog",private=True),"@cf/zai-org/glm-4.7-flash")
        scope={"kind":"local","write":False,"commands":[]}
        router=smart.Router("free",0,False,attempts=1)
        router.agent_tools=agent_runtime.agent_tools(scope,{},0)
        events=[]
        err=smart.Unavailable("Connection closed before complete completion",30,False)
        with patch.object(router,"candidates",return_value=[c]),patch.object(smart,"complete_agent",side_effect=err),patch.object(streaming,"stream_complete",return_value='{"op":"list","path":"."}') as stream,patch.object(smart.time,"sleep"):
            result=router.run("Objective\n"+"history "*3000,validate=lambda x:agent_runtime.parse_action(x,scope,{},{}),
                              fallback_prompt="Objective\nCompact context.",on_event=lambda k,v:events.append((k,v)))
        self.assertEqual(result,{"op":"list","path":"."})
        stream.assert_called_once()
        self.assertTrue(stream.call_args.kwargs["strict_action"])
        self.assertIn("Compact context",stream.call_args.args[1])
        self.assertNotIn("history "*100,stream.call_args.args[1])
        self.assertEqual(router.premium_left,0)

    def test_agent_disconnect_recovery_never_bypasses_http_denial_or_repeats(self):
        import agent_runtime
        import streaming
        candidates=[smart.Candidate(smart.Provider("groq","https://example.test","","catalog",private=True),name)
                    for name in ("openai/gpt-oss-20b","openai/gpt-oss-120b")]
        scope={"kind":"local","write":False,"commands":[]}
        def configured():
            router=smart.Router("free",0,False,attempts=2)
            router.agent_tools=agent_runtime.agent_tools(scope,{},0)
            return router
        for error in (smart.Unavailable("HTTP 403",3600,True),smart.Unavailable("HTTP 429: rate or quota limit",60,True)):
            router=configured()
            with patch.object(router,"candidates",return_value=candidates),patch.object(smart,"complete_agent",side_effect=error),patch.object(streaming,"stream_complete") as stream:
                with self.assertRaises(ValueError):router.run("List files",validate=lambda x:agent_runtime.parse_action(x,scope,{},{}))
                stream.assert_not_called()
        router=configured()
        router.health={}
        err=smart.Unavailable("Connection closed before complete completion",30,False)
        with patch.object(router,"candidates",return_value=candidates),patch.object(smart,"complete_agent",side_effect=err) as call,patch.object(streaming,"stream_complete",side_effect=err) as stream,patch.object(smart.time,"sleep"):
            with self.assertRaisesRegex(ValueError,"Connection closed"):router.run("List files",validate=lambda x:agent_runtime.parse_action(x,scope,{},{}))
            stream.assert_called_once()
            self.assertEqual(call.call_count,2)

    def test_free_only_never_uses_premium(self):
        r = smart.Router("free", 0, True)
        with patch.object(r, "candidates", return_value=[candidate("paid", "paid")]), patch.object(smart, "complete") as call:
            with self.assertRaises(ValueError):
                r.run("Write a function.")
            call.assert_not_called()

    def test_multistep_project_stages_then_reviews_without_writing(self):
        root=Path(self.temp.name)
        (root/"a.py").write_text("a=1\n",encoding="utf-8")
        (root/"b.py").write_text("b=1\n",encoding="utf-8")
        class Model:
            last_model="fixture"
            def __init__(self,replies):
                self.replies=iter(replies)
                self.prompts=[]
            def run(self,prompt,validate,**kwargs):
                self.prompts.append(prompt)
                return validate(json.dumps(next(self.replies)))
        sup=Model([{"steps":[{"task":"change a","files":["a.py"]},{"task":"change b","files":["b.py"]}]},
                   {"approved":True,"reason":"Both changes are present."}])
        worker=Model([{"edits":[{"path":"a.py","content":"a=2\n"}]},
                      {"edits":[{"path":"b.py","content":"b=2\n"}]}])
        plan=workspace.prepare_multistep(root,"Change a and b",["a.py","b.py"],[],sup,worker)
        self.assertEqual(len(sup.prompts),2)
        self.assertEqual(len(worker.prompts),2)
        self.assertIn("a=2",worker.prompts[1])
        self.assertEqual(plan["edits"],{"a.py":"a=2\n","b.py":"b=2\n"})
        self.assertEqual((root/"a.py").read_text(),"a=1\n")
        self.assertEqual(len(plan["workflow"]["steps"]),2)
        workspace.apply_plan(plan,root)
        self.assertEqual((root/"b.py").read_text(),"b=2\n")

    def test_multistep_rejects_outside_scope_and_stops_before_model(self):
        root=Path(self.temp.name)
        (root/"a.py").write_text("a=1\n",encoding="utf-8")
        router=unittest.mock.Mock()
        with self.assertRaisesRegex(ValueError,"stopped"):
            workspace.prepare_multistep(root,"Change a",["a.py"],[],router,router,stopped=lambda:True)
        router.run.assert_not_called()
        router.run.side_effect=lambda prompt,validate,**kw:validate('{"steps":[{"task":"change","files":["other.py"]}]}')
        with self.assertRaisesRegex(ValueError,"scope"):
            workspace.prepare_multistep(root,"Change a",["a.py"],[],router,router)
        self.assertEqual((root/"a.py").read_text(),"a=1\n")

    def test_codex_bridge_uses_readonly_and_denies_approval(self):
        c=smart.Candidate(smart.Provider("codex","","","subscription"),"default")
        with patch("integrations.codex_executable",return_value="fixture-codex"),patch.object(economy,"quota_status",return_value={"allowed":True}),patch.object(smart.subprocess,"run") as run:
            run.return_value.returncode=0
            run.return_value.stdout="\n".join(map(json.dumps, [
                {"type":"item.completed","item":{"type":"agent_message","text":"fixture response"}},
                {"type":"turn.completed","usage":{"input_tokens":20,"output_tokens":8}},
            ]))
            reported={}
            self.assertEqual(smart.codex_complete(c,"Plan only",reported),"fixture response")
            self.assertEqual(reported,{"input_tokens":20,"output_tokens":8})
            args=run.call_args.args[0]
            self.assertEqual(args[args.index("--sandbox")+1],"read-only")
            self.assertEqual(args[args.index("--ask-for-approval")+1],"never")
            self.assertLess(args.index("--ask-for-approval"),args.index("exec"))
            self.assertIn("--json",args)
            self.assertIn('model_provider="openai"',args)
            run.return_value.returncode=1
            run.return_value.stdout='{"type":"error","message":"usage limit exceeded"}'
            run.return_value.stderr=""
            with self.assertRaisesRegex(smart.Unavailable,"Codex usage limit exhausted"):
                smart.codex_complete(c,"Plan only",{})
    def test_workflow_checkpoint_resume_and_repair(self):
        root=Path(self.temp.name)
        (root/"a.py").write_text("a=1\n",encoding="utf-8")
        state={}
        class Model:
            last_model="fixture"
            def __init__(self,replies):self.replies=iter(replies)
            def run(self,prompt,validate,**kw):
                value=next(self.replies)
                if isinstance(value,Exception):raise value
                return validate(json.dumps(value))
        plan={"steps":[{"task":"change a","files":["a.py"]}]}
        sup=Model([plan])
        worker=Model([ValueError("temporary quota failure")])
        with self.assertRaisesRegex(ValueError,"quota"):
            workspace.prepare_multistep(root,"Change a",["a.py"],[],sup,worker,checkpoint=state)
        self.assertEqual(len(state["steps"]),1)
        self.assertEqual(state["progress"],[])
        sup=Model([{"approved":False,"reason":"Need a=3"}])
        worker=Model([{"edits":[{"path":"a.py","content":"a=2\n"}]},plan,
                      {"replacements":[{"path":"a.py","before":"a=2","after":"a=3"}]},
                      {"approved":True,"reason":"Corrected"}])
        result=workspace.prepare_multistep(root,"Change a",["a.py"],[],sup,worker,checkpoint=state)
        self.assertEqual(result["edits"]["a.py"],"a=3\n")
        self.assertEqual(result["workflow"]["repair_round"],1)
        self.assertEqual((root/"a.py").read_text(),"a=1\n")
        (root/"a.py").write_text("a=99\n",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"changed since checkpoint"):
            workspace.prepare_multistep(root,"Change a",["a.py"],[],sup,worker,checkpoint=state)

    def test_workflow_uses_selected_model_only_for_combined_review(self):
        from types import SimpleNamespace
        root = Path(self.temp.name)
        (root / "a.py").write_text("a=1\n", encoding="utf-8")
        def response(value):
            return lambda *args, validate, **kwargs: validate(json.dumps(value))
        planner = SimpleNamespace(last_model="local/qwen", run=response({"steps":[{"task":"Update a", "files":["a.py"]}]}))
        worker = SimpleNamespace(last_model="local/qwen", run=response({"edits":[{"path":"a.py", "content":"a=2\n"}]}))
        reviewer = SimpleNamespace(last_model="local/gemma", run=response({"approved":True, "reason":"Correct"}))
        result = workspace.prepare_multistep(root, "Set a to two", ["a.py"], [], planner, worker, local_reviewer=reviewer)
        self.assertEqual(result["workflow"]["planner"], "local/qwen")
        self.assertEqual(result["workflow"]["steps"][0]["model"], "local/qwen")
        self.assertEqual(result["workflow"]["reviewer"], "local/gemma")

    def test_workflow_falls_back_after_a_live_codex_limit(self):
        from types import SimpleNamespace
        from unittest.mock import Mock

        root=Path(self.temp.name)
        (root/"a.py").write_text("a=1\n",encoding="utf-8")
        supervisor=SimpleNamespace(run=Mock(side_effect=ValueError("Codex usage limit exhausted")))
        answers=[{"steps":[{"task":"Update a","files":["a.py"]}]},
                 {"edits":[{"path":"a.py","content":"a=2\n"}]},
                 {"approved":True,"reason":"Correct"}]
        worker=SimpleNamespace(last_model="free/model",
                               run=lambda *a,validate,**k:validate(json.dumps(answers.pop(0))))
        state={"allow_free_fallback":True}
        plan=workspace.prepare_multistep(root,"Change a",["a.py"],[],supervisor,worker,checkpoint=state)
        supervisor.run.assert_called_once()
        self.assertEqual(plan["workflow"]["planner"],"free/model")
        self.assertEqual(plan["workflow"]["reviewer"],"free/model")
        self.assertIn("Codex quota exhausted",plan["workflow"]["routing_notice"])

    def test_workflow_repair_requires_one_exact_matching_block(self):
        records={"a.py":{"content":"ababa\n","exists":True}}
        response=json.dumps({"replacements":[{"path":"a.py","before":"aba","after":"replacement"}]})
        with self.assertRaisesRegex(ValueError,"exactly one block"):
            workspace.parse_edits(response,records,allow_replacements=True)

    def test_workflow_attempt_limit_preserves_staged_checkpoint(self):
        root = Path(self.temp.name)
        (root / "a.py").write_text("a=1\n", encoding="utf-8")
        route = smart.Router("free", 0, True, attempts=1)
        state = {}
        responses = [
            json.dumps({"steps":[{"task":"Update a","files":["a.py"]}]}),
            json.dumps({"edits":[{"path":"a.py","content":"a=2\n"}]}),
        ]
        with patch.object(route, "candidates", return_value=[candidate("fixture")]), \
             patch.object(smart, "complete", side_effect=responses) as complete, \
             patch.object(workspace, "MAX_WORKFLOW_REQUESTS", 2):
            with self.assertRaisesRegex(ValueError, "reached 2 model attempts"):
                workspace.prepare_multistep(root, "Change a", ["a.py"], [], route, route, checkpoint=state)
        self.assertEqual(complete.call_count, 2)
        self.assertEqual(state["model_requests"], 2)
        self.assertEqual(state["staged"], {"a.py":"a=2\n"})
        self.assertEqual(state["inflight"], "")
        self.assertEqual((root / "a.py").read_text(encoding="utf-8"), "a=1\n")

    def test_smart_ordinary_starts_free(self):
        r = smart.Router("smart", 1, True)
        with patch.object(r, "candidates", return_value=[candidate("paid", "paid"), candidate("free")]), patch.object(smart, "complete", return_value="ok") as call:
            self.assertEqual(r.run("Write a function."), "ok")
            self.assertFalse(call.call_args.args[0].premium)
            self.assertEqual(r.premium_left, 1)

    def test_escalation_is_bounded(self):
        r = smart.Router("smart", 1, True)
        with patch.object(r, "candidates", return_value=[candidate("a"), candidate("b"), candidate("c"), candidate("paid", "paid")]), patch.object(
            smart, "complete", side_effect=[smart.Unavailable("429"), "bad", "good"]
        ) as call:
            self.assertEqual(r.run("Fix function", validate=lambda s: s if s == "good" else (_ for _ in ()).throw(ValueError())), "good")
            self.assertTrue(call.call_args.args[0].premium)
            self.assertEqual(r.premium_left, 0)
            self.assertEqual(call.call_count, 3)

    def test_hard_task_tries_free_then_escalates(self):
        r = smart.Router("smart", 1, True)
        with patch.object(r, "candidates", return_value=[candidate("free"), candidate("paid", "paid")]), patch.object(
            smart, "complete", side_effect=[smart.Unavailable("failure"), "ok"]
        ) as call:
            self.assertEqual(r.run("Review architecture"), "ok")
            self.assertFalse(call.call_args_list[0].args[0].premium)
            self.assertTrue(call.call_args_list[1].args[0].premium)

    def test_anthropic_temporarily_inactive_without_deleting_settings(self):
        import connections
        raw={"anthropic":{"models":["test-claude"]}}
        economy.atomic_write(smart.config_path(),json.dumps(raw))
        self.assertNotIn("anthropic",{p.name for p in smart.providers()})
        self.assertNotIn("anthropic",{p["name"] for p in connections.directory()["providers"]})
        with self.assertRaisesRegex(ValueError,"temporarily unavailable"):
            smart.configure("anthropic",["test-claude"])
        self.assertEqual(json.loads(smart.config_path().read_text(encoding="utf-8")),raw)

    def test_anthropic_native_adapter(self):
        p = smart.parse_provider("anthropic", {"models": ["test-claude"]})
        c = smart.Candidate(p, "test-claude")
        with patch.object(smart, "transport", return_value={"content": [{"type": "text", "text": "ok"}]}) as request:
            self.assertEqual(smart.complete(c, "Task", 100), "ok")
            self.assertEqual(request.call_args.args[1], "/messages")
            self.assertEqual(request.call_args.args[2]["max_tokens"], 100)
            self.assertEqual(p.billing, "paid")

    def test_premium_failure_consumes_call_budget(self):
        r = smart.Router("quality", 1, True)
        with patch.object(r, "candidates", return_value=[candidate("a", "paid"), candidate("b", "paid")]), patch.object(
            smart, "complete", side_effect=smart.Unavailable("timeout")
        ) as call:
            with self.assertRaises(ValueError):
                r.run("Task")
            self.assertEqual(r.premium_left, 0)
            self.assertEqual(call.call_count, 1)

    def test_rate_limit_skips_entire_provider(self):
        r = smart.Router("free", 0, True)
        a = candidate("a")
        another = smart.Candidate(a.provider, "other")
        b = candidate("b")
        with patch.object(r, "candidates", return_value=[a, another, b]), patch.object(
            smart, "score", side_effect=lambda c, *_: 10 if c.provider.name == "a" else 0
        ), patch.object(smart, "complete", side_effect=[smart.Unavailable("429", 300, True), "ok"]) as call:
            self.assertEqual(r.run("Task"), "ok")
            self.assertEqual(call.call_args.args[0].provider.name, "b")
            self.assertGreater(r.health["provider:a"]["until"], 0)

    def test_private_defaults_to_local_or_explicit_trust(self):
        r = smart.Router("free", 0, False)
        with patch.object(r, "candidates", return_value=[candidate("cloud"), candidate("local", "local")]), patch.object(
            smart, "complete", return_value="ok"
        ) as call:
            self.assertEqual(r.run("Private task"), "ok")
            self.assertEqual(call.call_args.args[0].provider.name, "local")

    def test_secret_does_not_discover_or_send(self):
        r = smart.Router("free", 0, True)
        with patch.object(r, "candidates") as call:
            with self.assertRaises(ValueError):
                r.run("password=supersecret123")
            call.assert_not_called()

    def test_catalog_filters_prices_and_refreshes(self):
        p = candidate("openrouter").provider
        zero = {"prompt": "0", "completion": "0"}
        paid = {"prompt": "0.01", "completion": "0"}
        with patch.object(smart, "transport", side_effect=[
            {"data": [{"id": "a:free", "pricing": zero}, {"id": "b:free", "pricing": paid}]},
            {"data": [{"id": "c:free", "pricing": zero}]}
        ]):
            self.assertEqual([x.model for x in smart.discover(p)], ["a:free"])
            self.assertEqual([x.model for x in smart.discover(p)], ["c:free"])

    def test_direct_account_requires_current_attestation_and_allowlist(self):
        yesterday = str(dt.date.today() - dt.timedelta(days=1))
        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            p = smart.parse_provider("groq", {"models": ["test"], "verified_until": yesterday})
            self.assertFalse(p.enabled())
            p = smart.parse_provider("groq", {"models": ["test"], "verified_until": str(dt.date.today())})
            with patch.object(smart, "transport", return_value={"data": [{"id": "test"}, {"id": "unknown"}]}):
                self.assertEqual([c.model for c in smart.discover(p)], ["test"])
        with self.assertRaises(ValueError):
            smart.parse_provider("nvidia", {})

    def test_groq_account_level_discovery(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            p = smart.parse_provider("groq", {"auto_discover": True, "verified_until": str(dt.date.today())})
            with patch.object(smart, "transport", return_value={"data": [
                {"id": "coding-model", "active": True, "context_window": 32000},
                {"id": "whisper-audio", "active": True, "context_window": 32000},
                {"id": "missing-metadata"},
                {"id": "inactive", "active": False, "context_window": 32000}
            ]}):
                self.assertEqual([x.model for x in smart.discover(p)], ["coding-model"])
        p=smart.parse_provider("nvidia",{"auto_discover":True})
        self.assertFalse(p.enabled()) # no current free-only account attestation

    def test_nvidia_auto_matches_live_catalog_and_excludes_nonchat(self):
        with patch.dict(os.environ,{"NVIDIA_API_KEY":"fixture-key"}):
            p=smart.parse_provider("nvidia",{"auto_discover":True,"verified_until":str(dt.date.today())})
            known="nvidia/nemotron-3.5-lightning-30b-a3b"
            with patch.object(smart,"NV_FREE_CHECKED",dt.date.today()),patch.object(smart,"nvidia_public_evidence",side_effect=lambda m,h:(True,32000,True) if m=="vendor/new-chat" else None) as evidence,patch.object(smart,"transport",return_value={"data":[
                {"id":known},{"id":"vendor/new-chat"},{"id":"vendor/unknown"},{"id":"nvidia/nemotron-3.5-embed-1b"},
                {"id":"deepseek-ai/deepseek-v4.1-flash"},{"id":"nvidia/nemotron-3-ultra-550b-a55b","active":False},
                {"id":"nvidia/nemotron-3.5-bolt-e4b","free_endpoint":False}
            ]}) as request:
                candidates=smart.discover(p)
            self.assertEqual({c.model for c in candidates},{known,"vendor/new-chat"})
            self.assertTrue(all(not c.premium and smart.native_agent_supported(c) for c in candidates))
            self.assertEqual(request.call_args.args[1],"/models")
            self.assertEqual(evidence.call_count,2)

    def test_nvidia_public_page_requires_exact_free_hosted_chat_evidence(self):
        model="vendor/new-chat"
        page='<h3>Specifications</h3><div>Context Length</div><div>32K</div><div>Input Modalities</div><div>Text, Image</div><div>Output Modalities</div><div>Text</div><h3>Capabilities</h3><div>Function Calling</div><div>Supported</div><h3>Model Availability</h3><div>Free Endpoint</div><div>Available</div><pre>client=OpenAI(base_url="https://integrate.api.nvidia.com/v1"); client.chat.completions.create(model="vendor/new-chat")</pre>'
        self.assertEqual(smart.nvidia_page_evidence(page,model),(True,32768,True))
        self.assertEqual(smart.nvidia_page_evidence(page.replace("Free Endpoint</div><div>Available","Free Endpoint</div><div>Deprecated"),model),(False,0,False))
        self.assertIsNone(smart.nvidia_page_evidence(page,"vendor/different"))
        self.assertIsNone(smart.nvidia_page_evidence(page.replace("Output Modalities</div><div>Text","Output Modalities</div><div>Embedding"),model))
        self.assertIsNone(smart.nvidia_page_evidence("<script>"+page+"</script>",model))

    def test_probe_never_uses_premium(self):
        with patch.object(smart.Router, "candidates", return_value=[candidate("free"), candidate("paid", "paid")]), patch.object(
            smart, "complete", return_value='[2,14,[7,5,3],1,false]'
        ) as call:
            smart.probe_models(2)
            self.assertEqual(call.call_count, 1)
            self.assertFalse(call.call_args.args[0].premium)
            self.assertEqual(smart.load_health()["free/test:free"]["probe_pass"], 1)

    def test_custom_provider_is_always_paid(self):
        p = smart.parse_provider("custom", {"url": "https://example.test/v1", "key_env": "MY_KEY", "models": ["test"], "billing": "local"})
        self.assertEqual(p.billing, "paid")
        with self.assertRaises(ValueError):
            smart.parse_provider("custom", {"url": "http://example.test/v1", "key_env": "MY_KEY", "models": ["test"]})

    def test_codex_no_quota_no_discovery(self):
        p = smart.parse_provider("codex", {"models": ["default"]})
        with patch.object(smart.shutil, "which", return_value="codex"), patch.object(economy, "quota_status", return_value={"allowed": False}):
            self.assertEqual(smart.discover(p), [])

    def test_zero_price_request(self):
        with patch.object(smart, "transport", return_value={"choices": [{"message": {"content": "ok"}}]}) as request:
            self.assertEqual(smart.complete(candidate("free"), "Task", 100), "ok")
            body = request.call_args.args[2]
            self.assertEqual(body["provider"]["max_price"], {"prompt": 0, "completion": 0})
            self.assertNotIn("tools", body)

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.addCleanup(self.temp.cleanup)
        (self.root / "main.py").write_text("x = 1\n", encoding="utf-8")

    def test_path_traversal_and_secrets_blocked(self):
        for name in ("../other.py", ".env", "secret.json", "/tmp/file.py", "C:/file.py", ".git/config"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                workspace.safe_path(self.root, name)

    def test_symlink_blocked(self):
        try:
            (self.root / "link.py").symlink_to(self.root / "main.py")
        except OSError:
            self.skipTest("Symlink creation unavailable")
        with self.assertRaises(ValueError):
            workspace.snapshot(self.root, ["link.py"])

    def test_invalid_edits_blocked(self):
        records = workspace.snapshot(self.root, ["main.py"])
        for edits in ([{"path": "other.py", "content": "x=2"}],
                      [{"path": "main.py", "content": "x ="}],
                      [{"path": "main.py", "content": "x=2"}, {"path": "main.py", "content": "x=3"}]):
            with self.assertRaises(ValueError):
                workspace.parse_edits(json.dumps({"edits": edits}), records)

    def test_prepare_does_not_write_and_apply_checks_hash(self):
        records = workspace.snapshot(self.root, ["main.py"])
        plan = {"version": 1, "root": str(self.root), "files": records, "edits": {"main.py": "x = 2\n"}}
        self.assertIn("+x = 2", workspace.preview(plan))
        self.assertEqual((self.root / "main.py").read_text(), "x = 1\n")
        self.assertEqual(workspace.apply_plan(plan, self.root), ["main.py"])
        self.assertEqual((self.root / "main.py").read_text(), "x = 2\n")
        with self.assertRaises(ValueError):
            workspace.apply_plan(plan, self.root)

    def test_new_file_requires_explicit_selection(self):
        with self.assertRaises(ValueError):
            workspace.snapshot(self.root, ["new.py"])
        records = workspace.snapshot(self.root, ["new.py"], ["new.py"])
        plan = {"version": 1, "root": str(self.root), "files": records, "edits": {"new.py": "x = 2\n"}}
        self.assertEqual(workspace.apply_plan(plan, self.root), ["new.py"])
        self.assertTrue((self.root / "new.py").exists())

    def test_gate_failure_triggers_model_retry(self):
        r = smart.Router("smart", 1, True)
        class Gate:
            tests = {"test_main.py": {}}
            def check(self, edits, originals):
                if edits["main.py"] != "x = 3\n":
                    raise ValueError("tests failed")
                return edits
        bad = json.dumps({"edits": [{"path": "main.py", "content": "x = 2\n"}]})
        good = json.dumps({"edits": [{"path": "main.py", "content": "x = 3\n"}]})
        with patch.object(r, "candidates", return_value=[candidate("a"), candidate("b")]), patch.object(
            smart, "complete", side_effect=[bad, good]
        ), patch.object(smart, "save_health"):
            plan = workspace.prepare(self.root, "Change x", ["main.py"], [], r, Gate())
            self.assertEqual(plan["edits"]["main.py"], "x = 3\n")
            self.assertEqual((self.root / "main.py").read_text(), "x = 1\n")

    @unittest.skipUnless(os.environ.get("ECONOMY_DOCKER_TEST") == "1", "Optional Docker integration")
    def test_real_docker_gate(self):
        (self.root / "test_main.py").write_text("import unittest\nimport main\nclass Test(unittest.TestCase):\n    def test_x(self):\n        self.assertEqual(main.x, 3)\n", encoding="utf-8")
        records = workspace.snapshot(self.root, ["main.py"])
        gate = verification.PythonGate(self.root, ["test_main.py"])
        with self.assertRaises(ValueError):
            gate.check({"main.py": "x = 2\n"}, records)
        self.assertEqual(gate.check({"main.py": "x = 3\n"}, records), {"main.py": "x = 3\n"})

    def test_router_validates_before_accepting_plan(self):
        class FakeRouter:
            def run(self, prompt, validate, task_hint):
                return validate('{"edits":[{"path":"main.py","content":"x = 3\\n"}]}')
        plan = workspace.prepare(self.root, "Change x", ["main.py"], [], FakeRouter())
        self.assertEqual(plan["edits"]["main.py"], "x = 3\n")
        self.assertEqual((self.root / "main.py").read_text(), "x = 1\n")

if __name__ == "__main__":
    unittest.main()
