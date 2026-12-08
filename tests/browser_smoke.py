"""Optional real Chromium smoke test. Install Playwright only in the test environment."""
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from playwright.sync_api import sync_playwright, expect
import desktop
import history

class BrowserSmoke(unittest.TestCase):
    def test_import_continue_edit_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            project = root / "existing-project"
            project.mkdir()
            (project / "calculator.py").write_text("answer = 1\n", encoding="utf-8")
            logs = root / "sessions"
            logs.mkdir()
            (logs / "rollout.jsonl").write_text("\n".join(json.dumps(row) for row in [
                {"type":"session_meta","payload":{"id":"fixture-codex","cwd":str(project)}},
                {"type":"event_msg","payload":{"type":"user_message","message":"Existing calculator project"}},
                {"type":"event_msg","payload":{"type":"agent_message","message":"Previous implementation"}}
            ]), encoding="utf-8")
            def fake_run(router, prompt, validate=None, task_hint=None, **kwargs):
                router.last_model = "fixture/test-model"
                if validate:
                    return validate(json.dumps({"edits":[{"path":"calculator.py","content":"answer = 2\n"}]}))
                self.assertIn("Previous implementation", prompt)
                callback = kwargs.get("on_event")
                if callback:
                    callback("route", router.last_model)
                    callback("delta", "Continuation")
                return "Continuation using existing context"
            with patch.dict(os.environ, {"CODEX_ECONOMY_HOME": str(root / "state")}), \
                    patch("smart.Router.run", autospec=True, side_effect=fake_run):
                server = desktop.make_server()
                worker = threading.Thread(target=server.serve_forever, daemon=True)
                worker.start()
                try:
                    with sync_playwright() as pw:
                        browser = pw.chromium.launch(headless=True)
                        page = browser.new_page()
                        errors = []
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        page.on("dialog", lambda dialog: dialog.accept())
                        url = "http://" + server.host + "/#" + server.token
                        page.goto(url)
                        expect(page.locator("#status")).to_contain_text("Ready. Import")
                        page.locator("#account").fill("Personal")
                        page.locator("#scanPath").fill(str(logs))
                        page.locator("#scanCodex").click()
                        expect(page.locator("#status")).to_contain_text("Imported/refreshed 1")
                        chat_id = history.list_chats()[0]["id"]
                        page.locator("#conversation").select_option(chat_id)
                        expect(page.locator("#origin")).to_contain_text("Codex / Personal")
                        expect(page.locator("#transcript")).to_contain_text("Previous implementation")
                        page.locator("#task").fill("Continue the calculator")
                        page.locator("#contextPreview").click()
                        expect(page.locator("#contextStats")).to_contain_text("history messages selected")
                        page.locator("#send").click()
                        expect(page.locator("#transcript")).to_contain_text("Continuation using existing context")
                        page.locator("#task").fill("Fix calculator answer")
                        page.locator("#suggest").click()
                        expect(page.locator("#suggestions")).to_contain_text("calculator.py")
                        page.locator("#files").fill("calculator.py")
                        page.locator("#plan").click()
                        expect(page.locator("#diff")).to_contain_text("+answer = 2")
                        self.assertEqual((project/"calculator.py").read_text(), "answer = 1\n")
                        page.locator("#apply").click()
                        expect(page.locator("#status")).to_contain_text("Applied: calculator.py")
                        self.assertEqual((project/"calculator.py").read_text(), "answer = 2\n")
                        page.reload()
                        expect(page.locator("#status")).to_contain_text("Ready. Import")
                        page.locator("#conversation").select_option(chat_id)
                        expect(page.locator("#transcript")).to_contain_text("Continuation using existing context")
                        page.locator("#editPanel summary").click()
                        expect(page.locator("#savedPlans")).to_contain_text("Applied")
                        page.locator("#reopenPlan").click()
                        expect(page.locator("#status")).to_contain_text("Plan already applied")
                        self.assertFalse(errors, errors)
                        browser.close()
                finally:
                    server.shutdown()
                    server.server_close()
                    worker.join(timeout=5)
