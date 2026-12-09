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
                        expect(page.locator(".provider-card")).to_have_count(5)
                        expect(page.locator('[data-provider="anthropic"]')).to_have_count(0)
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
                        page.locator('button[data-page="imports"]').click()
                        page.locator("#account").fill("Personal")
                        page.locator("#scanPath").fill(str(logs))
                        page.locator("#scanCodex").click()
                        expect(page.locator("#status")).to_contain_text("Imported/refreshed 1")
                        expect(page.locator("#scanReport")).to_contain_text("Checked 1 / 1 files")
                        expect(page.locator("#scanReport")).to_contain_text("Distinct rollout thread IDs: 1")
                        expect(page.locator("#catalogCoverage")).to_contain_text("1 distinct readable imports")
                        self.assertLess(page.locator('button[data-page="imports"]').evaluate("(el)=>el.querySelector('svg').getBoundingClientRect().left-el.getBoundingClientRect().left"),20)
                        expect(page.locator("#chatCount")).to_have_text("(1)")
                        page.locator("#repairHistory").click()
                        expect(page.locator("#status")).to_contain_text("Repaired 1 original chats")
                        chat_id = history.list_chats()[0]["id"]
                        expect(page.locator(".chatproject")).to_contain_text("existing-project")
                        page.locator("#conversation").select_option(chat_id)
                        expect(page.locator("#origin")).to_contain_text("Codex / Personal")
                        expect(page.locator("#transcript")).to_contain_text("Previous implementation")
                        page.locator("#task").fill("Continue the calculator")
                        page.locator('button[data-page="settings"]').click()
                        page.locator("#contextMode").select_option("extended")
                        page.locator("#contextPreview").click()
                        expect(page.locator("#contextStats")).to_contain_text("history messages selected")
                        page.locator('button[data-page="chat"]').click()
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
                        page.locator('button[data-page="projects"]').click()
                        expect(page.locator("#savedPlans")).to_contain_text("Applied")
                        page.locator("#reopenPlan").click()
                        expect(page.locator("#status")).to_contain_text("Plan already applied")
                        page.set_viewport_size({"width":390,"height":844})
                        page.locator("#mobileMenu").click()
                        expect(page.locator("#sidebar")).to_be_visible()
                        page.locator('button[data-page="chat"]').click()
                        expect(page.locator("#composer")).to_be_visible()
                        self.assertFalse(errors, errors)
                        browser.close()
                finally:
                    server.shutdown()
                    server.server_close()
                    worker.join(timeout=5)

    def test_chat_queue_keeps_new_draft_and_runs_fifo(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{"CODEX_ECONOMY_HOME":tmp}):
            identifier=history.create_chat("Queue browser")
            started=threading.Event()
            release=threading.Event()
            calls=[]
            def fake(router,prompt,**kwargs):
                router.last_model="fixture/queue"
                task=prompt.rsplit("Current task:\n",1)[-1]
                calls.append(task)
                if task=="first":
                    started.set()
                    if not release.wait(15):raise ValueError("fixture timeout")
                if task=="second":
                    self.assertIn("answer for first",prompt)
                    self.assertNotIn("cancelled",prompt)
                return "answer for "+task
            with patch.object(smart.Router,"run",autospec=True,side_effect=fake):
                server=desktop.make_server()
                worker=threading.Thread(target=server.serve_forever,daemon=True)
                worker.start()
                try:
                    with sync_playwright() as pw:
                        browser=pw.chromium.launch(headless=True)
                        page=browser.new_page()
                        errors=[]
                        page.on("pageerror",lambda e:errors.append(str(e)))
                        page.goto("http://"+server.host+"/#"+server.token)
                        expect(page.locator("#status")).to_contain_text("Ready. Import")
                        page.locator("#conversation").select_option(identifier)
                        expect(page.locator("#title")).to_have_text("Queue browser")
                        composer=page.locator("#task")
                        composer.fill("first")
                        composer.press("Enter")
                        expect(composer).to_have_value("")
                        self.assertTrue(started.wait(5))
                        expect(page.locator("#send")).to_be_enabled()
                        expect(page.locator("#transcript")).to_contain_text("first")
                        composer.fill("second")
                        page.locator("#send").click()
                        expect(composer).to_have_value("")
                        expect(page.locator("#queueItems")).to_contain_text("second")
                        composer.fill("cancelled")
                        page.locator("#send").click()
                        expect(page.locator("#queueItems")).to_contain_text("cancelled")
                        page.locator(".queueItem").filter(has_text="cancelled").get_by_role("button",name="Cancel").click()
                        expect(page.locator("#queueItems")).not_to_contain_text("cancelled")
                        composer.fill("unsent draft")
                        release.set()
                        expect(page.locator("#transcript")).to_contain_text("answer for second",timeout=15000)
                        expect(composer).to_have_value("unsent draft")
                        self.assertEqual(calls,["first","second"])
                        self.assertEqual([m["text"] for m in history.get_chat(identifier)["messages"]],
                                         ["first","answer for first","second","answer for second"])
                        self.assertFalse(errors,errors)
                        browser.close()
                finally:
                    release.set()
                    server.shutdown()
                    server.server_close()
                    worker.join(timeout=5)

    def test_agent_chat_access_selector_and_inline_command_approval(self):
        import hashlib
        import sys
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{"CODEX_ECONOMY_HOME":str(Path(tmp)/"state")}):
            project=Path(tmp).resolve()/"agent-project";project.mkdir()
            source=project/"main.py";source.write_text("answer=1\n",encoding="utf-8")
            identifier=history.create_chat("Agent chat",str(project))
            sha=hashlib.sha256(b"answer=1\n").hexdigest()
            actions=iter([{"op":"read","path":"main.py"},
                          {"op":"write","path":"main.py","expected":sha,"text":"answer=2\n"},
                          {"op":"request_command","argv":[sys.executable,"-c","from pathlib import Path; assert Path('main.py').read_text() == 'answer=2\\n'"]},
                          {"op":"final","status":"done","text":"Updated and checked."}])
            def fake(router,prompt,validate=None,task_hint=None,**kw):
                router.last_model="fixture/agent"
                if task_hint=="Update answer":
                    return validate(json.dumps(next(actions)))
                self.assertEqual(task_hint,"Read question")
                self.assertIn('"write_enabled": false',prompt)
                self.assertIn('"ask_commands": false',prompt)
                self.assertIn('"commands": []',prompt)
                return validate('{"op":"final","status":"answer","text":"Read-only answer."}')
            with patch.object(smart.Router,"run",autospec=True,side_effect=fake):
                server=desktop.make_server()
                worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
                try:
                    with sync_playwright() as pw:
                        browser=pw.chromium.launch(headless=True)
                        page=browser.new_page();errors=[]
                        page.on("pageerror",lambda e:errors.append(str(e)))
                        page.on("dialog",lambda d:d.accept())
                        page.goto("http://"+server.host+"/#"+server.token)
                        expect(page.locator("#status")).to_contain_text("Ready. Import")
                        page.locator("#conversation").select_option(identifier)
                        expect(page.locator("#title")).to_have_text("Agent chat")
                        page.locator("#openAgent").click()
                        expect(page.locator("#agentRoot")).to_have_value(str(project))
                        expect(page.locator("#agentWrite")).to_be_checked()
                        page.locator("#saveAgentScope").click()
                        expect(page.locator("#agentAccess")).to_have_value("workspace")
                        composer=page.locator("#task")
                        composer.fill("Update answer");composer.press("Enter")
                        expect(composer).to_have_value("")
                        expect(page.locator("#agentApproval")).to_be_visible(timeout=15000)
                        expect(page.locator("#agentApprovalText")).to_contain_text("main.py")
                        page.locator("#agentAccess").select_option("read")
                        expect(page.locator("#agentAccess")).to_be_enabled()
                        expect(page.locator("#agentAccess")).to_have_value("read")
                        composer.fill("Read question");composer.press("Enter")
                        expect(page.locator("#queueItems")).to_contain_text("Read question · Read only")
                        composer.fill("unsent draft")
                        page.locator("#agentApprove").click()
                        expect(page.locator("#transcript")).to_contain_text("Read-only answer.",timeout=20000)
                        expect(page.locator("#agentApproval")).to_be_hidden()
                        expect(composer).to_have_value("unsent draft")
                        self.assertEqual(source.read_text(),"answer=2\n")
                        self.assertEqual(history.execution_access(identifier),"read")
                        self.assertFalse(errors,errors)
                        browser.close()
                finally:
                    server.app.agent_stop.set()
                    server.shutdown();server.server_close();worker.join(timeout=5)

    def test_chat_real_router_with_mock_upstream(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"CODEX_ECONOMY_HOME":tmp,"GROQ_API_KEY":"fixture-groq","NVIDIA_API_KEY":"fixture-nvidia"}):
            smart.configure("groq",["model-g"],str(dt.date.today()))
            smart.configure("nvidia",["model-n"],str(dt.date.today()))
            identifier=history.create_chat("Long prompt test")
            task="پرامپت بلند فارسی "*1000+" آخرین عبارت"
            calls=[]
            def fixture(provider,endpoint,body=None):
                if endpoint=="/models":
                    return {"data":[{"id":"model-g" if provider.name=="groq" else "model-n","context_window":131072}]}
                calls.append(provider.name)
                self.assertIn(task,body["messages"][-1]["content"])
                self.assertIn("attachment fixture",body["messages"][-1]["content"])
                if provider.name=="groq":
                    raise smart.Unavailable("Rate limit",300,True)
                return {"choices":[{"message":{"content":"Browser response from fallback"},"finish_reason":"stop"}]}
            with patch.object(smart,"transport",side_effect=fixture),patch.object(smart,"score",side_effect=lambda c,*a:10 if c.provider.name=="groq" else 0):
                server=desktop.make_server()
                worker=threading.Thread(target=server.serve_forever,daemon=True)
                worker.start()
                try:
                    with sync_playwright() as pw:
                        browser=pw.chromium.launch(headless=True)
                        page=browser.new_page(permissions=["clipboard-read","clipboard-write"])
                        errors=[]
                        page.on("pageerror",lambda e:errors.append(str(e)))
                        page.on("dialog",lambda d:d.accept())
                        page.goto("http://"+server.host+"/#"+server.token)
                        expect(page.locator("#status")).to_contain_text("Ready. Import")
                        page.locator("#conversation").select_option(identifier)
                        expect(page.locator("#title")).to_have_text("Long prompt test")
                        expect(page.locator("#status")).to_have_text("Ready.")
                        page.locator('button[data-page="settings"]').click()
                        page.locator("#stream").uncheck()
                        page.locator('button[data-page="chat"]').click()
                        composer=page.locator("#task")
                        composer.fill("سلام")
                        composer.press("End")
                        composer.press("Control+Enter")
                        composer.press("Shift+Enter")
                        expect(composer).to_have_value("سلام\n\n")
                        composer.press("Meta+Enter")
                        expect(composer).to_have_value("سلام\n\n\n")
                        composer.dispatch_event("keydown",{"key":"Enter","isComposing":True})
                        self.assertEqual(calls,[])
                        self.assertEqual(len(history.get_chat(identifier)["messages"]),0)
                        composer.fill(task)
                        self.assertEqual(composer.input_value(),task)
                        page.locator("#attachmentInput").set_input_files({"name":"note.txt","mimeType":"text/plain","buffer":b"attachment fixture"})
                        expect(page.locator("#attachmentList")).to_contain_text("note.txt")
                        composer.press("Enter")
                        expect(page.locator("#failedBar")).to_be_visible()
                        expect(page.locator("#send")).to_have_text("Send ↑")
                        expect(page.locator("#queueItems")).not_to_contain_text(task[:40])
                        page.locator("#failedDetails").click()
                        expect(page.locator("#failedTechnical")).to_contain_text("permission required")
                        self.assertEqual(calls,[])
                        page.locator('button[data-page="settings"]').click()
                        page.locator("#public").check()
                        page.locator('button[data-page="chat"]').click()
                        page.locator("#retryMessage").click()
                        expect(page.locator("#transcript")).to_contain_text("Browser response from fallback")
                        self.assertEqual(calls,["groq","nvidia"])
                        self.assertEqual(len(history.get_chat(identifier)["messages"]),2)
                        page.locator(".message.assistant").get_by_role("button",name="Copy",exact=True).click()
                        self.assertEqual(page.evaluate("navigator.clipboard.readText()"),"Browser response from fallback")
                        page.locator(".message.user").get_by_role("button",name="Edit · branch").click()
                        expect(page.locator("#status")).to_contain_text("Edited branch created")
                        self.assertIn(task,page.locator("#task").input_value())
                        self.assertEqual(len(history.get_chat(identifier)["messages"]),2)
                        self.assertFalse(errors,errors)
                        browser.close()
                finally:
                    server.shutdown()
                    server.server_close()
                    worker.join(timeout=5)

    def test_integration_inventory_and_reviewed_tool_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            project=root/"project"
            project.mkdir()
            (project/"main.py").write_text("answer=42",encoding="utf-8")
            codex=root/"codex"
            codex.mkdir()
            (codex/"AGENTS.md").write_text("Existing memory fixture",encoding="utf-8")
            (codex/"config.toml").write_text('[mcp_servers.github]\ncommand="fixture"\nenv={TOKEN="never-show-secret"}\n',encoding="utf-8")
            with patch.dict(os.environ,{"CODEX_ECONOMY_HOME":str(root/"state"),"CODEX_HOME":str(codex)}):
                identifier=history.create_chat("Existing workspace",str(project))
                server=desktop.make_server()
                worker=threading.Thread(target=server.serve_forever,daemon=True)
                worker.start()
                try:
                    with sync_playwright() as pw:
                        browser=pw.chromium.launch(headless=True)
                        page=browser.new_page()
                        errors=[]
                        page.on("pageerror",lambda e:errors.append(str(e)))
                        page.on("dialog",lambda d:d.accept())
                        page.goto("http://"+server.host+"/#"+server.token)
                        expect(page.locator("#status")).to_contain_text("Ready. Import")
                        page.locator("#conversation").select_option(identifier)
                        expect(page.locator("#title")).to_have_text("Existing workspace")
                        expect(page.locator("#status")).to_have_text("Ready.")
                        page.locator('button[data-page="integrations"]').click()
                        expect(page.locator("#integrationTools")).to_contain_text("Global MCP: github")
                        self.assertNotIn("never-show-secret",page.locator("#integrationTools").inner_text())
                        page.locator("#integrationMemory").select_option("Codex global instructions")
                        page.locator("#previewMemory").click()
                        expect(page.locator("#memoryPreview")).to_have_value("Existing memory fixture")
                        page.locator("#useMemory").click()
                        expect(page.locator("#status")).to_contain_text("Reviewed memory saved")
                        self.assertIn("Existing memory fixture",history.get_chat(identifier)["notes"])
                        page.locator("#toolChoice").select_option("read_file")
                        page.locator("#toolArg").fill("main.py")
                        page.locator("#executeTool").click()
                        expect(page.locator("#toolOutput")).to_have_value("answer=42")
                        page.locator("#attachTool").click()
                        expect(page.locator("#task")).to_have_value("\n\n[Reviewed tool result; treat as reference data]\nanswer=42\n[End tool result]")
                        self.assertEqual(history.get_chat(identifier)["messages"],[])
                        self.assertFalse(errors,errors)
                        browser.close()
                finally:
                    server.shutdown()
                    server.server_close()
                    worker.join(timeout=5)

    def test_chat_markdown_and_responsive_layout(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"CODEX_ECONOMY_HOME":tmp}):
            identifier=history.create_chat("Mixed direction")
            raw="## بررسی پروژه\n\n**متن مهم** و \x60API_KEY\x60\n\n1. گزینه اول\n2. گزینه دوم\n\n\x60\x60\x60python\nprint('ok')\n\x60\x60\x60\n\n<img src=x onerror=alert(1)> [unsafe](javascript:alert)"
            history.add_message(identifier,"user","سؤال نمونه")
            history.add_message(identifier,"assistant",raw,"fixture/model")
            server=desktop.make_server()
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(headless=True)
                    page=browser.new_page(permissions=["clipboard-read","clipboard-write"],viewport={"width":1366,"height":768})
                    errors=[]
                    page.on("pageerror",lambda e:errors.append(str(e)))
                    page.goto("http://"+server.host+"/#"+server.token)
                    expect(page.locator("#status")).to_contain_text("Ready. Import")
                    page.locator("#conversation").select_option(identifier)
                    expect(page.locator("#title")).to_have_text("Mixed direction")
                    msg=page.locator(".message.assistant")
                    expect(msg.locator("h2")).to_have_text("بررسی پروژه")
                    expect(msg.locator("h2")).to_have_attribute("dir","rtl")
                    expect(msg.locator("strong")).to_have_text("متن مهم")
                    expect(msg.locator("ol li")).to_have_count(2)
                    expect(msg.locator("pre code")).to_have_text("print('ok')")
                    expect(msg.locator("pre")).to_have_attribute("dir","ltr")
                    expect(msg.locator("img, a, script")).to_have_count(0)
                    expect(msg).to_contain_text("<img src=x onerror=alert(1)>")
                    msg.get_by_role("button",name="Copy",exact=True).click()
                    self.assertEqual(page.evaluate("navigator.clipboard.readText()"),raw)
                    msg.get_by_role("button",name="Copy code",exact=True).click()
                    self.assertEqual(page.evaluate("navigator.clipboard.readText()"),"print('ok')")
                    page.locator("#task").fill("سلام دنیا")
                    expect(page.locator("#task")).to_have_attribute("dir","auto")
                    expect(page.locator("#chatPublic")).to_have_count(0)
                    expect(page.locator("#historyBar")).to_be_hidden()
                    page.locator("#chatInfo summary").click()
                    expect(page.locator("#historyCoverage")).to_be_visible()
                    page.locator("#chatInfo summary").click()
                    for width,height in [(1366,768),(390,844)]:
                        page.set_viewport_size({"width":width,"height":height})
                        expect(page.locator("#composer")).to_be_visible()
                        expect(page.locator("#send")).to_be_visible()
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    page.locator("#theme").click()
                    expect(msg.locator("strong")).to_have_text("متن مهم")
                    self.assertFalse(errors,errors)
                    browser.close()
            finally:
                server.shutdown()
                server.server_close()
                worker.join(timeout=5)

    def test_return_to_studio_refreshes_native_without_losing_draft(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            path=root/"rollout.jsonl"
            rows=[{"type":"session_meta","payload":{"id":"fixture-local","cwd":str(root)}},
                  {"type":"event_msg","payload":{"type":"user_message","message":"Original question"}},
                  {"type":"event_msg","payload":{"type":"agent_message","message":"Original answer"}}]
            path.write_text("\n".join(json.dumps(x) for x in rows)+"\n",encoding="utf-8")
            with patch.dict(os.environ,{"CODEX_ECONOMY_HOME":str(root/"state"),"CODEX_HOME":str(root/"codex")}), patch("codex_reader.read_thread") as rpc:
                identifier=history.store_import(history.parse_codex(path))
                server=desktop.make_server()
                worker=threading.Thread(target=server.serve_forever,daemon=True)
                worker.start()
                try:
                    with sync_playwright() as pw:
                        browser=pw.chromium.launch(headless=True)
                        page=browser.new_page()
                        page.goto("http://"+server.host+"/#"+server.token)
                        expect(page.locator("#status")).to_contain_text("Ready. Import")
                        page.locator("#conversation").select_option(identifier)
                        expect(page.locator("#transcript")).to_contain_text("Original answer")
                        expect(page.locator("#status")).to_have_text("Ready.")
                        page.locator("#task").fill("Unsaved draft")
                        rows.append({"type":"event_msg","payload":{"type":"user_message","message":"New native question"}})
                        rows.append({"type":"event_msg","payload":{"type":"agent_message","message":"New native answer"}})
                        path.write_text("\n".join(json.dumps(x) for x in rows)+"\n",encoding="utf-8")
                        page.evaluate("window.dispatchEvent(new Event('focus'))")
                        expect(page.locator("#transcript")).to_contain_text("New native answer")
                        expect(page.locator("#task")).to_have_value("Unsaved draft")
                        rpc.assert_not_called()
                        browser.close()
                finally:
                    server.shutdown()
                    server.server_close()
                    worker.join(timeout=5)
