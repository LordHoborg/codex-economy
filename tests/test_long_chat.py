import datetime as dt
import io
import json
import os
import socket
import tempfile
import unittest
import urllib.error
from unittest.mock import patch, MagicMock

import desktop
import history
import smart
import streaming

class LongChatTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env=patch.dict(os.environ,{"CODEX_ECONOMY_HOME":temp.name,"CLOUDFLARE_API_TOKEN":"fixture-cf"})
        env.start()
        self.addCleanup(env.stop)
        self.ids=["@cf/google/gemma-4-26b-a4b-it","@cf/zai-org/glm-4.7-flash","@cf/openai/gpt-oss-20b"]
        smart.configure("cloudflare",self.ids,str(dt.date.today()),account_id="a"*32,private=True)

    def test_explicit_models_saved_and_read_back(self):
        app=desktop.Application()
        result=app.dispatch({"action":"setup","name":"cloudflare","models":", ".join(self.ids),"account_id":"a"*32,"confirm_free":True,"private":True,"auto":False})
        self.assertEqual(result["saved"]["models"],self.ids)
        self.assertTrue(result["saved"]["ready"])
        # Fresh application reads persisted settings, not just the input form.
        p=next(x for x in desktop.Application().dispatch({"action":"providers"})["providers"] if x["name"]=="cloudflare")
        self.assertEqual(p["models"],self.ids)
        with patch.object(smart,"transport") as send:
            candidates=smart.discover(next(p for p in smart.providers() if p.name=="cloudflare"))
            self.assertEqual([x.model for x in candidates],self.ids)
            send.assert_not_called()

    def test_long_persian_prompt_streams_complete_task_and_falls_back(self):
        app=desktop.Application()
        chat=history.create_chat("Long request")
        task=("درخواست طولانی فارسی برای بررسی پروژه و پاسخ دقیق. "*320)+" پایان یکتا"
        self.assertGreater(len(task),13331)
        history.add_message(chat,"user","Earlier request")
        history.add_message(chat,"assistant","Earlier answer")
        calls=[]
        def opener(request,timeout):
            body=json.loads(request.data)
            self.assertTrue(body["stream"])
            self.assertTrue(body["messages"][-1]["content"].endswith(task))
            self.assertEqual(timeout,120)
            calls.append(body["model"])
            if len(calls)==1:
                raise urllib.error.URLError(socket.timeout("private URL omitted"))
            res=MagicMock()
            res.headers={"Content-Type":"text/event-stream"}
            source=io.BytesIO(b'data: {"choices":[{"delta":{"content":"OK"},"finish_reason":"stop"}]}\n\ndata: [DONE]\n')
            res.readline.side_effect=source.readline
            res.__enter__.return_value=res
            return res
        with patch.object(streaming.urllib.request,"build_opener") as build:
            build.return_value.open.side_effect=opener
            result=app.dispatch({"action":"chat","id":chat,"task":task,"mode":"free","public":False,"context_mode":"balanced","stream":False})
        self.assertEqual(result["answer"],"OK")
        self.assertEqual(len(calls),2)
        self.assertNotEqual(calls[0],calls[1])
        self.assertEqual(history.get_chat(chat)["messages"][-2]["text"],task)
        self.assertNotIn("provider:cloudflare",smart.load_health())

    def test_safe_transport_error_categories(self):
        for exc,expected,wide in [
            (urllib.error.URLError(socket.timeout("secret")), "Timeout",False),
            (urllib.error.URLError(socket.gaierror("secret")), "DNS",True),
            (json.JSONDecodeError("secret","x",0), "invalid JSON",False),
            (ConnectionResetError("secret"), "Connection closed",False)]:
            err=smart.transport_failure(exc,"completion")
            self.assertIn(expected,str(err))
            self.assertNotIn("secret",str(err))
            self.assertEqual(err.provider_wide,wide)
