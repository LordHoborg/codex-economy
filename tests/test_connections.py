import datetime as dt
import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch, MagicMock

import connections
import economy
import smart
import streaming

class ConnectionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env=patch.dict(os.environ,{"CODEX_ECONOMY_HOME":self.temp.name})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_discovery_only_is_not_inference(self):
        with patch.dict(os.environ,{"OPENROUTER_API_KEY":"fixture-key"}):
            smart.configure("openrouter",[],access="discovery")
            p=smart.providers()[0]
            self.assertFalse(p.enabled())
            self.assertEqual(smart.discover(p),[])
            c=smart.Candidate(p,"test:free")
            with patch.object(smart,"transport") as send:
                with self.assertRaises(smart.Unavailable):
                    smart.complete(c,"task",100)
                with self.assertRaises(smart.Unavailable):
                    streaming.stream_complete(c,"task",100,lambda _:None)
                send.assert_not_called()
            with patch.object(economy,"request_json") as send:
                with self.assertRaises(ValueError):
                    economy.ask("test","openrouter/free",True)
                send.assert_not_called()

    def test_direct_before_openrouter_and_fallback(self):
        with patch.dict(os.environ,{"OPENROUTER_API_KEY":"fixture-key","GROQ_API_KEY":"fixture-key"}):
            p=smart.parse_provider("openrouter",{})
            d=smart.parse_provider("groq",{"models":["direct"],"verified_until":str(dt.date.today())})
            self.assertEqual(p.access,"fallback")
            c1=smart.Candidate(p,"test:free")
            c2=smart.Candidate(d,"direct")
            r=smart.Router("free",0,True)
            with patch.object(r,"candidates",return_value=[c1,c2]),patch.object(smart,"score",side_effect=lambda c,*_:100 if c.provider.name=="openrouter" else 0),patch.object(smart,"complete",side_effect=[smart.Unavailable("Rate limit",300,True),"ok"]) as call:
                self.assertEqual(r.run("Task"),"ok")
                self.assertEqual([x.args[0].provider.name for x in call.call_args_list],["groq","openrouter"])

    def test_cloudflare_account_and_catalog(self):
        with patch.dict(os.environ,{"CLOUDFLARE_API_TOKEN":"fixture-key"}):
            p=smart.parse_provider("cloudflare",{"account_id":"a"*32,"auto_discover":True,"verified_until":str(dt.date.today())})
            self.assertEqual(p.url,"https://api.cloudflare.com/client/v4/accounts/"+"a"*32+"/ai/v1")
            with patch.object(smart,"transport",return_value={"success":True,"result":[
                {"name":"@cf/zai-org/glm-4.7-flash","task":{"name":"Text Generation"}},
                {"name":"@cf/test/embed","task":{"name":"Text Embeddings"}},
                {"name":"external/paid","task":{"name":"Text Generation"}},
                {"name":"@cf/test/unknown"}]}):
                self.assertEqual([c.model for c in smart.discover(p)],["@cf/zai-org/glm-4.7-flash"])
            with self.assertRaises(ValueError):
                smart.parse_provider("cloudflare",{"account_id":"not-an-id","auto_discover":True})

    def test_public_catalog_never_generates_or_enables(self):
        zero={"prompt":"0","completion":"0"}
        with patch.object(economy,"request_json",return_value={"data":[
            {"id":"a:free","pricing":zero},{"id":"paid","pricing":zero}]} ) as send:
            r=connections.catalog()
            self.assertEqual([m["id"] for m in r["models"]],["a:free"])
            self.assertEqual(send.call_args.args,("/models",))
            self.assertFalse(smart.config_path().exists())

    def test_pkce_uses_single_use_code_without_logging_key(self):
        auth=connections.OpenRouterAuthorization()
        url=auth.begin()
        self.assertIn("code_challenge_method=S256",url)
        self.assertNotIn(auth.verifier,url)
        response=MagicMock()
        response.__enter__.return_value.read.return_value=b'{"key":"fixture-key"}'
        with patch.object(connections.urllib.request,"build_opener") as opener:
            opener.return_value.open.return_value=response
            with patch.object(connections,"save_key") as save:
                self.assertEqual(auth.exchange("fixture-code"),{"connected":True})
                save.assert_called_once_with("openrouter","fixture-key",False)
                request=opener.return_value.open.call_args.args[0]
                self.assertEqual(request.full_url,"https://openrouter.ai/api/v1/auth/keys")
                self.assertEqual(json.loads(request.data)["code"],"fixture-code")
                with self.assertRaises(ValueError):
                    auth.exchange("fixture-code")

    def test_no_plaintext_vault_fallback(self):
        with patch.object(connections,"vault",return_value=None):
            with self.assertRaises(ValueError):
                connections.save_key("groq","fixture-key",remember=True)
            self.assertFalse(smart.config_path().exists())

if __name__=="__main__":
    unittest.main()
