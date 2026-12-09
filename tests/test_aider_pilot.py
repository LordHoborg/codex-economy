import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

import aider_pilot as pilot

def send(url,key,body):
    request=urllib.request.Request(url+"/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
    with urllib.request.urlopen(request,timeout=10) as response:
        return json.load(response)

def body(content="Change answer to 2"):
    return {"model":pilot.MODEL,"messages":[{"role":"user","content":content}],
            "max_tokens":900,"stream":False}

class FakeRouter:
    mode="free";premium_left=0;public=False;last_model="fixture/local"
    def __init__(self):self.calls=[]
    def run(self,prompt,**kwargs):
        self.calls.append((prompt,kwargs))
        return "main.py\n"+chr(96)*3+"python\n<<<<<<< SEARCH\nanswer = 1\n=======\nanswer = 2\n>>>>>>> REPLACE\n"+chr(96)*3+"\n"

class PilotTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()/"project";self.root.mkdir()
        (self.root/"main.py").write_bytes(b"answer = 1\n")
        (self.root/".env").write_bytes(b"not for editor")
        (self.root/"other.py").write_bytes(b"unselected = True\n")

    def test_selected_snapshot_does_not_read_hidden_unselected_or_linked_files(self):
        root,files=pilot.source_snapshot(self.root,["main.py"])
        self.assertEqual(root,self.root)
        self.assertEqual(files,{"main.py":b"answer = 1\n"})
        for name in (".env","../outside.py","credentials.py","main.py/../other.py"):
            with self.assertRaises((ValueError,OSError)):pilot.source_snapshot(root,[name])
        try:os.link(root/"main.py",root/"link.py")
        except OSError:return
        with self.assertRaises(ValueError):pilot.source_snapshot(root,["link.py"])

    def test_gateway_authentication_request_budget_and_model_allowlist(self):
        calls=[]
        with pilot.Gateway(lambda prompt,limit:calls.append((prompt,limit)) or "ok") as gateway:
            for key,req,status in (("bad",body(),401),(gateway.key,{**body(),"model":"gpt-4o"},400),
                                   (gateway.key,{**body(),"stream":True},400)):
                with self.assertRaises(urllib.error.HTTPError) as err:send(gateway.url,key,req)
                self.assertEqual(err.exception.code,status)
            for _ in range(pilot.MAX_GATEWAY_CALLS):
                data=send(gateway.url,gateway.key,body())
                self.assertEqual(data["choices"][0]["message"]["content"],"ok")
            with self.assertRaises(urllib.error.HTTPError) as err:send(gateway.url,gateway.key,body())
            self.assertEqual(err.exception.code,429)
        self.assertEqual(len(calls),pilot.MAX_GATEWAY_CALLS)

    def test_gateway_stops_after_provider_failure_instead_of_amplifying_retries(self):
        calls=[]
        def unavailable(*args):
            calls.append(args);raise ValueError("provider unavailable")
        with pilot.Gateway(unavailable) as gateway:
            for status in (503,429,429):
                with self.assertRaises(urllib.error.HTTPError) as err:send(gateway.url,gateway.key,body())
                self.assertEqual(err.exception.code,status)
            self.assertTrue(gateway.failed)
        self.assertEqual(len(calls),1)

    def test_proposal_and_original_source_guard(self):
        router=FakeRouter()
        def fixture(args,cwd,env,**kwargs):
            self.assertFalse((cwd/".env").exists())
            self.assertFalse((cwd/"other.py").exists())
            self.assertNotIn("NVIDIA_API_KEY",env)
            self.assertNotIn("OPENROUTER_API_KEY",env)
            self.assertIn("--no-auto-test",args)
            self.assertIn("--no-suggest-shell-commands",args)
            send(env["OPENAI_API_BASE"],env["OPENAI_API_KEY"],body())
            (cwd/"main.py").write_bytes(b"answer = 2\n")
            return subprocess.CompletedProcess(args,0)
        with patch.dict(os.environ,{"NVIDIA_API_KEY":"fixture-key","OPENROUTER_API_KEY":"fixture-key"}):
            result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer to 2",
                                       executable=sys.executable,router=router,run_editor=fixture)
        self.assertEqual(result["status"],"proposal",result)
        self.assertEqual(result["changed_files"],["main.py"])
        self.assertEqual(result["editor_requests"],1)
        self.assertTrue(result["syntax_checked"])
        self.assertFalse(result["tests_executed"])
        self.assertEqual((self.root/"main.py").read_bytes(),b"answer = 1\n")
        self.assertEqual(diff,b"--- a/main.py\n+++ b/main.py\n@@ -1 +1 @@\n-answer = 1\n+answer = 2\n")
        def concurrent(args,cwd,env,**kwargs):
            proc=fixture(args,cwd,env,**kwargs)
            (self.root/"main.py").write_bytes(b"answer = 3\n")
            return proc
        with self.assertRaisesRegex(ValueError,"Original source changed"):
            pilot.run_pilot(self.root,["main.py"],"Change answer to 2",
                            executable=sys.executable,router=router,run_editor=concurrent)

    def test_no_model_response_is_not_a_successful_edit(self):
        def fixture(args,cwd,env,**kwargs):
            (cwd/"main.py").write_bytes(b"answer = 2\n")
            return subprocess.CompletedProcess(args,0)
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer to 2",
                                  executable=sys.executable,router=FakeRouter(),run_editor=fixture)
        self.assertEqual(result["status"],"blocked")
        self.assertEqual(diff,b"")
        self.assertEqual((self.root/"main.py").read_bytes(),b"answer = 1\n")

    @unittest.skipUnless(os.environ.get("ECONOMY_AIDER_REAL_TEST")=="1","optional real Aider integration")
    def test_real_aider_binary_applies_edit_to_snapshot_and_patch_is_applicable(self):
        exe=shutil.which("aider")
        self.assertIsNotNone(exe,"Install the pinned Aider dependency in the test environment")
        router=FakeRouter()
        result,diff=pilot.run_pilot(self.root,["main.py"],"Change answer to 2",
                                  executable=exe,router=router)
        self.assertEqual(result["status"],"proposal",result)
        self.assertEqual(result["changed_files"],["main.py"])
        self.assertEqual((self.root/"main.py").read_bytes(),b"answer = 1\n")
        self.assertTrue(router.calls)
        self.assertIn("answer = 1",router.calls[0][0])
        subprocess.run(["git","apply","--check","-"],input=diff,cwd=self.root,check=True)
        subprocess.run(["git","apply","-"],input=diff,cwd=self.root,check=True)
        subprocess.run([sys.executable,"-c","import main; assert main.answer == 2"],
                       cwd=self.root,check=True)
