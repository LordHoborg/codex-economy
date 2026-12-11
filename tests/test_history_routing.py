import datetime as dt
import io
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
import urllib.error
from unittest.mock import patch

import codex_reader
import history
import smart

class HistoryRoutingTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        env=patch.dict(os.environ,{"CODEX_ECONOMY_HOME":str(self.root/"state"),"CLOUDFLARE_API_TOKEN":"fixture-cf","GROQ_API_KEY":"fixture-groq"})
        env.start()
        self.addCleanup(env.stop)

    def test_native_pages_include_latest_and_older_in_order(self):
        def item(role,text):
            return {"item":{"type":"userMessage","content":[{"type":"text","text":text}]} if role=="user" else {"type":"agentMessage","text":text}}
        with patch.object(codex_reader,"Reader") as cls:
            reader=cls.return_value.__enter__.return_value
            reader.call.side_effect=[
                {"thread":{"id":"native","cwd":str(self.root),"name":"Original"}},
                {"data":[item("assistant","Latest answer"),item("user","Latest question")],"nextCursor":"older"},
                {"data":[item("assistant","Earlier answer"),item("user","Earlier question")],"nextCursor":None}]
            record=codex_reader.read_thread("native")
        self.assertEqual([m["text"] for m in record["messages"]],["Earlier question","Earlier answer","Latest question","Latest answer"])
        self.assertFalse(record["partial"])
        self.assertEqual(reader.call.call_args_list[-1].args[1]["cursor"],"older")

    def test_chat_display_pages_do_not_limit_to_model_context(self):
        identifier=history.store_import(history.make_record("Codex","native",str(self.root),
          [{"role":"user" if i%2==0 else "assistant","text":"Native "+str(i)} for i in range(145)]))
        for i in range(5):
            history.add_message(identifier,"user","Studio "+str(i))
        latest=history.chat_page(identifier)
        self.assertEqual(latest["total"],150)
        self.assertEqual(latest["before"],90)
        self.assertEqual(latest["items"][-1]["text"],"Studio 4")
        older=history.chat_page(identifier,latest["before"])
        self.assertEqual(older["items"][-1]["index"],89)
        earliest=history.chat_page(identifier,older["before"])
        self.assertEqual(earliest["items"][0]["text"],"Native 0")
        self.assertIsNone(earliest["before"])
        self.assertEqual(latest["native_count"],145)
        self.assertEqual(latest["studio_count"],5)

    def test_edited_title_does_not_repeat_and_original_is_preserved(self):
        original=history.store_import(history.make_record("Codex","native",str(self.root),
          [{"role":"user","text":"first"},{"role":"assistant","text":"answer"},{"role":"user","text":"latest"}],"Project"))
        first=history.fork_before(original,2)
        second=history.fork_before(first,0)
        self.assertEqual(history.get_chat(second)["title"],"Project (edited)")
        self.assertEqual(history.get_chat(original)["imported"][-1]["text"],"latest")

    def test_partial_local_mirror_cannot_erase_newer_official_tail(self):
        old=history.make_record("Codex","native",str(self.root),[{"role":"user","text":"Question"},{"role":"assistant","text":"Answer"},{"role":"user","text":"Latest"}])
        old["locator"]="official:codex"
        identifier=history.store_import(old)
        new=history.make_record("Codex","native",str(self.root),old["messages"][:2])
        new.update({"partial":True,"locator":str(self.root/"rollout.jsonl")})
        history.store_import(new)
        self.assertEqual(history.get_chat(identifier)["imported"][-1]["text"],"Latest")

    def test_cloudflare_paid_models_are_not_candidates(self):
        p=smart.parse_provider("cloudflare",{"account_id":"a"*32,"auto_discover":True,"verified_until":str(dt.date.today())})
        rows=[{"name":m,"task":{"name":"Text Generation"}} for m in ("@cf/zai-org/glm-5.3","@cf/zai-org/glm-4.7-flash","@cf/unknown/model")]
        with patch.object(smart,"transport",return_value={"result":rows}):
            models=smart.discover(p)
        self.assertEqual([c.model for c in models],["@cf/zai-org/glm-4.7-flash"])

    def test_cloudflare_model_403_does_not_lock_provider(self):
        p=smart.parse_provider("cloudflare",{"account_id":"a"*32,"auto_discover":True,"verified_until":str(dt.date.today())})
        err=urllib.error.HTTPError(p.url,403,"Forbidden",{},io.BytesIO(b'{"errors":[{"code":5035}]}'))
        exc=smart.http_failure(err,p,"/chat/completions")
        self.assertFalse(exc.provider_wide)
        self.assertIn("paid access",str(exc))
        health={}
        smart.record(health,smart.Candidate(p,"@cf/zai-org/glm-5.3"),False,0,exc.cooldown,exc.provider_wide,reason=str(exc))
        self.assertNotIn("provider:cloudflare",health)
        self.assertGreater(health["cloudflare/@cf/zai-org/glm-5.3"]["until"],time.time())

    def test_groq_long_task_skips_known_small_free_allowance(self):
        p=smart.parse_provider("groq",{"models":["openai/gpt-oss-20b"],"verified_until":str(dt.date.today())})
        cf=smart.parse_provider("cloudflare",{"account_id":"a"*32,"auto_discover":True,"verified_until":str(dt.date.today())})
        candidates=[smart.Candidate(p,"openai/gpt-oss-20b",131072),smart.Candidate(cf,"@cf/zai-org/glm-4.7-flash",131072)]
        task="سوال بلند فارسی "*1100
        with patch.object(smart.Router,"candidates",return_value=candidates),patch.object(smart,"complete",return_value="answer") as complete:
            self.assertEqual(smart.Router("free",0,True).run(task),"answer")
            self.assertEqual(complete.call_args.args[0].provider.name,"cloudflare")
            self.assertEqual(complete.call_args.args[1],task)

    def test_local_sync_preserves_studio_messages_and_original_file(self):
        path=self.root/"rollout.jsonl"
        rows=[{"type":"session_meta","payload":{"id":"fixture-local","cwd":str(self.root)}},
              {"type":"event_msg","payload":{"type":"user_message","message":"Original question"}},
              {"type":"event_msg","payload":{"type":"agent_message","message":"Original answer"}}]
        path.write_text("\n".join(json.dumps(x) for x in rows)+"\n",encoding="utf-8")
        identifier=history.store_import(history.parse_codex(path))
        history.add_message(identifier,"user","Studio question")
        history.add_message(identifier,"assistant","External answer","fixture/free")
        rows.extend([{"type":"event_msg","payload":{"type":"user_message","message":"New native question"}},
                     {"type":"event_msg","payload":{"type":"agent_message","message":"New native answer"}}])
        path.write_text("\n".join(json.dumps(x) for x in rows)+"\n",encoding="utf-8")
        original=path.read_bytes()
        with patch.object(codex_reader,"read_thread") as rpc, patch.object(history,"native_catalog",return_value=({},"fixture",0)):
            self.assertTrue(history.sync_local_native(identifier)["changed"])
            self.assertFalse(history.sync_local_native(identifier)["changed"])
            rpc.assert_not_called()
        c=history.get_chat(identifier)
        self.assertEqual(c["imported"][-1]["text"],"New native answer")
        self.assertEqual(c["messages"][-1]["text"],"External answer")
        self.assertEqual(path.read_bytes(),original)

    def test_local_sync_does_not_replace_divergent_native_history(self):
        path=self.root/"rollout.jsonl"
        rows=[{"type":"session_meta","payload":{"id":"fixture-local"}},
              {"type":"event_msg","payload":{"type":"user_message","message":"Original question"}}]
        path.write_text("\n".join(json.dumps(x) for x in rows)+"\n",encoding="utf-8")
        identifier=history.store_import(history.parse_codex(path))
        rows[-1]["payload"]["message"]="Different question"
        path.write_text("\n".join(json.dumps(x) for x in rows)+"\n",encoding="utf-8")
        with patch.object(history,"native_catalog",return_value=({},"fixture",0)):
            self.assertFalse(history.sync_local_native(identifier)["changed"])
        self.assertEqual(history.get_chat(identifier)["imported"][0]["text"],"Original question")

    def test_auto_sync_uses_official_codex_when_rollout_is_unavailable(self):
        native_id="f45564f2-4593-4f66-9c17-a06f2a0a9bd3"
        first={"role":"user","text":"Original question"}
        second={"role":"assistant","text":"Native answer"}
        def record(messages):
            return {**history.make_record("Codex",native_id,str(self.root),messages),"locator":"official:codex"}
        identifier=history.store_import(record([first]))
        history.add_message(identifier,"assistant","Studio's answer","fixture/free")
        with patch.object(history,"native_catalog",return_value=({},"fixture",0)), patch.object(
                codex_reader,"read_thread",return_value=record([first,second])) as rpc:
            result=history.sync_local_native(identifier)
            rpc.assert_called_once_with(native_id)
        self.assertTrue(result["official"])
        self.assertTrue(result["changed"])
        self.assertEqual(history.get_chat(identifier)["imported"][-1]["text"],"Native answer")
        self.assertEqual(history.get_chat(identifier)["messages"][-1]["text"],"Studio's answer")
