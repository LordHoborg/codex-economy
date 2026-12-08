import datetime as dt
import json
import os
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
from unittest.mock import patch

import desktop
import history
import smart
import streaming
import io

class ChatReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        env=patch.dict(os.environ,{"CODEX_ECONOMY_HOME":self.temp.name,"GROQ_API_KEY":"fixture-groq","NVIDIA_API_KEY":"fixture-nvidia"})
        env.start()
        self.addCleanup(env.stop)
        self.id=history.create_chat("Test")
        smart.configure("groq",["model-g"],str(dt.date.today()))
        smart.configure("nvidia",["model-n"],str(dt.date.today()))

    def test_long_persian_http_retry_and_fallback(self):
        task="پرامپت فارسی طولانی "*1800+" پایان پیام بدون حذف"
        self.assertGreater(len(task),12000)
        server=desktop.make_server()
        worker=threading.Thread(target=server.serve_forever,daemon=True)
        worker.start()
        base="http://"+server.host
        calls=[]
        def fixture(provider,endpoint,body=None):
            if endpoint=="/models":
                return {"data":[{"id":"model-g" if provider.name=="groq" else "model-n","context_window":131072}]}
            calls.append(provider.name)
            self.assertTrue(body["messages"][-1]["content"].endswith(task))
            if provider.name=="groq":
                raise smart.Unavailable("Rate limit",300,True)
            return {"choices":[{"message":{"content":"پاسخ کامل"},"finish_reason":"stop"}]}
        def api(public,retry=False):
            req=urllib.request.Request(base+"/api",data=json.dumps({"action":"chat","id":self.id,"task":task,"public":public,"retry":retry,"mode":"free","context_mode":"compact","stream":False},ensure_ascii=False).encode(),headers={"Content-Type":"application/json","Origin":base,"X-Economy-Token":server.token})
            with urllib.request.urlopen(req,timeout=10) as response:
                return json.load(response)
        try:
            with patch.object(smart,"transport",side_effect=fixture),patch.object(smart,"score",side_effect=lambda c,*a:10 if c.provider.name=="groq" else 0):
                with self.assertRaises(urllib.error.HTTPError) as err:
                    api(False)
                self.assertIn("permission required",json.load(err.exception)["error"])
                self.assertEqual(calls,[])
                self.assertEqual(api(True,True)["answer"],"پاسخ کامل")
            self.assertEqual(calls,["groq","nvidia"])
            messages=history.get_chat(self.id)["messages"]
            self.assertEqual([m["text"] for m in messages],[task,"پاسخ کامل"])
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=3)

    def test_edited_branch_preserves_original(self):
        history.add_message(self.id,"user","first")
        history.add_message(self.id,"assistant","answer")
        history.add_message(self.id,"user","edit me")
        branch=history.fork_before(self.id,2)
        self.assertEqual([x["text"] for x in history.get_chat(branch)["imported"]],["first","answer"])
        self.assertEqual(len(history.get_chat(self.id)["messages"]),3)

    def test_image_routing_and_length_limit(self):
        c=smart.Candidate(smart.Provider("openrouter","https://example.test","", "catalog"),"vision:free",100000,True)
        image="data:image/png;base64,iVBORw0KGgo="
        with patch.object(smart,"transport",return_value={"choices":[{"finish_reason":"length","message":{"content":"partial"}}]}) as send:
            answer=smart.complete(c,"describe",100,images=[image],allow_partial=True)
            self.assertIn("Output limit reached",answer)
            self.assertEqual(send.call_args.args[2]["messages"][-1]["content"][1]["image_url"]["url"],image)
        with patch.object(smart.Router,"candidates",return_value=[smart.Candidate(c.provider,"text:free")]),patch.object(smart,"complete") as send:
            with self.assertRaisesRegex(ValueError,"image-capable"):
                smart.Router("free",0,True).run("describe",images=[image])
            send.assert_not_called()

    def test_latest_mirror_suffix(self):
        u={"role":"user","text":"last shared"}
        a={"role":"assistant","text":"answer"}
        extra={"role":"user","text":"newest question"}
        self.assertEqual(history.extend_latest([u,a],[u,a,extra]),[u,a,extra])
        self.assertEqual(history.extend_latest([u,a],[u,extra]),[u,a])

    def test_stream_length_limit_keeps_partial_for_chat(self):
        raw=b'data: {"choices":[{"delta":{"content":"partial"},"finish_reason":"length"}]}\n'
        self.assertIn("Output limit reached",streaming.consume(io.BytesIO(raw),False,lambda _:None,allow_partial=True))
