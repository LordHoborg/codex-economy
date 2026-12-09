import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import install_desktop as installer


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.state=Path(self.temp.name).resolve()/"state"
        self.state.mkdir()
        (self.state/"history.json").write_bytes(b"keep this history")

    def fake_environment(self,path):
        scripts=Path(path)/"Scripts"
        scripts.mkdir(parents=True,exist_ok=True)
        for name in ("python.exe",*installer.TOOL_EXECUTABLES):
            (scripts/name).write_bytes(b"fixture")

    def test_existing_tools_reused_and_pinned_packages_checked(self):
        tools=self.state/"tool-env"
        self.fake_environment(tools)
        with patch.object(installer.venv,"EnvBuilder") as builder, \
             patch.object(installer,"install_packages") as packages, \
             patch.object(installer.subprocess,"run",return_value=subprocess.CompletedProcess([],0)) as run:
            self.assertEqual(installer.ensure_tool_environment(self.state),tools)
            builder.assert_not_called()
            packages.assert_called_once_with(tools/"Scripts"/"python.exe",installer.TOOL_PACKAGES)
            self.assertIn("check",run.call_args.args[0])
        self.assertEqual((self.state/"history.json").read_bytes(),b"keep this history")

    def test_first_install_creates_only_tool_environment(self):
        tools=self.state/"tool-env"
        with patch.object(installer.venv,"EnvBuilder") as builder, \
             patch.object(installer,"install_packages"), \
             patch.object(installer.subprocess,"run",return_value=subprocess.CompletedProcess([],0)):
            builder.return_value.create.side_effect=self.fake_environment
            self.assertEqual(installer.ensure_tool_environment(self.state),tools)
            builder.return_value.create.assert_called_once_with(tools)
        self.assertEqual((self.state/"history.json").read_bytes(),b"keep this history")

    def test_missing_executable_is_not_reported_as_success(self):
        tools=self.state/"tool-env"
        self.fake_environment(tools)
        (tools/"Scripts"/"ruff.exe").unlink()
        with patch.object(installer,"install_packages"), \
             patch.object(installer.subprocess,"run",return_value=subprocess.CompletedProcess([],0)):
            with self.assertRaisesRegex(RuntimeError,"ruff.exe"):
                installer.ensure_tool_environment(self.state)
        self.assertEqual((self.state/"history.json").read_bytes(),b"keep this history")

    def test_failed_install_keeps_prior_state(self):
        tools=self.state/"tool-env"
        self.fake_environment(tools)
        with patch.object(installer,"install_packages",side_effect=subprocess.CalledProcessError(1,["pip"])), \
             patch.object(installer.subprocess,"run",return_value=subprocess.CompletedProcess([],0)):
            with self.assertRaises(subprocess.CalledProcessError):
                installer.ensure_tool_environment(self.state)
        self.assertTrue((tools/"Scripts"/"python.exe").is_file())
        self.assertEqual((self.state/"history.json").read_bytes(),b"keep this history")

    def test_pip_install_does_not_inherit_provider_keys_or_custom_index(self):
        with patch.dict(os.environ,{"NVIDIA_API_KEY":"fixture","PIP_INDEX_URL":"https://invalid.test"}), \
             patch.object(installer.subprocess,"run") as run:
            installer.install_packages("python",installer.TOOL_PACKAGES)
            args=run.call_args.args[0];env=run.call_args.kwargs["env"]
            self.assertNotIn("NVIDIA_API_KEY",env)
            self.assertNotIn("PIP_INDEX_URL",env)
            self.assertIn("https://pypi.org/simple",args)
            self.assertIn("--isolated",args)

    def test_remote_docker_is_not_touched(self):
        with patch.dict(os.environ,{},clear=True), \
             patch.object(installer.shutil,"which",return_value="docker"), \
             patch.object(installer.subprocess,"run",side_effect=[
                 subprocess.CompletedProcess([],0,"remote\n",""),
                 subprocess.CompletedProcess([],0,"ssh://example.invalid\n","")]) as run:
            self.assertIn("not verified local",installer.prepare_test_image())
            self.assertEqual(run.call_count,2)

    def test_existing_local_image_is_reused_and_missing_image_pulled(self):
        for missing in (False,True):
            responses=[
                subprocess.CompletedProcess([],0,"desktop-linux\n",""),
                subprocess.CompletedProcess([],0,"npipe:////./pipe/dockerDesktopLinuxEngine\n",""),
                subprocess.CompletedProcess([],0,"linux\n",""),
                subprocess.CompletedProcess([],1 if missing else 0,"","")]
            if missing:responses.extend([subprocess.CompletedProcess([],0,"",""),
                                         subprocess.CompletedProcess([],0,"","")])
            with patch.dict(os.environ,{},clear=True), \
                 patch.object(installer.shutil,"which",return_value="docker"), \
                 patch.object(installer.subprocess,"run",side_effect=responses) as run:
                self.assertIn("ready",installer.prepare_test_image())
                pulls=[c.args[0] for c in run.call_args_list if "pull" in c.args[0]]
                self.assertEqual(len(pulls),int(missing))
                if missing:self.assertEqual(pulls[0][-1],installer.TEST_IMAGE)

    def test_missing_docker_is_optional(self):
        with patch.object(installer.shutil,"which",return_value=None), \
             patch.object(installer.subprocess,"run") as run:
            self.assertIn("Optional",installer.prepare_test_image())
            run.assert_not_called()
