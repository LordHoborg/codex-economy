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

    def test_nvidia_key_first_setup_and_catalog_without_inference(self):
        app=desktop.Application()
        with patch.dict(os.environ,{"NVIDIA_API_KEY":""}):
            saved=app.dispatch({"action":"setup","name":"nvidia","key":"fixture-nvidia-key","models":"","remember":False})
            self.assertTrue(saved["pending_models"])
            self.assertEqual(os.environ["NVIDIA_API_KEY"],"fixture-nvidia-key")
            self.assertNotIn("nvidia",{p.name for p in smart.providers()})
            with patch.object(smart,"transport",return_value={"data":[{"id":"fixture/model-a"},{"id":"fixture/model-b"}]}) as request:
                result=app.dispatch({"action":"direct-catalog","name":"nvidia"})
                self.assertEqual(result["models"],["fixture/model-a","fixture/model-b"])
                request.assert_called_once()
                self.assertEqual(request.call_args.args[1],"/models")
            with self.assertRaisesRegex(ValueError,"Confirm free-only"):
                app.dispatch({"action":"setup","name":"nvidia","models":"fixture/model-a"})
            result=app.dispatch({"action":"setup","name":"nvidia","models":"fixture/model-a","confirm_free":True})
            self.assertTrue(result["saved"]["ready"])
            self.assertEqual(result["saved"]["models"],["fixture/model-a"])
            self.assertFalse(result["saved"]["auto"])

    def test_nvidia_routing_status_distinguishes_key_policy_and_private_trust(self):
        app=desktop.Application()
        with patch.dict(os.environ,{"NVIDIA_API_KEY":"fixture-nvidia-key"}):
            result=app.dispatch({"action":"provider-routing-status","name":"nvidia"})
            self.assertFalse(result["configured"])
            self.assertIn("policy not activated",result["reason"])
            app.dispatch({"action":"setup","name":"nvidia","models":"","auto":True,"confirm_free":True})
            with patch.object(smart,"discover",return_value=[]):
                result=app.dispatch({"action":"provider-routing-status","name":"nvidia"})
                self.assertTrue(result["configured"])
                self.assertIn("trust not enabled",result["reason"])
            app.dispatch({"action":"setup","name":"nvidia","models":"","auto":True,"confirm_free":True,"private":True})
            p=next(x for x in smart.providers() if x.name=="nvidia")
            with patch.object(smart,"discover",return_value=[smart.Candidate(p,"fixture/model")]):
                result=app.dispatch({"action":"provider-routing-status","name":"nvidia"})
                self.assertEqual(result["eligible"],["fixture/model"])
                self.assertTrue(result["auto"])

    def test_nvidia_auto_setup_requires_attestation_and_no_manual_models(self):
        app=desktop.Application()
        with patch.dict(os.environ,{"NVIDIA_API_KEY":"fixture-nvidia-key"}),patch.object(smart,"transport") as send:
            pending=app.dispatch({"action":"setup","name":"nvidia","models":"","auto":True})
            self.assertTrue(pending["pending_models"])
            self.assertNotIn("nvidia",{p.name for p in smart.providers()})
            saved=app.dispatch({"action":"setup","name":"nvidia","models":"","auto":True,"confirm_free":True})
            self.assertTrue(saved["saved"]["ready"])
            self.assertTrue(saved["saved"]["auto"])
            self.assertEqual(saved["saved"]["models"],[])
            send.assert_not_called()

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
            self.assertTrue(body["messages"][-1]["content"].endswith(task))
            self.assertEqual(timeout,120)
            calls.append((body["model"],body["stream"]))
            if len(calls)==1:
                raise urllib.error.URLError(socket.timeout("private URL omitted"))
            if len(calls)==2:
                raise ConnectionResetError("interrupted fallback")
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
        self.assertEqual(len(calls),3)
        self.assertEqual(calls[0],(calls[1][0],True))
        self.assertFalse(calls[1][1])
        self.assertTrue(calls[2][1])
        self.assertNotEqual(calls[0][0],calls[2][0])
        self.assertEqual(history.get_chat(chat)["messages"][-2]["text"],task)
        self.assertNotIn("provider:cloudflare",smart.load_health())

    def test_interrupted_stream_recovers_without_model_switch(self):
        router=smart.Router("free",0,False)
        events=[]
        with patch.object(streaming,"stream_complete",side_effect=smart.Unavailable("Connection closed before complete streaming response",30,False)) as stream,patch.object(smart,"complete",return_value="Recovered") as complete:
            self.assertEqual(router.run("Answer the question.",stream=True,on_event=lambda k,v:events.append((k,v))),"Recovered")
            stream.assert_called_once();complete.assert_called_once()
            self.assertEqual(stream.call_args.args[0].id,complete.call_args.args[0].id)
            self.assertIn(("context","Recovering interrupted stream with a non-streaming request"),events)
        with patch.object(streaming,"stream_complete",side_effect=smart.Unavailable("HTTP 403",3600,True)),patch.object(smart,"complete") as complete:
            with self.assertRaises(ValueError):smart.Router("free",0,False).run("Answer.",stream=True,on_event=lambda *_:None)
            complete.assert_not_called()

    def test_dns_retry_is_bounded_and_never_retries_http_denial(self):
        opener=MagicMock()
        req=object()
        dns=urllib.error.URLError(socket.gaierror("fixture"))
        with patch.object(smart.time,"sleep"):
            opener.open.side_effect=[dns,"recovered"]
            self.assertEqual(smart.open_with_dns_retry(opener,req,40),"recovered")
            self.assertEqual(opener.open.call_count,2)
            opener.reset_mock();opener.open.side_effect=dns
            with self.assertRaises(urllib.error.URLError):
                smart.open_with_dns_retry(opener,req,40)
            self.assertEqual(opener.open.call_count,2)
            opener.reset_mock();opener.open.side_effect=urllib.error.HTTPError("https://example.test",403,"denied",{},None)
            with self.assertRaises(urllib.error.HTTPError):
                smart.open_with_dns_retry(opener,req,40)
            opener.open.assert_called_once()

    def test_stop_does_not_fallback_or_mark_provider_failed(self):
        router=smart.Router("free",0,False)
        stopped=[False]
        router.stop_requested=lambda:stopped[0]
        def stream(c,p,n,emit):
            emit("partial")
            stopped[0]=True
            emit("discard")
        events=[]
        with patch.object(streaming,"stream_complete",side_effect=stream) as call,patch.object(smart,"complete") as fallback:
            with self.assertRaises(smart.RequestStopped):
                router.run("Answer the question.",stream=True,on_event=lambda k,v:events.append((k,v)))
            call.assert_called_once()
            fallback.assert_not_called()
        self.assertIn(("delta","partial"),events)
        self.assertNotIn(("delta","discard"),events)

    def test_strict_action_stream_never_returns_truncated_json(self):
        action=json.dumps({"op":"list","path":"."})
        def source(reason=None,done=False):
            obj={"choices":[{"delta":{"content":action},"finish_reason":reason}]}
            return io.BytesIO(("data: "+json.dumps(obj)+"\n\n"+("data: [DONE]\n\n" if done else "")).encode())
        for response in (source(),source("length",True),source("content_filter",True)):
            with self.assertRaises(smart.Unavailable):
                streaming.consume(response,False,lambda _:None,allow_partial=False)
        self.assertEqual(streaming.consume(source("stop",True),False,lambda _:None,allow_partial=False),action)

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
