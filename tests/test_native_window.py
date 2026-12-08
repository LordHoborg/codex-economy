import sys
import types
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch, MagicMock

import native_window

class NativeWindowTests(unittest.TestCase):
    def test_native_window_uses_local_server_and_no_browser(self):
        webview=types.SimpleNamespace(settings={},create_window=MagicMock(),start=MagicMock())
        with tempfile.TemporaryDirectory() as d, patch.dict(sys.modules,{"webview":webview}), patch("desktop.webbrowser.open") as browser, patch("economy.state_dir",return_value=Path(d)), patch("app_icon.windows_app_id"):
            self.assertEqual(native_window.launch(),0)
            self.assertTrue((Path(d)/"EconomyStudio.ico").exists())
        url=webview.create_window.call_args.kwargs["url"]
        self.assertTrue(url.startswith("http://127.0.0.1:"))
        self.assertIn("/#",url)
        self.assertNotIn("js_api",webview.create_window.call_args.kwargs)
        self.assertTrue(webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"])
        self.assertFalse(webview.start.call_args.kwargs["debug"])
        self.assertTrue(webview.start.call_args.kwargs["private_mode"])
        browser.assert_not_called()
