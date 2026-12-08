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
import usage
import smart
import datetime as dt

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
                call=usage.begin("fixture","default","test-model")
                usage.finish(call,"fixture","ok",{"usage":{"prompt_tokens":12,"completion_tokens":6}})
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
                smart.configure("cloudflare",[],str(dt.date.today()),auto_discover=True,account_id="a"*32)
                os.environ["CLOUDFLARE_API_TOKEN"]="fixture-cf-key"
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
                        expect(page.locator("#welcome")).to_be_visible()
                        expect(page.locator("#composer")).to_be_hidden()
                        page.locator("#usageToggle").click()
                        expect(page.locator("#usageCards")).to_contain_text("10,000 Neurons/day free allocation")
                        expect(page.locator("#usageCards")).to_contain_text("remaining unknown")
                        expect(page.locator("#usageCards")).to_contain_text("Codex")
                        page.locator("#usageClose").click()
                        page.locator("#theme").click()
                        expect(page.locator("html")).to_have_attribute("data-theme","light")
                        page.locator("#welcomeProviders").click()
                        expect(page.locator(".provider-card")).to_have_count(6)
                        page.locator('[data-provider="groq"] button').click()
                        expect(page.locator("#editorTitle")).to_have_text("Connect Groq")
                        expect(page.locator("#cfSettings")).to_be_hidden()
                        expect(page.locator("#freeSettings")).to_be_visible()
                        page.locator("#connectionBox summary").click()
                        page.locator("#profileLabel").fill("Test work")
                        page.locator("#profileKey").fill("fixture-browser-key")
                        page.locator("#profileAdd").click()
                        expect(page.locator("#profileSelect")).to_contain_text("Test work")
                        page.locator("#freeAccount").check()
                        page.locator("#auto").check()
                        page.locator("#setup").click()
                        expect(page.locator("#status")).to_contain_text("Provider settings saved")
                        page.locator('[data-page="imports"]').click()
                        page.locator("#account").fill("Personal")
                        page.locator("#scanPath").fill(str(logs))
                        page.locator("#scanCodex").click()
                        expect(page.locator("#status")).to_contain_text("Imported/refreshed 1")
                        expect(page.locator("#scanReport")).to_contain_text("Checked 1 / 1 files")
                        expect(page.locator("#scanReport")).to_contain_text("Distinct rollout thread IDs: 1")
                        expect(page.locator("#catalogCoverage")).to_contain_text("1 distinct readable imports")
                        self.assertLess(page.locator('[data-page="imports"]').evaluate("(el)=>el.querySelector('svg').getBoundingClientRect().left-el.getBoundingClientRect().left"),20)
                        expect(page.locator("#chatCount")).to_have_text("(1)")
                        page.locator("#repairHistory").click()
                        expect(page.locator("#status")).to_contain_text("Repaired 1 original chats")
                        chat_id = history.list_chats()[0]["id"]
                        expect(page.locator(".chatproject")).to_contain_text("existing-project")
                        page.locator("#conversation").select_option(chat_id)
                        expect(page.locator("#origin")).to_contain_text("Codex / Personal")
                        expect(page.locator("#transcript")).to_contain_text("Previous implementation")
                        page.locator("#task").fill("Continue the calculator")
                        page.locator('[data-page="settings"]').click()
                        page.locator("#contextMode").select_option("extended")
                        page.locator("#contextPreview").click()
                        expect(page.locator("#contextStats")).to_contain_text("history messages selected")
                        page.locator('[data-page="chat"]').click()
                        page.locator("#send").click()
                        expect(page.locator("#transcript")).to_contain_text("Continuation using existing context")
                        page.locator("#usageToggle").click()
                        expect(page.locator("#usageRows")).to_contain_text("test-model")
                        expect(page.locator("#usageSummary")).to_contain_text("18 reported tokens")
                        page.locator("#usageClose").click()
                        page.locator("#task").fill("Fix calculator answer")
                        page.locator("#suggest").click()
                        expect(page.locator("#suggestions")).to_contain_text("calculator.py")
                        page.locator("#suggestions button").first.click()
                        expect(page.locator("#filePreview")).to_contain_text("answer = 1")
                        page.locator("#files").fill("calculator.py")
                        page.locator("#plan").click()
                        expect(page.locator("#diff")).to_contain_text("+answer = 2")
                        self.assertEqual((project/"calculator.py").read_text(), "answer = 1\n")
                        page.locator("#apply").click()
                        expect(page.locator("#status")).to_contain_text("Applied: calculator.py")
                        self.assertEqual((project/"calculator.py").read_text(), "answer = 2\n")
                        page.reload()
                        expect(page.locator("#status")).to_contain_text("Ready. Import")
                        expect(page.locator("html")).to_have_attribute("data-theme","light")
                        expect(page.locator("#conversation")).to_have_value(chat_id)
                        expect(page.locator("#contextMode")).to_have_value("extended")
                        page.locator("#conversation").select_option(chat_id)
                        expect(page.locator("#transcript")).to_contain_text("Continuation using existing context")
                        page.locator('[data-page="projects"]').click()
                        expect(page.locator("#savedPlans")).to_contain_text("Applied")
                        page.locator("#reopenPlan").click()
                        expect(page.locator("#status")).to_contain_text("Plan already applied")
                        page.set_viewport_size({"width":390,"height":844})
                        page.locator("#mobileMenu").click()
                        expect(page.locator("#sidebar")).to_be_visible()
                        page.locator('[data-page="chat"]').click()
                        expect(page.locator("#composer")).to_be_visible()
                        self.assertFalse(errors, errors)
                        browser.close()
                finally:
                    server.shutdown()
                    server.server_close()
                    worker.join(timeout=5)
