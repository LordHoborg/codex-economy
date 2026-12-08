import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import os
import history
from chat_queue import ChatQueue

class ChatQueueTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        env=patch.dict(os.environ,{"CODEX_ECONOMY_HOME":self.temp.name})
        env.start()
        self.addCleanup(env.stop)
        self.chat=history.create_chat("Queue")
        self.release=threading.Event()
        self.addCleanup(self.release.set)
        self.calls=[]
        class App:
            lock=threading.Lock()
        self.app=App()
        def dispatch(data):
            self.calls.append(data["task"])
            if data["task"]=="first":
                self.release.wait(5)
            if data["task"]=="fail":
                self.release.wait(5)
                raise ValueError("test failure")
            return {"model":"fixture"}
        self.app.dispatch=dispatch
        self.q=ChatQueue(self.app)
    def submit(self,n,task):
        return self.q.enqueue({"id":self.chat,"request_id":format(n,"032x"),"task":task,"mode":"free"})
    def wait(self,condition):
        for _ in range(500):
            if condition():return
            time.sleep(.01)
        self.fail("Queue did not reach expected state")
    def test_fifo_duplicate_cancel(self):
        self.submit(1,"first")
        self.wait(lambda:self.calls==["first"])
        self.submit(2,"second")
        self.submit(2,"second")
        self.submit(3,"cancelled")
        self.q.cancel(self.chat,format(3,"032x"))
        self.release.set()
        self.wait(lambda:not self.q.state(self.chat)["working"])
        self.assertEqual(self.calls,["first","second"])
        self.assertEqual(history.get_chat(self.chat)["messages"],[])
    def test_access_is_captured_at_submission(self):
        history.save_execution_scope(self.chat,{"kind":"local","target":"","root":self.temp.name,
                                                "write":True,"commands":[],"ask_commands":True})
        captured=[]
        original=self.app.dispatch
        def dispatch(data):
            captured.append(data["agent_access"])
            return original(data)
        self.app.dispatch=dispatch
        self.submit(1,"first")
        self.wait(lambda:self.calls==["first"])
        history.set_execution_access(self.chat,"read")
        self.submit(2,"second")
        self.assertEqual(self.q.state(self.chat)["jobs"][-1]["access"],"read")
        history.set_execution_access(self.chat,"workspace")
        self.release.set()
        self.wait(lambda:not self.q.state(self.chat)["working"])
        self.assertEqual(captured,["workspace","read"])

    def test_changed_grant_blocks_waiting_message(self):
        scope={"kind":"local","target":"","root":self.temp.name,
               "write":True,"commands":[],"ask_commands":True}
        history.save_execution_scope(self.chat,scope)
        self.submit(1,"first")
        self.wait(lambda:self.calls==["first"])
        self.submit(2,"second")
        history.save_execution_scope(self.chat,{**scope,"write":False})
        self.release.set()
        self.wait(lambda:self.q.state(self.chat)["paused"])
        self.assertEqual(self.calls,["first"])
        self.assertIn("scope",self.q.state(self.chat)["jobs"][-1]["error"])

    def test_failure_pauses_and_explicit_resume(self):
        self.submit(1,"fail")
        self.submit(2,"later")
        self.release.set()
        self.wait(lambda:self.q.state(self.chat)["paused"])
        self.assertEqual(self.calls,["fail"])
        with self.assertRaises(ValueError):self.q.resume(self.chat)
        self.q.cancel(self.chat,format(1,"032x"))
        self.q.resume(self.chat)
        self.wait(lambda:not self.q.state(self.chat)["working"])
        self.assertEqual(self.calls,["fail","later"])


    def test_idle_failure_does_not_trap_new_send(self):
        self.release.set()
        self.submit(1,"fail")
        self.wait(lambda:self.q.state(self.chat)["paused"])
        self.assertFalse(self.q.has_work_items())
        self.submit(2,"new instruction")
        self.wait(lambda:not self.q.state(self.chat)["working"])
        self.assertEqual(self.calls,["fail","new instruction"])
        self.assertFalse(self.q.state(self.chat)["paused"])
        self.assertEqual(self.q.state(self.chat)["jobs"],[])

    def test_uncertain_agent_requires_review_before_new_instruction(self):
        original=self.app.dispatch
        def dispatch(data):
            if data["task"]=="uncertain":
                self.calls.append("uncertain")
                return {"status":"uncertain","run_id":"fixture","steps":[]}
            return original(data)
        self.app.dispatch=dispatch
        self.submit(1,"uncertain")
        self.wait(lambda:self.q.state(self.chat)["paused"])
        with self.assertRaisesRegex(ValueError,"Review"):
            self.submit(2,"new instruction")
        self.assertEqual(self.calls,["uncertain"])
        self.q.enqueue({"id":self.chat,"request_id":format(2,"032x"),"task":"new instruction","mode":"free","acknowledge_failure":True})
        self.wait(lambda:not self.q.state(self.chat)["working"])
        self.assertEqual(self.calls,["uncertain","new instruction"])
