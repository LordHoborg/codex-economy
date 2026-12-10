import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import economy
import smart

class EconomyTests(unittest.TestCase):
    def test_atomic_write_retries_a_transient_windows_replace_lock(self):
        error = PermissionError("locked")
        error.winerror = 5
        replace = os.replace
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "receipt.json"
            path.write_text("before", encoding="utf-8")
            def replace_after_lock(source, destination):
                if swap.call_count == 1:
                    raise error
                replace(source, destination)
            with patch.object(os, "replace", side_effect=replace_after_lock) as swap, patch.object(economy.time, "sleep"):
                economy.atomic_write(path, "after")
            self.assertEqual(swap.call_count, 2)
            self.assertEqual(path.read_text(encoding="utf-8"), "after")

    def test_policy_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "AGENTS.md"
            p.write_text("Existing instructions\n", encoding="utf-8")
            self.assertTrue(economy.install_policy(p))
            self.assertFalse(economy.install_policy(p))
            self.assertIn("Existing instructions", p.read_text())
            self.assertTrue(economy.uninstall_policy(p))
            self.assertEqual(p.read_text(), "Existing instructions\n")
            self.assertFalse(economy.uninstall_policy(p))

    def test_malformed_markers(self):
        with self.assertRaises(ValueError):
            economy.remove_policy(economy.START)

    def test_quota_and_reserve(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {"CODEX_ECONOMY_HOME": d}):
            self.assertFalse(economy.quota_status()["allowed"])
            economy.record_quota(80, 90, 5)
            self.assertTrue(economy.quota_status()["allowed"])
            self.assertEqual(economy.quota_status()["daily_target_percent"], 12)
            economy.record_quota(20, 90, 5)
            self.assertFalse(economy.quota_status()["allowed"])
            economy.record_quota(80, 0, 5)
            self.assertFalse(economy.quota_status()["allowed"])

    def test_stale_observation(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {"CODEX_ECONOMY_HOME": d}):
            data = economy.record_quota(90, 90, 6)
            data["observed_at"] = (economy.now() - dt.timedelta(hours=2)).isoformat()
            economy.state_file().write_text(json.dumps(data))
            self.assertFalse(economy.quota_status()["allowed"])

    def test_routing(self):
        blocked = {"allowed": False}
        self.assertEqual(economy.route("simple", "public", blocked), "free")
        self.assertEqual(economy.route("simple", "private", blocked), "defer")
        self.assertEqual(economy.route("complex", "private", {"allowed": True}), "codex-review")

    def test_task_routes_free_without_codex(self):
        with patch.object(economy, "ask", return_value="answer") as ask, patch.object(
            economy, "codex_launch"
        ) as codex, patch.object(economy, "quota_status", return_value={"allowed": False}):
            self.assertEqual(economy.run_task("public task", "simple", True, "openrouter/free"), 0)
            ask.assert_called_once()
            codex.assert_not_called()

    def test_private_task_never_falls_back_to_free(self):
        with patch.object(economy, "ask") as ask, patch.object(
            economy, "codex_launch"
        ) as codex, patch.object(economy, "quota_status", return_value={"allowed": False}):
            with self.assertRaises(ValueError):
                economy.run_task("private task", "complex", False, "openrouter/free")
            ask.assert_not_called()
            codex.assert_not_called()

    def test_private_task_uses_read_only_codex(self):
        with patch.object(economy, "codex_launch", return_value=0) as codex, patch.object(
            economy, "quota_status", return_value={"allowed": True}
        ):
            self.assertEqual(economy.run_task("private task", "complex", False, "openrouter/free"), 0)
            codex.assert_called_once_with(["exec", "--sandbox", "read-only", "-"], "private task")

    def test_free_models(self):
        with patch.object(economy, "request_json", return_value={"data": [
            {"id": "test/free:free", "pricing": {"prompt": "0", "completion": "0"}},
            {"id": "test/paid:free", "pricing": {"prompt": "0.1", "completion": "0"}},
            {"id": "test/unknown:free", "pricing": {"prompt": "0"}}]}):
            self.assertEqual(economy.free_models(), ["test/free:free"])

    def test_ask_rejects_without_network(self):
        with patch.object(economy, "request_json") as network:
            for prompt, model, public in [
                ("test", "openrouter/free", False),
                ("password=supersecret123", "openrouter/free", True),
                ("test", "paid/model", True),
                ("x" * 16001, "openrouter/free", True)]:
                with self.assertRaises(ValueError):
                    economy.ask(prompt, model, public)
            network.assert_not_called()

    def test_free_router_payload(self):
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"}), patch.object(
            smart, "transport", return_value={"choices": [{"message": {"content": "answer"}}]}
        ) as network:
            self.assertEqual(economy.ask("Public example", "openrouter/free", True), "answer")
            provider, endpoint, body = network.call_args.args
            self.assertEqual(provider.name,"openrouter")
            self.assertEqual(endpoint, "/chat/completions")
            self.assertEqual(body["model"], "openrouter/free")
            self.assertEqual(body["provider"]["max_price"], {"prompt": 0, "completion": 0})
            self.assertNotIn("tools", body)
            self.assertNotIn("models", body)

if __name__ == "__main__":
    unittest.main()
