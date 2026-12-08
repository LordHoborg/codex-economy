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
    def test_failure_pauses_and_explicit_resume(self):
        self.submit(1,"fail")
        self.submit(2,"later")
        self.wait(lambda:self.q.state(self.chat)["paused"])
        self.assertEqual(self.calls,["fail"])
        with self.assertRaises(ValueError):self.q.resume(self.chat)
        self.q.cancel(self.chat,format(1,"032x"))
        self.q.resume(self.chat)
        self.wait(lambda:not self.q.state(self.chat)["working"])
        self.assertEqual(self.calls,["fail","later"])
