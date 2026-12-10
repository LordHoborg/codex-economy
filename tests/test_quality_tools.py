import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import aider_pilot
import quality_tools as tools
import desktop
import history

class QualityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base=Path(self.temp.name).resolve()
        env=patch.dict(os.environ,{"CODEX_ECONOMY_HOME":str(base/"state")})
        env.start();self.addCleanup(env.stop)
        self.root=base/"project";self.root.mkdir()
        (self.root/"main.py").write_bytes(b"answer = 1\n")

    def test_inventory_is_detection_only(self):
        with patch.object(tools,"find_tool",side_effect=lambda n:"/fixture/tool" if n=="aider" else None):
            self.assertTrue(tools.inventory()["aider"])
            self.assertFalse(tools.inventory()["opencode"])

    def test_git_patch_replay_checks_actual_bytes_without_project_mutation(self):
        if not tools.find_tool("git"):self.skipTest("Git not installed")
        before={"main.py":b"answer = 1\n"};after={"main.py":b"answer = 2\n"}
        diff=aider_pilot.patch_bytes(before,after)
        self.assertEqual(tools.verify_patch(before,after,diff)["status"],"passed")
        self.assertEqual(tools.verify_patch(before,{"main.py":b"answer = 3\n"},diff)["status"],"failed")
        self.assertEqual((self.root/"main.py").read_bytes(),before["main.py"])

    @unittest.skipUnless(os.environ.get("ECONOMY_AIDER_REAL_TEST")=="1","optional real local CLIs")
    def test_ruff_detects_new_undefined_names_not_existing_diagnostics(self):
        self.assertIsNotNone(tools.find_tool("ruff"))
        before={"main.py":b"answer = old_missing\n"}
        after={"main.py":b"answer = old_missing\nvalue = new_missing\n"}
        result=tools.ruff_regressions(before,after)
        self.assertEqual(result["status"],"regression",result)
        self.assertEqual(result["new_diagnostics"],1)
        self.assertEqual(result["files"][0]["new_rules"],{"F821":1})
        good=tools.ruff_regressions(before,{"main.py":b"answer = 2\n"})
        self.assertEqual(good["status"],"no_new_critical_diagnostics",good)
        self.assertEqual(good["current_diagnostics"],0)

    @unittest.skipUnless(os.environ.get("ECONOMY_AIDER_REAL_TEST")=="1","optional real local CLIs")
    def test_real_ast_grep_matches_code_not_comments_or_strings(self):
        self.assertIsNotNone(tools.find_tool("ast_grep"))
        source=b'# print(1)\nlabel = "print(2)"\nprint( 3 )\nprint(4)\n'
        result=tools.structural_search({"main.py":source},"print($ARG)")
        self.assertEqual(result["matches"],[
            {"path":"main.py","start_line":3,"end_line":3},
            {"path":"main.py","start_line":4,"end_line":4}],result)
        self.assertEqual(result["model_requests"],0)
        empty=tools.structural_search({"main.py":source},"unknown($ARG)")
        self.assertEqual(empty["matches"],[],empty)

    def test_desktop_requires_saved_local_scope_and_confirmation(self):
        app=desktop.Application()
        identifier=history.create_chat("Quality test",str(self.root))
        data={"action":"aider-propose","id":identifier,"files":["main.py"],"task":"Change answer"}
        with patch.object(aider_pilot,"run_pilot") as run:
            with self.assertRaises(ValueError):app.dispatch(data)
            with self.assertRaises(ValueError):app.dispatch({**data,"confirm":True})
            run.assert_not_called()
        scope={"kind":"local","target":"","root":str(self.root),"write":True,"commands":[]}
        app.dispatch({"action":"agent-scope-save","id":identifier,"scope":scope,"confirm":True})
        history.set_execution_access(identifier,"read")
        report={"status":"proposal","changed_files":["main.py"]}
        with patch.object(aider_pilot,"run_pilot",return_value=(report,b"patch")) as run,patch.object(aider_pilot,"save_proposal"):
            result=app.dispatch({**data,"confirm":True})
            self.assertEqual(result["patch_preview"],"patch")
            self.assertEqual(result["report"]["status"],"proposal")
            self.assertEqual(run.call_args.args[1],["main.py"])
        self.assertEqual((self.root/"main.py").read_bytes(),b"answer = 1\n")

    def test_desktop_dependency_scan_and_readonly_context_require_explicit_scope(self):
        (self.root/"main.py").write_text("from contract import ANSWER\nanswer = ANSWER\n",encoding="utf-8")
        (self.root/"contract.py").write_text("ANSWER = 1\n",encoding="utf-8")
        app=desktop.Application()
        identifier=history.create_chat("Context test",str(self.root))
        data={"action":"coding-dependencies","id":identifier,"files":["main.py"]}
        with self.assertRaises(ValueError):app.dispatch({**data,"confirm":True})
        scope={"kind":"local","target":"","root":str(self.root),"write":False,"commands":[]}
        app.dispatch({"action":"agent-scope-save","id":identifier,"scope":scope,"confirm":True})
        history.set_execution_access(identifier,"read")
        with patch.object(aider_pilot,"run_pilot") as run:
            with self.assertRaises(ValueError):app.dispatch(data)
            result=app.dispatch({**data,"confirm":True})
            self.assertEqual(result["model_requests"],0)
            self.assertEqual([x["path"] for x in result["candidates"]],["contract.py"])
            run.assert_not_called()
        report={"status":"review_required","editor_diagnostics":[{"private":"fixture"}]}
        with patch.object(aider_pilot,"run_pilot",return_value=(report,b"patch")) as run,patch.object(aider_pilot,"save_proposal"):
            result=app.dispatch({**data,"action":"aider-propose","task":"Change answer",
                                 "references":["contract.py"],"independent_review":True,"confirm":True})
            self.assertEqual(run.call_args.kwargs["reference_names"],["contract.py"])
            self.assertIs(run.call_args.kwargs["independent_review"],True)
            self.assertNotIn("editor_diagnostics",result["report"])
            self.assertEqual(result["private_diagnostics"],[{"private":"fixture"}])

    def test_desktop_structural_search_never_calls_model(self):
        app=desktop.Application()
        identifier=history.create_chat("Search test",str(self.root))
        scope={"kind":"local","target":"","root":str(self.root),"write":False,"commands":[]}
        app.dispatch({"action":"agent-scope-save","id":identifier,"scope":scope,"confirm":True})
        history.set_execution_access(identifier,"read")
        with patch.object(aider_pilot,"run_pilot") as run,patch.object(tools,"structural_search",return_value={"matches":[],"model_requests":0}) as search:
            result=app.dispatch({"action":"structural-search","id":identifier,"files":["main.py"],"pattern":"answer","confirm":True})
            self.assertEqual(result["model_requests"],0)
            self.assertEqual(search.call_args.args[0],{"main.py":b"answer = 1\n"})
            run.assert_not_called()


class SchemaContractTests(unittest.TestCase):
    # Synthetic reproduction of the uploaded project's missing-property bug.
    # No private project source or real provider calls are included.
    schema=b"""def obj(**properties):
    return {"type":"object","properties":properties,"required":list(properties),"additionalProperties":False}
SCHEMA=obj(goal={}, audience={}, timeline={})
"""
    source=b"""from .rubric import SCHEMA
from copy import deepcopy
REPORT_SECTIONS = (
    ("assessment", ("goal", "audience")),
    ("timeline", ("timeline",)),
)
def report_schema(fields):
    return deepcopy({field: SCHEMA["properties"][field] for field in fields})
def section(fields):
    return report_schema(fields)
def report():
    for name, fields in REPORT_SECTIONS:
        yield (name, lambda: section(fields))
"""
    def test_literal_registry_regression_detected_without_executing_imports(self):
        before={"studio/ai.py":self.source,"studio/rubric.py":self.schema}
        changed=self.source.replace(b'    ("timeline", ("timeline",)),',
                                    b'    ("timeline", ("timeline",)),\n    ("content_strategy", ("audience_analysis", "distribution_plan", "content_calendar", "engagement_strategy")),')
        result=quality_tools.schema_contract_regressions(before,{"studio/ai.py":changed})
        self.assertEqual(result["status"],"regression",result)
        self.assertEqual(result["new_missing_keys"],4)
        self.assertEqual({x["key"] for x in result["findings"]},
                         {"audience_analysis","distribution_plan","content_calendar","engagement_strategy"})

    def test_existing_missing_property_not_new_and_added_schema_key_allowed(self):
        invalid=self.source.replace(b'"timeline",)),',b'"missing",)),')
        before={"studio/ai.py":invalid,"studio/rubric.py":self.schema}
        self.assertEqual(quality_tools.schema_contract_regressions(before,{"studio/ai.py":invalid})["status"],"no_new_detected")
        valid={"studio/ai.py":self.source,"studio/rubric.py":self.schema}
        self.assertEqual(quality_tools.schema_contract_regressions(valid,{"studio/ai.py":invalid,"studio/rubric.py":self.schema.replace(b"timeline={}",b"timeline={}, missing={}")})["status"],"no_new_detected")

    def test_unrelated_or_dynamic_registry_not_treated_as_contract(self):
        unrelated=self.source.replace(b"lambda: section(fields)",b"lambda: list(fields)")
        before={"studio/ai.py":unrelated,"studio/rubric.py":self.schema}
        self.assertEqual(quality_tools.schema_contract_regressions(before,{"studio/ai.py":unrelated})["status"],"not_applicable")
