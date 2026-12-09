"""Local serial chat queue. Pending payloads never enter model history before dispatch."""
import hashlib
import json
import re
import threading
import time

import history

class ChatQueue:
    def __init__(self, app):
        self.app=app
        self.lock=threading.Lock()
        self.jobs={}
        self.paused=set()
        self.last={}
        self.revisions={}
        self.worker=None
        self.closed=False

    def _changed(self,chat):
        self.revisions[chat]=self.revisions.get(chat,0)+1

    def _start(self):
        if not self.closed and self.worker is None:
            self.worker=threading.Thread(target=self._work,daemon=True)
            self.worker.start()

    def enqueue(self,data):
        chat,key=data.get("id"),data.get("request_id")
        if not isinstance(chat,str) or not isinstance(key,str) or not re.fullmatch(r"[a-f0-9]{32}",key):
            raise ValueError("Invalid conversation or request ID.")
        payload={k:data[k] for k in ("id","task","images","retry","mode","public","live_quota","context_mode","stream","agent_access","acknowledge_failure") if k in data}
        payload["action"]="chat"
        task=payload.get("task")
        if not isinstance(task,str) or not task.strip() or len(task)>80000:
            raise ValueError("Enter a nonempty message within 80,000 characters.")
        if payload.get("mode","free") not in ("free","smart","quality") or payload.get("context_mode","balanced") not in history.CONTEXT_MODES:
            raise ValueError("Invalid routing settings.")
        images=payload.get("images",[])
        if not isinstance(images,list) or len(images)>1 or any(not isinstance(i,str) or len(i)>1400000 for i in images):
            raise ValueError("Invalid image attachment.")
        digest=hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        # This is local data validation, not a model request.
        scope=history.get_chat(chat)
        execution,revision=history.execution_scope(chat)
        access=payload.get("agent_access",history.execution_access(chat))
        if access not in (("none","read","workspace","full") if execution else ("none",)) or (access=="full" and not execution.get("full_allowed")):
            raise ValueError("Invalid access level for this conversation.")
        payload["agent_access"]=access
        if execution and access!="none" and images:
            raise ValueError("Workspace execution currently accepts text only. Use a separate chat for image analysis.")
        if execution and access!="none" and payload.get("retry") is True:
            raise ValueError("Execution requests are never blindly replayed. Inspect the result and send a new instruction.")
        if execution and access!="none" and len(task)>12000:
            raise ValueError("Workspace agent messages are limited to 12,000 characters.")
        stamp=getattr(self.app,"_provider_stamp",lambda:None)()
        with self.lock:
            if self.closed:
                raise ValueError("Studio is closing.")
            if key in self.jobs:
                if self.jobs[key]["digest"]!=digest:
                    raise ValueError("Request ID was already used for a different message.")
                return {"accepted":True,"request_id":key}
            live=[j for j in self.jobs.values() if j["state"] in ("waiting","running","failed")]
            if len(live)>=20 or sum(j["chat"]==chat for j in live)>=10:
                raise ValueError("Queue full (10 per conversation, 20 total). Your message was not queued.")
            # A fresh explicit send is not a retry. If nothing else is waiting,
            # retire the old failure instead of trapping the new message in a paused queue.
            if chat in self.paused and not payload.get("retry") and not any(j["chat"]==chat and j["state"] in ("waiting","running") for j in live):
                failures=[j for j in live if j["chat"]==chat and j["state"]=="failed"]
                if any(j.get("review_required") for j in failures) and payload.get("acknowledge_failure") is not True:
                    raise ValueError("Review the previous execution result before sending a new instruction.")
                for j in failures:
                    j["state"]="dismissed"
                    j.pop("payload",None)
                self.paused.discard(chat)
            payload.pop("acknowledge_failure",None)
            if payload.get("retry") is True:
                if images or any(j["chat"]==chat and j["state"]=="running" for j in live):
                    raise ValueError("Wait for the current response before retrying.")
                if history.chat_page(chat)["pending"]!=task:
                    raise ValueError("The last saved message does not match this retry.")
                for j in live:
                    if j["chat"]==chat and j["state"]=="failed":
                        j["state"]="dismissed"
                        j.pop("payload",None)
                self.paused.discard(chat)
            self.jobs[key]={"id":key,"chat":chat,"digest":digest,"payload":payload,"state":"waiting","retry":payload.get("retry") is True,"created":time.monotonic(),"stamp":stamp,"scope":(scope["root"],scope["notes"],revision)}
            self._changed(chat)
            self._start()
            return {"accepted":True,"request_id":key}

    def _work(self):
        while True:
            with self.app.lock:
                with self.lock:
                    choices=[j for j in self.jobs.values() if j["state"]=="waiting" and j["chat"] not in self.paused]
                    if self.closed or not choices:
                        self.worker=None
                        return
                    job=next((j for j in choices if j["retry"]),choices[0])
                    job["state"]="running"
                    job["stop_event"]=threading.Event()
                    self._changed(job["chat"])
                try:
                    scope=history.get_chat(job["chat"])
                    _,revision=history.execution_scope(job["chat"])
                    if (scope["root"],scope["notes"],revision)!=job["scope"] or getattr(self.app,"_provider_stamp",lambda:None)()!=job["stamp"]:
                        raise ValueError("Project scope or provider policy changed since submission; review and send again.")
                    baseline=history.chat_page(job["chat"])["total"]
                    with self.lock:
                        job["baseline"]=baseline
                        self._changed(job["chat"])
                    result=self.app.dispatch({**job["payload"],"_stop_requested":job["stop_event"].is_set})
                    if result.get("status")=="stopped":
                        review=any(s.get("op") in ("write","patch","mkdir","command","request_command","terminal") for s in result.get("steps",[]))
                        outcome={"state":"failed" if review else "stopped","review_required":review,"error":"Stopped by user. Review completed operations before continuing." if review else "Stopped by user."}
                    elif result.get("status") in ("blocked","uncertain") and result.get("run_id"):
                        review=result["status"]=="uncertain" or any(s.get("op") in ("write","patch","mkdir","command","request_command","terminal") for s in result.get("steps",[]))
                        outcome={"state":"failed","review_required":review,"error":"Agent "+result["status"]+". Inspect the saved execution result (run "+result["run_id"]+"). Do not blindly replay this task."}
                    else:outcome={"state":"done","model":result.get("model","")}
                except Exception as exc:
                    outcome={"state":"failed","review_required":job["payload"].get("agent_access","none")!="none","error":str(exc)[:1600] if isinstance(exc,ValueError) else "Request failed; inspect local history before retrying."}
            with self.lock:
                job.update(outcome)
                stop_event=job.pop("stop_event",None)
                if job["state"]=="stopped" or (job["state"]=="done" and stop_event and stop_event.is_set()):
                    if any(j["chat"]==job["chat"] and j["state"]=="waiting" for j in self.jobs.values()):self.paused.add(job["chat"])
                    else:self.paused.discard(job["chat"])
                if job["state"]=="failed":
                    self.paused.add(job["chat"])
                    # Never retain image bytes after an attempt; retry requires reattachment.
                    job["payload"].pop("images",None)
                else:
                    job.pop("payload",None)
                self.last[job["chat"]]={"id":job["id"],**outcome}
                self._changed(job["chat"])
                terminal=[k for k,j in self.jobs.items() if j["state"] not in ("waiting","running","failed")]
                for k in terminal[:-256]:
                    self.jobs.pop(k,None)

    def state(self,chat):
        if not isinstance(chat,str):
            raise ValueError("Invalid conversation.")
        with self.lock:
            jobs=[]
            for j in self.jobs.values():
                if j["chat"]!=chat or j["state"] not in ("waiting","running","failed"):
                    continue
                p=j["payload"]
                jobs.append({"id":j["id"],"state":j["state"],"text":p["task"],"mode":p.get("mode","free"),
                             "images":len(p.get("images",[])),"access":p.get("agent_access","none"),"error":j.get("error",""),"review_required":j.get("review_required",False),"retry":j["retry"],"baseline":j.get("baseline"),"stopping":bool(j.get("stop_event") and j["stop_event"].is_set())})
            active=next((j for j in self.jobs.values() if j["state"]=="running"),None)
            return {"jobs":jobs,"paused":chat in self.paused,"revision":self.revisions.get(chat,0),
                    "last":self.last.get(chat),"active_chat":active["chat"] if active else "",
                    "working":any(j["state"]=="running" or (j["state"]=="waiting" and j["chat"] not in self.paused) for j in self.jobs.values())}

    def stop(self,chat,key):
        with self.lock:
            job=self.jobs.get(key)
            if not job or job["chat"]!=chat or job["state"]!="running":
                return {"requested":False}
            job["stop_event"].set()
            self.paused.add(chat)
            self._changed(chat)
            return {"requested":True}

    def cancel(self,chat,key):
        with self.lock:
            j=self.jobs.get(key)
            if not j or j["chat"]!=chat or j["state"] not in ("waiting","failed"):
                raise ValueError("Only waiting or failed messages can be removed.")
            j["state"]="dismissed"
            j.pop("payload",None)
            self._changed(chat)
            return {"removed":True}

    def resume(self,chat):
        with self.lock:
            if any(j["chat"]==chat and j["state"]=="running" for j in self.jobs.values()):
                raise ValueError("Wait for the active response to stop before resuming the queue.")
            if any(j["chat"]==chat and j["state"]=="failed" for j in self.jobs.values()):
                raise ValueError("Retry or dismiss the failed message before resuming the queue.")
            self.paused.discard(chat)
            self._changed(chat)
            self._start()
            return {"resumed":True}

    def close(self):
        with self.lock:
            self.closed=True
            for j in self.jobs.values():
                if j["state"]=="running":j["stop_event"].set()
                if j["state"]=="waiting":
                    j["state"]="dismissed"
                    j.pop("payload",None)
                    self._changed(j["chat"])

    def has_work_items(self):
        with self.lock:
            return any(j["state"] in ("waiting","running") for j in self.jobs.values())

    def has_pending(self):
        with self.lock:
            return any(j["state"] in ("waiting","running","failed") for j in self.jobs.values())
