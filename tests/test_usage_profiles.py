import datetime as dt
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import time
import unittest
import urllib.error
from dataclasses import replace
from unittest.mock import patch, MagicMock

import app_icon
import connections
import desktop
import economy
import preferences
import profiles
import smart
import streaming
import usage

class UsageProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        env={"CODEX_ECONOMY_HOME":self.temp.name,"GROQ_API_KEY":"fixture-default"}
        self.env=patch.dict(os.environ,env)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(profiles.MEMORY.clear)
        self.vault=patch.object(connections,"vault",return_value=None)
        self.vault.start()
        self.addCleanup(self.vault.stop)

    def test_preferences_persist_without_authorization_or_key(self):
        a=desktop.Application()
        a.dispatch({"action":"save-preferences","values":{"theme":"light","context":"extended","mode":"smart","stream":False,"auto_quota":True,"last_chat":"abc","public":True,"premium":5,"key":"never-write"}})
        b=desktop.Application()
        prefs=b.dispatch({"action":"preferences"})
        self.assertEqual(prefs["theme"],"light")
        self.assertEqual(prefs["context"],"extended")
        self.assertFalse(prefs["stream"])
        self.assertEqual(prefs["last_chat"],"abc")
        self.assertNotIn("public",prefs)
        self.assertNotIn("key",prefs)
        self.assertEqual(b.premium_left,0)
        self.assertNotIn("never-write",preferences.path().read_text())

    def test_named_connection_settings_are_isolated_and_secret_is_not_written(self):
        today=str(dt.date.today())
        smart.configure("groq",["default-model"],today,private=True)
        a=profiles.add("groq","Work","fixture-work")
        b=profiles.add("groq","Personal","fixture-personal")
        profiles.select("groq",a)
        self.assertFalse(any(p.name=="groq" for p in smart.providers()))
        smart.configure("groq",["work-model"],today)
        p=next(p for p in smart.providers() if p.name=="groq")
        self.assertFalse(p.private)
        self.assertEqual(p.profile,a)
        self.assertEqual(profiles.get_key(p.name,p.key_env,p.profile),"fixture-work")
        profiles.select("groq",b)
        self.assertFalse(any(p.name=="groq" for p in smart.providers()))
        profiles.select("groq",profiles.DEFAULT)
        p=next(p for p in smart.providers() if p.name=="groq")
        self.assertTrue(p.private)
        self.assertEqual(p.models,("default-model",))
        self.assertNotIn("fixture-work",profiles.path().read_text())
        self.assertNotIn("fixture-personal",profiles.path().read_text())
        self.assertEqual(len([x for x in profiles.directory() if x["provider"]=="groq"]),3)
        with self.assertRaises(ValueError):
            profiles.add("groq","Duplicate","fixture-work")

    def test_remembered_named_key_restores_from_vault(self):
        backend=MagicMock()
        backend.get_password.return_value=None
        with patch.object(connections,"vault",return_value=backend):
            a=profiles.add("groq","Work","fixture-vault",True)
            backend.set_password.assert_called_with(connections.SERVICE,"profile:"+a,"fixture-vault")
            profiles.MEMORY.clear()
            backend.get_password.return_value="fixture-vault"
            self.assertEqual(profiles.get_key("groq","GROQ_API_KEY",a),"fixture-vault")
            self.assertNotIn("fixture-vault",profiles.path().read_text())
            profiles.remove("groq",a)
            backend.delete_password.assert_called_with(connections.SERVICE,"profile:"+a)

    def test_remember_existing_key_and_restore_after_restart(self):
        backend=MagicMock()
        entries={}
        backend.get_password.side_effect=lambda service,key:entries.get((service,key))
        backend.set_password.side_effect=lambda service,key,value:entries.__setitem__((service,key),value)
        with patch.object(connections,"vault",return_value=backend):
            connections.remember_active_key("groq")
            self.assertTrue(connections.credential_saved("groq"))
            os.environ.pop("GROQ_API_KEY",None)
            desktop.Application()
            self.assertEqual(os.environ["GROQ_API_KEY"],"fixture-default")
            identifier=profiles.add("groq","Work","fixture-named",True)
            profiles.select("groq",identifier)
            profiles.update_key("groq","fixture-named",False)
            profiles.MEMORY.clear()
            self.assertTrue(connections.credential_saved("groq"))
            self.assertEqual(profiles.get_key("groq","GROQ_API_KEY",identifier),"fixture-named")
            backend.delete_password.assert_not_called()

    def test_provider_cooldown_shared_across_profiles(self):
        a=profiles.add("groq","Work","fixture-work")
        b=profiles.add("groq","Personal","fixture-personal")
        today=str(dt.date.today())
        profiles.select("groq",a)
        smart.configure("groq",["model"],today)
        p=next(p for p in smart.providers() if p.name=="groq")
        health={}
        smart.record(health,smart.Candidate(p,"model"),False,0.1,300,True)
        profiles.select("groq",b)
        smart.configure("groq",["model"],today)
        other=next(p for p in smart.providers() if p.name=="groq")
        self.assertFalse(smart.eligible(smart.Candidate(other,"model"),smart.load_health(),True,"free",0,100))
        self.assertNotEqual(p.profile,other.profile)

    def test_reported_headers_and_tokens_are_measured_and_not_summed_as_quota(self):
        headers={"x-ratelimit-remaining-requests":"12","x-ratelimit-limit-requests":"20","x-ratelimit-reset-requests":"2h","x-ratelimit-remaining-tokens":"900"}
        a=usage.begin("groq","default","model-a")
        usage.finish(a,"groq","ok",{"usage":{"prompt_tokens":70,"completion_tokens":12}},headers)
        b=usage.begin("groq","default","model-b")
        usage.finish(b,"groq","error")
        report=usage.report()
        self.assertEqual(report["requests"],2)
        self.assertEqual(report["reported_input"],70)
        self.assertEqual(report["reported_output"],12)
        self.assertEqual(report["token_reported"],1)
        self.assertEqual(report["rows"][0]["limits"]["requests"]["remaining"],12)
        self.assertEqual(report["rows"][0]["limits"]["requests"]["unit"],"requests/day")
        self.assertIsNone(report["rows"][1]["input_tokens"])
        self.assertEqual(report["rows"][1]["limits"],{})

    def test_actual_nonstream_transport_records_usage(self):
        p=smart.parse_provider("groq",{"models":["model"],"verified_until":str(dt.date.today())})
        response=MagicMock()
        response.headers={"x-ratelimit-remaining-requests":"9"}
        response.read.return_value=b'{"choices":[{"message":{"content":"ok"}}],"usage":{"prompt_tokens":7,"completion_tokens":3}}'
        with patch.object(smart.urllib.request,"build_opener") as build:
            build.return_value.open.return_value.__enter__.return_value=response
            self.assertEqual(smart.complete(smart.Candidate(p,"model"),"Task",100),"ok")
            sent=build.return_value.open.call_args.args[0]
            self.assertEqual(sent.get_header("Authorization"),"Bearer fixture-default")
        result=usage.report()
        self.assertEqual(result["requests"],1)
        self.assertEqual(result["reported_input"],7)
        self.assertEqual(result["rows"][0]["limits"]["requests"]["remaining"],9)

    def test_catalog_calls_not_metered(self):
        p=smart.parse_provider("groq",{"models":["model"],"verified_until":str(dt.date.today())})
        response=MagicMock()
        response.headers={}
        response.read.return_value=b'{"data":[]}'
        with patch.object(smart.urllib.request,"build_opener") as build:
            build.return_value.open.return_value.__enter__.return_value=response
            smart.transport(p,"/models")
        self.assertEqual(usage.report()["requests"],0)

    def test_stream_usage_chunk(self):
        raw=io.BytesIO(b'data: {"choices":[{"delta":{"content":"ok"},"finish_reason":"stop"}]}\n\ndata: {"choices":[],"usage":{"prompt_tokens":7,"completion_tokens":3}}\n\ndata: [DONE]\n')
        report={}
        self.assertEqual(streaming.consume(raw,False,lambda _:None,report),"ok")
        self.assertEqual(report,{"prompt_tokens":7,"completion_tokens":3})

    def test_openrouter_official_balance_is_not_an_inference_attempt(self):
        response=MagicMock()
        response.read.return_value=b'{"data":{"free_model_daily_requests":{"limit":1000,"used":37,"remaining":963},"label":"never-store-this"}}'
        with patch.dict(os.environ,{"OPENROUTER_API_KEY":"fixture-key"}), patch.object(connections.urllib.request,"build_opener") as build:
            build.return_value.open.return_value.__enter__.return_value=response
            result=connections.refresh_openrouter_balance()
            self.assertEqual(result["remaining"],963)
            self.assertEqual(build.return_value.open.call_args.args[0].full_url,"https://openrouter.ai/api/v1/key")
        report=usage.report()
        self.assertEqual(report["requests"],0)
        self.assertEqual(report["balances"][0]["used"],37)
        self.assertNotIn("never-store-this",json.dumps(report))

    def test_cloudflare_analytics_snapshot_before_first_inference(self):
        account="a"*32
        smart.configure("cloudflare",[],str(dt.date.today()),auto_discover=True,account_id=account)
        response=MagicMock()
        response.read.return_value=b'{"data":{"viewer":{"accounts":[{"aiInferenceAdaptiveGroups":[{"sum":{"totalNeurons":123.5}}]}]}}}'
        with patch.dict(os.environ,{"CLOUDFLARE_API_TOKEN":"fixture-cf-key"}),patch.object(connections.urllib.request,"build_opener") as build:
            build.return_value.open.return_value.__enter__.return_value=response
            result=connections.refresh_cloudflare_balance()
            self.assertEqual(result["remaining"],9876.5)
            request=build.return_value.open.call_args.args[0]
            self.assertEqual(request.full_url,"https://api.cloudflare.com/client/v4/graphql")
            self.assertIn("totalNeurons",json.loads(request.data)["query"])
            report=usage.report()
            self.assertEqual(report["requests"],0)
            self.assertEqual(report["balances"][0]["unit"],"neurons")
            response.read.return_value=b'{"data":{"viewer":{"accounts":[{"aiInferenceAdaptiveGroups":[]}]}}}'
            with self.assertRaises(ValueError):
                connections.refresh_cloudflare_balance()
            self.assertEqual(usage.report()["balances"][0]["remaining"],9876.5)

    def test_icon_contains_multiple_valid_png_sizes(self):
        data=app_icon.ico()
        zero,kind,n=struct.unpack_from("<HHH",data)
        self.assertEqual((zero,kind,n),(0,1,6))
        for index in range(n):
            width,height,_,_,planes,bits,length,offset=struct.unpack_from("<BBBBHHII",data,6+index*16)
            self.assertEqual(data[offset:offset+8],b"\x89PNG\r\n\x1a\n")
            self.assertLessEqual(offset+length,len(data))
            size=struct.unpack_from(">I",data,offset+16)[0]
            self.assertEqual(size,width or 256)
