import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import repair_manager as repair

class RepairTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/"base";self.root.mkdir()
        self.home=Path(self.temp.name)/"state"
        for n in repair.REQUIRED:
            (self.root/n).write_text("value = 1\n",encoding="utf-8")
        (self.root/"tests").mkdir()
        (self.root/"tests"/"test_fixture.py").write_text(
            "import unittest, smart\nclass Test(unittest.TestCase):\n def test_value(self): self.assertEqual(smart.value, 2)\n",encoding="utf-8")
        self.manager=repair.Manager(self.root,self.home)

    def stage(self):
        files=repair.inventory(self.root)
        selected=repair.select_source(files,["smart.py"],"change value")
        updated,changed=repair.parse_patch(json.dumps({"edits":[{"path":"smart.py","old":"value = 1","new":"value = 2"}]}),files,selected)
        return self.manager.stage(files,updated,changed)

    def test_offline_diagnose_and_patch_permissions(self):
        self.assertIn("Python syntax: OK",self.manager.diagnose())
        files=repair.inventory(self.root)
        with self.assertRaises(ValueError):repair.select_source(files,["repair_manager.py"],"change updater")
        selected=repair.select_source(files,["smart.py"],"change value")
        for path,old,new in [("repair_manager.py","value = 1","value = 2"),("smart.py","wrong","value = 2"),("smart.py","value = 1","value =")]:
            with self.assertRaises(ValueError):repair.parse_patch(json.dumps({"edits":[{"path":path,"old":old,"new":new}]}),files,selected)

    def test_stage_retries_a_transient_windows_directory_lock(self):
        system_replace = os.replace
        attempts = 0

        def replace(source, target):
            nonlocal attempts
            if Path(source).name.startswith(".prepare-"):
                attempts += 1
                if attempts == 1:
                    error = PermissionError("temporary lock")
                    error.winerror = 5
                    raise error
            system_replace(source, target)

        with patch.object(os, "replace", side_effect=replace):
            identifier = self.stage()
        self.assertEqual(attempts, 2)
        self.assertIn("value = 2", self.manager.review(identifier))

    def test_proposal_requires_consent_and_leaves_original_unchanged(self):
        class Model:
            mode="free";premium_left=0;public=False
            def run(self,prompt,validate,**kw):
                assert "SOURCE EXCERPTS" in prompt
                return validate('{"edits":[{"path":"smart.py","old":"value = 1","new":"value = 2"}]}')
        with self.assertRaises(ValueError):self.manager.propose("change value",["smart.py"],False,Model())
        identifier=self.manager.propose("change value",["smart.py"],True,Model())
        self.assertIn("+value = 2",self.manager.review(identifier))
        self.assertEqual((self.root/"smart.py").read_text(),"value = 1\n")
        with self.assertRaises(ValueError):self.manager.activate(identifier,True)

    def test_candidate_test_activation_and_rollback(self):
        identifier=self.stage()
        def fake_run(argv,**kw):
            if "run" in argv:
                self.assertIn("--network",argv);self.assertIn("none",argv)
                self.assertIn("--read-only",argv);self.assertIn("--pull",argv)
                self.assertNotIn(str(self.home),argv)
                kw["stdout"].write(b"Ran 1 test in 0.001s\n\nOK\n")
            return subprocess.CompletedProcess(argv,0)
        with patch.object(repair.shutil,"which",return_value="docker"),patch.object(repair.subprocess,"run",side_effect=fake_run):
            self.assertEqual(self.manager.test(identifier),1)
        with self.assertRaises(ValueError):self.manager.activate(identifier)
        self.manager.activate(identifier,True)
        self.assertEqual((self.manager.active_root()/"smart.py").read_text(),"value = 2\n")
        self.assertEqual((self.root/"smart.py").read_text(),"value = 1\n")
        self.manager.rollback(True)
        self.assertEqual(self.manager.active_root(),self.root.resolve())

    def test_suggest_uses_fixed_category_not_receipt_contents(self):
        folder=self.home/"agent-runs";folder.mkdir(parents=True)
        repair.atomic_json(folder/("a"*32+".json"),{"status":"blocked","stop_reason":"Connection closed. PRIVATE_OBJECTIVE","objective":"PRIVATE_OBJECTIVE"})
        suggestion=self.manager.suggest()
        self.assertIn("smart.py:transport",suggestion["targets"])
        self.assertNotIn("PRIVATE_OBJECTIVE",str(suggestion))

    def test_repair_test_retries_only_bounded_recognized_failure(self):
        ids=["a"*32,"b"*32]
        with patch.object(repair.shutil,"which",return_value="docker"),patch.object(self.manager,"propose",side_effect=ids) as propose,patch.object(self.manager,"test",side_effect=[repair.CandidateTestFailure("failed",["test_fixture (Test)"]),2]):
            result=self.manager.prepare_and_test("change value",["smart.py"],True)
        self.assertEqual(result,{"id":ids[1],"passed":True,"tests":2,"rounds":2})
        self.assertIn("test_fixture (Test)",propose.call_args.args[0])
        self.assertIsNone(self.manager.active_id())
        with patch.object(repair.shutil,"which",return_value="docker"),patch.object(self.manager,"propose",return_value=ids[0]) as propose,patch.object(self.manager,"test",side_effect=ValueError("Docker unavailable")):
            with self.assertRaises(ValueError):self.manager.prepare_and_test("change value",["smart.py"],True)
            propose.assert_called_once()

    def test_review_preserves_crlf_source_on_windows(self):
        (self.root/"smart.py").write_bytes(b"value = 1\r\n")
        identifier=self.stage()
        self.assertIn("+value = 2",self.manager.review(identifier))
        root,_=self.manager.manifest(identifier)
        self.assertEqual((root/"app"/"smart.py").read_bytes(),b"value = 2\r\n")

    def test_changed_candidate_or_base_cannot_activate(self):
        identifier=self.stage()
        root,_=self.manager.manifest(identifier)
        (root/"app"/"smart.py").write_text("value = 9\n",encoding="utf-8")
        with self.assertRaises(ValueError):self.manager.activate(identifier,True)
        identifier=self.stage()
        (self.root/"smart.py").write_text("value = 3\n",encoding="utf-8")
        with self.assertRaises(ValueError):self.manager.manifest(identifier)

    @unittest.skipUnless(os.environ.get("ECONOMY_DOCKER_TEST"),"real Docker fixture not enabled")
    def test_real_isolated_candidate_test(self):
        identifier=self.stage()
        self.assertEqual(self.manager.test(identifier),1)
        self.manager.activate(identifier,True)
        self.assertEqual((self.manager.active_root()/"smart.py").read_text(),"value = 2\n")
