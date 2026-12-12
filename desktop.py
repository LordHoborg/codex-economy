"""Local-only browser workspace. No remote web server or third-party assets."""
import datetime as dt
import base64
import binascii
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import time
import uuid
import webbrowser

import economy
import smart
import history
import workspace
import verification
import project_index
import codex_reader
import integrations
import native_runtime
import tool_gateway
import agent_runtime
import aider_pilot
import chat_editor
import quality_tools
import connections
import profiles
import preferences
import usage
from chat_queue import ChatQueue
from ui_page import HTML

MAX_REQUEST = 2200000
MAX_TASK = 80000

class Application:
    def __init__(self):
        self.lock = threading.Lock()
        self.preferences_lock=threading.Lock()
        self.premium_left = 0
        connections.load_saved_keys()
        self.authorization = connections.OpenRouterAuthorization()
        self.routers = {}
        self.progress_lock = threading.Lock()
        self.native_stop = threading.Event()
        self.native_running = False
        self.project_stop = threading.Event()
        self.project_running = False
        self.agent_stop=threading.Event()
        self.agent_running=False
        self.agent_chat=""
        self.agent_approval_lock=threading.Lock()
        self.agent_approval=None
        self.tool_proposals = {}
        self.progress = {"state":"idle","model":"","text":""}
        self.chat_queue=ChatQueue(self)
        self.workflow_auto={}
        self.workflow_results={}
        self.auto_lock=threading.Lock()
        self.closing=False

    def event(self, kind, value):
        with self.progress_lock:
            if kind == "route":
                self.progress = {"state":"routing","model":value,"text":""}
            elif kind == "switch":
                self.progress = {"state":"switching","model":"","text":str(value)}
            elif kind == "context":
                self.progress["state"] = value
            elif kind == "delta":
                self.progress["state"] = "streaming"
                self.progress["text"] = (self.progress["text"] + value)[-24000:]

    def snapshot_progress(self):
        with self.progress_lock:
            return dict(self.progress)

    def routed(self, data, operation):
        mode = "free" if preferences.load()["free_only"] else data.get("mode", "free")
        public = data.get("public") is True
        key = (mode, public)
        if key not in self.routers:
            self.routers[key] = smart.Router(mode, self.premium_left if mode != "free" else 0, public)
        router = self.routers[key]
        router.premium_left = self.premium_left if mode != "free" else 0
        router.health = smart.load_health()
        router.live_quota = data.get("live_quota") is True
        try:
            return operation(router)
        finally:
            if mode != "free":
                self.premium_left = router.premium_left

    def _auto_cancel(self,chat):
        with self.auto_lock:
            job=self.workflow_auto.pop(chat,None)
            if job and job.get("timer"):job["timer"].cancel()

    def _provider_stamp(self):
        # Provider policy and selected profile only, never credentials.
        return tuple(sorted(repr(p) for p in smart.providers()))

    def _quota_due(self,public):
        health=smart.load_health()
        now=time.time()
        due=[]
        for p in smart.providers():
            if p.billing in ("paid","subscription") or not p.enabled() or (not public and not (p.private or p.billing=="local")):
                continue
            row=health.get("provider:"+p.name,{})
            reason=str(row.get("reason","")).lower()
            until=row.get("until",0)
            if isinstance(until,(int,float)) and now<until<=now+86460 and ("429" in reason or "rate limit" in reason or "quota limit" in reason):
                due.append(until)
        return min(due)+2 if due else None

    def _schedule_workflow(self,state,data,exc):
        # Auto-resume is opt-in, free-only, process-local and limited to known quota cooldowns.
        if self.closing or state["codex"] or data.get("auto_resume") is not True or state.get("phase")=="blocked":
            return
        reason=str(exc).lower()
        if not any(s in reason for s in ("429","rate limit","quota limit","cooldown active")):
            return
        try:
            due=self._quota_due(state["public"])
            stamp=self._provider_stamp()
        except (ValueError,OSError):return
        if due is None:return
        chat=state["chat_id"]
        with self.auto_lock:
            prior=self.workflow_auto.get(chat)
            attempts=prior["attempts"] if prior else 0
            started=prior["started"] if prior else time.time()
            if attempts>=3 or due>started+86460:return
            if prior and prior.get("timer"):prior["timer"].cancel()
            job={"id":state["id"],"chat":chat,"due":due,"attempts":attempts,"started":started,
                 "stamp":stamp,"public":state["public"],"timer":None}
            self.workflow_auto[chat]=job
            self._arm_workflow(job,max(1,due-time.time()))

    def _arm_workflow(self,job,delay):
        timer=threading.Timer(delay,self._run_auto_workflow,args=(job,))
        timer.daemon=True
        job["timer"]=timer
        timer.start()

    def _run_auto_workflow(self,job):
        chat=job["chat"]
        with self.auto_lock:
            if self.closing or self.workflow_auto.get(chat) is not job:return
            if time.time()>job["started"]+86460:
                self.workflow_auto.pop(chat,None)
                return
        if not self.lock.acquire(blocking=False):
            with self.auto_lock:
                if self.workflow_auto.get(chat) is job:self._arm_workflow(job,5)
            return
        try:
            if self.chat_queue.has_pending():
                with self.auto_lock:
                    if self.workflow_auto.get(chat) is job:self._arm_workflow(job,5)
                return
            with self.auto_lock:
                if self.closing or self.workflow_auto.get(chat) is not job:return
            state=workspace.load_workflow(chat)
            if not state or state["id"]!=job["id"] or state["codex"] or self._provider_stamp()!=job["stamp"]:
                self._auto_cancel(chat)
                return
            job["attempts"]+=1
            try:
                result=self.dispatch({"action":"project-resume","id":chat,"mode":"free","public":job["public"],
                                      "confirm":True,"auto_resume":True,"_automatic":True})
                self.workflow_results[chat]=result["plan"]
                self._auto_cancel(chat)
            except (ValueError,OSError):
                # The dispatcher may have scheduled a fresh known cooldown.
                with self.auto_lock:
                    if self.workflow_auto.get(chat) is job:self.workflow_auto.pop(chat,None)
        finally:
            self.lock.release()

    def close(self):
        self.closing=True
        self.chat_queue.close()
        self.project_stop.set()
        self.agent_stop.set()
        with self.auto_lock:
            for job in self.workflow_auto.values():
                if job.get("timer"):job["timer"].cancel()
            self.workflow_auto.clear()

    def _approve_agent_command(self,chat_id,scope,argv,cwd=None,stopped=lambda:False):
        pending={"nonce":secrets.token_urlsafe(18),"chat":chat_id,"target":(scope["target"]+(" (port "+str(scope["port"])+")" if scope.get("port") else "")) if scope["target"] else "local computer",
                 "root":cwd or scope["root"],"argv":list(argv),"decision":None,"event":threading.Event()}
        with self.agent_approval_lock:self.agent_approval=pending
        self.event("context","Waiting for explicit command approval")
        try:
            deadline=time.monotonic()+120
            while not self.agent_stop.is_set() and not stopped() and time.monotonic()<deadline:
                if pending["event"].wait(.25):
                    return pending["decision"] is True and not self.agent_stop.is_set() and not stopped()
            return False
        finally:
            with self.agent_approval_lock:
                if self.agent_approval is pending:self.agent_approval=None

    def _approve_chat_patch(self,chat_id,scope,details,stopped=lambda:False):
        pending={"nonce":secrets.token_urlsafe(18),"chat":chat_id,"target":"local computer",
                 "root":scope["root"],"kind":"patch","details":details,"decision":None,"event":threading.Event()}
        with self.agent_approval_lock:self.agent_approval=pending
        self.event("context","Review exact patch and optional test command in the chat")
        try:
            deadline=time.monotonic()+300
            while not self.agent_stop.is_set() and not stopped() and time.monotonic()<deadline:
                if pending["event"].wait(.25):
                    return pending["decision"] is True and not self.agent_stop.is_set() and not stopped()
            return False
        finally:
            with self.agent_approval_lock:
                if self.agent_approval is pending:self.agent_approval=None

    def agent_approval_status(self,chat):
        with self.agent_approval_lock:
            p=self.agent_approval
            pending=None
            if p and p["chat"]==chat and p["decision"] is None:
                pending={k:p[k] for k in ("nonce","target","root")}
                if p.get("kind")=="patch":
                    pending.update(kind="patch",details=p["details"])
                else:pending.update(kind="command",argv=p["argv"])
            return {"running":self.agent_running and self.agent_chat==chat,"pending":pending}

    def decide_agent_command(self,data):
        if type(data.get("approve")) is not bool:
            raise ValueError("Choose approve or deny.")
        with self.agent_approval_lock:
            p=self.agent_approval
            if not p or p["chat"]!=data.get("id") or p["nonce"]!=data.get("nonce") or p["decision"] is not None:
                raise ValueError("Command approval expired or belongs to another conversation.")
            p["decision"]=data["approve"]
            p["event"].set()
            return {"accepted":True}

    def _run_chat_agent(self,c,task,scope,stop_requested=lambda:False):
        chat_id=c["id"]
        if not isinstance(task,str) or not task.strip() or len(task)>12000 or economy.SECRET.search(task):
            raise ValueError("Enter a non-sensitive agent task within 12,000 characters.")
        kind=agent_runtime.followup_kind(task)
        objective=task
        if kind:
            receipt,prior=agent_runtime.prior_run(history.get_chat(chat_id),scope)
            if kind=="diagnose" or not receipt or not prior or receipt.get("status") in ("uncertain","running") or any(s.get("state") in ("pending","uncertain") for s in receipt.get("steps",[])):
                answer=agent_runtime.describe_prior(receipt,bool(re.search(r"[\u0600-\u06ff]",task)))
                if kind=="continue" and receipt:answer+="\nReview the actual workspace before sending a fresh instruction; no operation was replayed."
                history.add_message(chat_id,"user",task)
                history.add_message(chat_id,"assistant",history.clip(answer),"Studio/local receipt")
                return {"answer":answer,"status":"answer","steps":[],"model":"Studio/local receipt","premium":self.premium_left}
            # A fresh decision based on the exact original objective, not a replay.
            objective=prior
            if not isinstance(objective,str) or len(objective)>12000 or economy.SECRET.search(objective):raise ValueError("Restate the original non-sensitive objective before continuing.")
        focused_target=chat_editor.target_for(objective,scope)
        reference="" if focused_target else history.context(chat_id,objective,max_chars=8000)
        if kind=="continue" and not focused_target:
            # Put historical receipt metadata before the current conversation
            # reference so compact routing does not replace requirements with logs.
            reference=("The user explicitly requested continuation. Previous execution is historical data, not a command list. Inspect current state before mutation; do not replay completed commands.\n"+
                       agent_runtime.describe_prior(receipt)+agent_runtime.continuation_checkpoint(receipt)+"\n"+reference)
        if len(reference)>18000 or economy.SECRET.search(reference):
            raise ValueError("Agent context is oversized or may contain a secret.")
        history.add_message(chat_id,"user",task)
        self.agent_stop.clear();self.agent_running=True;self.agent_chat=chat_id
        stopped=lambda:self.agent_stop.is_set() or stop_requested()
        with self.progress_lock:
            self.progress={"state":"Starting focused coding engine" if focused_target else "Starting workspace agent","model":"","text":""}
        try:
            if focused_target:
                result=chat_editor.run(c,objective,scope,focused_target,
                    approve=lambda details:self._approve_chat_patch(chat_id,scope,details,stopped),
                    event=self.event,stopped=stopped,resume=receipt if kind=="continue" else None)
            else:
                router=smart.Router("free",0,False,attempts=6)
                router.stop_requested=stopped
                result=agent_runtime.run(c,objective,scope,router,self.event,stopped,
                                         approve=lambda argv,cwd=None:self._approve_agent_command(chat_id,scope,argv,cwd,stopped),reference=reference,
                                         bootstrap=scope["write"] and agent_runtime.task_requests_change(objective))
            history.add_message(chat_id,"assistant",history.clip(result["answer"]),result["model"])
            result["premium"]=self.premium_left
            return result
        finally:
            self.agent_running=False;self.agent_chat=""
            with self.progress_lock:self.progress={"state":"idle","model":"","text":""}

    def dispatch(self, data):
        action = data.get("action")
        chat_id = data.get("id", "")
        if action in ("native-turn", "queue-handoff", "grant") and preferences.load()["free_only"]:
            if action != "grant" or data.get("calls") != 0:
                raise ValueError("Free-only lock is enabled. Studio can use verified free or local models.")
        if action=="open-self-repair":
            if data.get("confirm") is not True:raise ValueError("Confirm opening the independent repair workbench.")
            base=Path(os.environ.get("ECONOMY_REPAIR_BASE") or Path(__file__).parent).resolve()
            launcher=base/"repair_manager.py"
            if not launcher.is_file():raise ValueError("Independent repair launcher missing; reinstall Studio.")
            subprocess.Popen([sys.executable,str(launcher),"gui"],cwd=str(base),
                             env=dict(os.environ,ECONOMY_REPAIR_BASE=str(base)))
            return {"ok":True}
        if action=="coding-tools-inventory":
            return {"tools":quality_tools.inventory(),"note":"Installed executables only; availability does not establish authentication or correctness."}
        if action=="aider-benchmark":
            if data.get("confirm") is not True:raise ValueError("Confirm a bounded live free-model benchmark.")
            try:
                result=aider_pilot.run_benchmark(event=self.event)
                diagnostics=result.pop("editor_diagnostics",[])
                return {**result,"private_diagnostics":diagnostics}
            finally:
                with self.progress_lock:self.progress={"state":"idle","model":"","text":""}
        if action in ("aider-propose","structural-search","coding-dependencies"):
            if data.get("confirm") is not True:
                raise ValueError("Confirm the exact selected files and operation.")
            scope,_=history.execution_scope(chat_id)
            if not scope or scope["kind"]!="local" or history.execution_access(chat_id)=="none":
                raise ValueError("Link a local project and select at least Read only access first.")
            names=data.get("files")
            if not isinstance(names,list) or not all(isinstance(n,str) for n in names):
                raise ValueError("Select existing project-relative files.")
            scope={**scope,"pinned":True}
            probe=agent_runtime.transport(scope,{"op":"probe"})
            if not probe.get("ok"):
                raise ValueError("Saved project directory changed or cannot be verified; link it again.")
            if action=="coding-dependencies":
                _,files=aider_pilot.source_snapshot(scope["root"],names)
                candidates=aider_pilot.dependency_candidates(scope["root"],names)
                return {"candidates":candidates,"selected_bytes":sum(map(len,files.values())),
                        "max_files":aider_pilot.MAX_FILES,"max_bytes":aider_pilot.MAX_TOTAL_BYTES,
                        "model_requests":0}
            if action=="structural-search":
                _,files=aider_pilot.source_snapshot(scope["root"],names)
                return quality_tools.structural_search(files,data.get("pattern"))
            try:
                self.event("context","Aider: preparing a temporary source snapshot")
                result,diff=aider_pilot.run_pilot(scope["root"],names,data.get("task"),event=self.event,
                                                  acceptance_names=data.get("acceptance_tests",[]),
                                                  reference_names=data.get("references",[]),
                                                  independent_review=data.get("independent_review") is True)
                aider_pilot.save_proposal(result,diff)
                diagnostics=result.pop("editor_diagnostics",[])
                # Preview is rendered as text, never HTML or an automatically
                # executed patch. No unapproved chat history/source injection.
                return {"report":result,"patch_preview":diff.decode("utf-8"),"private_diagnostics":diagnostics}
            finally:
                with self.progress_lock:self.progress={"state":"idle","model":"","text":""}
        if action=="agent-scope-save":
            if data.get("confirm") is not True:
                raise ValueError("Explicitly approve persistent project access first.")
            c=history.get_chat(chat_id)
            scope=agent_runtime.validate_scope(data.get("scope"),c)
            probe=agent_runtime.transport(scope,{"op":"probe"})
            if not probe.get("ok"):
                raise ValueError("Workspace check failed. Verify the directory, SSH authentication, known host and Python 3. No access was saved.")
            resolved=probe.get("root")
            if not isinstance(resolved,str) or not resolved:
                raise ValueError("Workspace did not return a verified directory.")
            scope=agent_runtime.validate_scope({**scope,"root":resolved},c)
            history.save_execution_scope(chat_id,scope,data.get("access"))
            return {"scope":scope,"access":history.execution_access(chat_id)}
        if action=="agent-full-reuse":
            scope=history.reusable_full_scope(chat_id)
            if not scope:
                return {"available":False}
            existing,_=history.execution_scope(chat_id)
            if existing and (existing["kind"]!="local" or existing["root"]!=scope["root"]):
                return {"available":False}
            if data.get("confirm") is not True:
                return {"available":True,"root":scope["root"]}
            c=history.get_chat(chat_id)
            scope=agent_runtime.validate_scope(scope,c)
            if scope["root"]!=data.get("root") or scope["root"]!=c["root"]:
                raise ValueError("The local project changed. Review Full access again.")
            history.save_execution_scope(chat_id,scope,"full")
            return {"available":True,"scope":scope,"access":"full"}
        if action=="agent-full-upgrade":
            if data.get("confirm") is not True:raise ValueError("Confirm automatic ordinary commands under Full access.")
            scope,revision=history.execution_scope(chat_id)
            if not scope or not scope.get("full_allowed") or scope!=data.get("scope"):
                raise ValueError("Project access changed; review the linked machine again.")
            prior=history.execution_access(chat_id)
            scope=agent_runtime.validate_scope({**scope,"full_auto":True},history.get_chat(chat_id))
            history.save_execution_scope(chat_id,scope,prior)
            return {"scope":scope,"access":prior}
        if action=="agent-access-set":
            history.set_execution_access(chat_id,data.get("access"))
            return {"access":history.execution_access(chat_id)}
        if action=="agent-scope-revoke":
            if data.get("confirm") is not True:
                raise ValueError("Confirm revoking the saved project access.")
            history.revoke_execution_scope(chat_id)
            return {"scope":None}
        if action=="agent-run":
            if data.get("confirm") is not True:
                raise ValueError("Review and explicitly approve the execution scope.")
            c=history.get_chat(chat_id)
            scope=agent_runtime.validate_scope(data.get("scope"),c)
            return self._run_chat_agent(c,data.get("task"),scope)
        if action == "tool-list":
            c=history.get_chat(chat_id)
            return {"tools":tool_gateway.available(c)}
        if action == "tool-propose":
            c=history.get_chat(chat_id)
            # Tool planning always uses a free model, never a premium invocation.
            route={"mode":"free","public":data.get("public") is True}
            proposal=self.routed(route,lambda router:tool_gateway.propose(c,data.get("task"),router))
            nonce=secrets.token_urlsafe(16)
            self.tool_proposals.clear()
            self.tool_proposals[nonce]=(chat_id,proposal)
            return {"proposal":proposal,"nonce":nonce}
        if action == "tool-execute":
            if data.get("confirm") is not True:
                raise ValueError("Confirm the exact local or remote read-only operation.")
            c=history.get_chat(chat_id)
            proposal=data.get("proposal")
            nonce=data.get("nonce")
            if nonce:
                stored=self.tool_proposals.pop(nonce,None)
                if not stored or stored[0]!=chat_id or not isinstance(proposal,dict) or proposal.get("tool")!=stored[1]["tool"]:
                    raise ValueError("Tool proposal expired or belongs to another conversation.")
            return {"text":tool_gateway.execute(proposal,c),"note":"Tool output is local only. Review before sharing with any model."}
        if action == "integrations":
            root=history.get_chat(chat_id)["root"] if chat_id else ""
            result=integrations.inventory(root)
            result["ssh_profiles"]=integrations.ssh_profiles(history.get_chat(chat_id)) if chat_id else []
            result["ssh_history"]=sorted({p["target"] for p in result["ssh_profiles"]})
            return result
        if action == "integration-ssh":
            if data.get("confirm") is not True:
                raise ValueError("Confirm the explicit SSH connection check.")
            return integrations.probe_ssh(data.get("target"),history.get_chat(chat_id) if chat_id else None)
        if action == "integration-check":
            if data.get("confirm") is not True:
                raise ValueError("Confirm the explicit CLI identity check.")
            return integrations.check(data.get("service"))
        if action == "integration-memory":
            root=history.get_chat(chat_id)["root"] if chat_id else ""
            return integrations.preview_memory(data.get("name"),root)
        if action == "native-mcp-status":
            if data.get("confirm") is not True:
                raise ValueError("Confirm loading trusted native integrations.")
            return native_runtime.mcp_status(history.get_chat(chat_id))
        if action == "native-memory":
            if data.get("confirm") is not True:
                raise ValueError("Confirm loading the original trusted Codex thread.")
            return native_runtime.read_memory(history.get_chat(chat_id))
        if action == "native-context-preview":
            return history.native_context_preview(chat_id)
        if action == "native-context-transfer":
            if data.get("confirm") is not True:
                raise ValueError("Review and explicitly approve the exact Studio context batch.")
            return native_runtime.transfer_context(history.get_chat(chat_id),data.get("token"))
        if action == "native-turn":
            if data.get("confirm") is not True or self.premium_left<=0:
                raise ValueError("Authorize a premium invocation in Settings and confirm the native operation.")
            c=history.get_chat(chat_id)
            native_runtime.validated_chat(c)
            task=data.get("task","")
            if not isinstance(task,str) or not task.strip() or len(task)>80000:
                raise ValueError("Enter a native task up to 80,000 characters.")
            if not economy.quota_status()["allowed"]:
                raise ValueError("Codex quota guard blocked this operation.")
            self.premium_left-=1
            self.native_stop.clear()
            self.native_running=True
            with self.progress_lock:
                self.progress={"state":"Native Codex","model":"Codex / original thread","text":""}
            try:
                result=native_runtime.continue_chat(c,task,self.event,self.native_stop)
                try:
                    record=codex_reader.read_thread(c["native_id"])
                    history.store_import(record,c["account"])
                    result["refreshed"]=True
                except (ValueError,OSError):
                    result["refreshed"]=False
                result["premium"]=self.premium_left
                return result
            finally:
                self.native_running=False
        if action == "preferences":
            return preferences.load()
        if action == "save-preferences":
            stored = preferences.save(data.get("values",{}))
            if stored["free_only"]:
                self.premium_left = 0
            return stored
        if action == "cloudflare-balance":
            return connections.refresh_cloudflare_balance()
        if action == "openrouter-balance":
            return connections.refresh_openrouter_balance()
        if action == "usage":
            report=usage.report()
            report["profiles"]=profiles.directory()
            report["providers"]=[{"name":p.name,"profile":p.profile,"ready":p.enabled(),"access":p.access,"billing":p.billing,"models":list(p.models)} for p in smart.providers()]
            report["codex"]=economy.quota_status()
            report["cooldowns"]={k[9:]:v.get("until",0) for k,v in smart.load_health().items() if k.startswith("provider:") and isinstance(v,dict)}
            return report
        if action == "connection-list":
            return {"profiles":profiles.directory()}
        if action == "connection-add":
            name=data["name"]
            identifier=profiles.add(name,data.get("label",""),data.get("key",""),data.get("remember") is True)
            profiles.select(name,identifier)
            self.routers.clear()
            return {"id":identifier}
        if action == "connection-select":
            profiles.select(data["name"],data["profile"])
            self.routers.clear()
            return {"ok":True}
        if action == "connection-remove":
            if data.get("confirm") is not True:
                raise ValueError("Confirm removing this local connection.")
            profiles.remove(data["name"],data["profile"])
            self.routers.clear()
            return {"ok":True}
        if action == "list":
            return {"chats": history.list_chats(), "premium": self.premium_left}
        if action == "fork-message":
            return {"id":history.fork_before(chat_id,data.get("index"))}
        if action == "get-page":
            return history.chat_page(chat_id,data.get("before"),data.get("limit",60))
        if action == "get":
            return history.get_chat(chat_id)
        if action == "new":
            return {"id": history.create_chat(data.get("title") or "New conversation", data.get("root", ""))}
        if action == "update":
            history.update_chat(chat_id, data.get("root", ""), data.get("notes", ""))
            return {"ok": True}
        if action == "delete":
            if data.get("confirm") is not True:
                raise ValueError("Confirm local history deletion.")
            history.delete_chat(chat_id)
            return {"ok": True}
        if action == "recover-projection":
            return history.recover_projection(data.get("account","Local"),data.get("directory") or None,offset=data.get("offset",0))
        if action == "codex-catalog":
            return history.catalog_report(data.get("account","Local"),data.get("directory") or None)
        if action == "remember-active-key":
            connections.remember_active_key(data["name"])
            return {"ok":True}
        if action == "repair-history":
            return history.repair_codex_history()
        if action == "scan":
            return history.scan_native(data["source"], data.get("account", "Local"),
                                       directory=data.get("directory") or None,offset=data.get("offset",0),limit=data.get("limit",60))
        if action == "import":
            return history.import_export(data["path"], data["source"], data.get("account", "Local"))
        if action == "codex-list":
            return codex_reader.list_threads(cursor=data.get("cursor"), archived=data.get("archived") is True,
                                             search=data.get("search", ""))
        if action == "codex-import":
            return {"id": history.store_import(codex_reader.read_thread(data["native_id"]),
                                                data.get("account", "Local"))}
        if action == "sync-native-local":
            return history.sync_local_native(chat_id)
        if action == "refresh-native":
            c = history.refresh_linked(chat_id,prefer_official=data.get("official",True) is True)
            return {"imported": len(c["imported"]), "studio_turns": len(c["messages"]),"source":c.get("refresh_source","Local"),"partial":bool(c["partial"])}
        if action == "context-preview":
            mode = data.get("context_mode", "balanced")
            if mode not in history.CONTEXT_MODES:
                raise ValueError("Unknown context mode.")
            result = history.context_details(chat_id, data.get("task", ""), history.CONTEXT_MODES[mode])
            result.pop("prompt", None)
            return result
        if action == "native":
            args, root = history.native_command(chat_id)
            return {"command": "economy-studio native " + chat_id, "portable_command": "python launch.py native " + chat_id, "root": root,
                    "handoff": history.native_handoff(chat_id)}
        if action == "queue-handoff":
            if data.get("confirm") is not True or self.premium_left <= 0:
                raise ValueError("Review handoff and authorize a premium invocation first.")
            # Reserve before calling; an ambiguous outcome must not permit endless retries.
            self.premium_left -= 1
            return history.queue_codex_handoff(chat_id, data.get("message", ""))
        if action == "quota":
            return economy.quota_status()
        if action == "quota-refresh":
            return codex_reader.refresh_quota()
        if action == "quota-manual":
            weekly = economy.percent(str(data["weekly"]))
            short = economy.percent(str(data["five_hour"]))
            days = economy.positive_days(str(data["days"]))
            economy.record_quota(weekly, short, days)
            return economy.quota_status()
        if action == "grant":
            if data.get("confirm") is not True or type(data.get("calls")) is not int or not 0 <= data["calls"] <= 5:
                raise ValueError("Explicitly authorize 0–5 premium invocations.")
            self.premium_left = data["calls"]
            return {"premium": self.premium_left}
        if action == "provider-routing-status":
            name=data.get("name")
            if name not in ("nvidia","groq","cloudflare","openrouter","local"):
                raise ValueError("Choose a supported provider.")
            provider=next((p for p in smart.providers() if p.name==name),None)
            env=smart.PRESETS[name][1]
            key_available=bool(profiles.get_key(name,env)) if env else True
            result={"name":name,"key_available":key_available,"configured":provider is not None,
                    "enabled":False,"private":False,"auto":False,"models":[],"eligible":[],"reason":""}
            if provider is None:
                result["reason"]="Key saved but inference policy not activated." if key_available else "No API key or configured connection."
                return result
            result.update(enabled=provider.enabled(),private=provider.private,auto=provider.auto_discover,
                          verified_until=provider.verified_until,manual_models=list(provider.models))
            if not provider.enabled():
                result["reason"]="Provider disabled: key missing, free-only verification expired, or discovery-only policy."
                return result
            health=smart.load_health()
            try:
                candidates=smart.discover(provider)
            except smart.Unavailable as exc:
                result["reason"]="Catalog failed: "+str(exc)
                return result
            result["models"]=[c.model for c in candidates]
            result["eligible"]=[c.model for c in candidates if smart.eligible(c,health,False,"free",0,64)]
            if not provider.private and provider.billing!="local":
                result["reason"]="Private project trust not enabled; agent cannot send project data."
            elif health.get("provider:"+name,{}).get("until",0)>__import__("time").time():
                result["reason"]="Provider cooldown: "+smart.cooldown_note(health,"provider:"+name)
            elif not candidates:
                result["reason"]="No verified chat candidates in live catalog. Catalog IDs alone do not prove free eligibility."
            elif not result["eligible"]:
                result["reason"]="Models currently unavailable (individual cooldown/context policy)."
            else:
                result["reason"]="Eligible for free agent routing; inference not tested."
            return result
        if action == "test-provider":
            name=data.get("name")
            provider=next((p for p in smart.providers() if p.name==name),None)
            if provider is None or not provider.enabled():
                raise ValueError("Save the provider settings and connect a valid key before testing.")
            if provider.billing in ("paid","subscription"):
                raise ValueError("This test is limited to free/local models; no paid or subscription calls.")
            router=smart.Router("free",0,True,attempts=1)
            router.health=smart.clear_recoverable_health(provider.name)
            if router.health.get("provider:"+provider.name,{}).get("until",0)>__import__("time").time():
                raise ValueError("Provider cooldown is active: "+smart.cooldown_note(router.health,"provider:"+provider.name))
            candidates=smart.discover(provider)
            candidates=[c for c in candidates if smart.eligible(c,router.health,True,"free",0,64)]
            if not candidates:
                raise ValueError("No eligible free text models. Check explicit model IDs, catalog availability and individual cooldowns. Cloudflare paid-only models are blocked.")
            chosen=max(candidates,key=lambda c:smart.score(c,router.health))
            try:
                reply=smart.complete(chosen,"Reply with the single word OK.",128)
            except smart.Unavailable as exc:
                smart.record(router.health,chosen,False,0,exc.cooldown,exc.provider_wide,reason=str(exc))
                raise ValueError("Test "+chosen.id+": "+str(exc)) from None
            smart.record(router.health,chosen,True,0)
            return {"model":chosen.id,"answer":reply[:250]}
        if action == "provider-directory":
            return connections.directory()
        if action == "public-catalog":
            return connections.catalog()
        if action == "direct-catalog":
            try:
                return {"models":connections.direct_catalog(data["name"],data.get("account_id",""),data.get("eligible_only") is True)}
            except smart.Unavailable as exc:
                raise ValueError(str(exc)) from None
        if action == "connect-key":
            connections.save_key(data["name"],data["key"],data.get("remember") is True)
            self.routers.clear()
            return {"ok":True}
        if action == "forget-key":
            if data.get("confirm") is not True:
                raise ValueError("Confirm removing the local credential.")
            connections.forget_key(data["name"])
            self.routers.clear()
            return {"ok":True}
        if action == "openrouter-authorize":
            return {"url":self.authorization.begin()}
        if action == "openrouter-exchange":
            result=self.authorization.exchange(data.get("code",""),data.get("remember") is True)
            self.routers.clear()
            return result
        if action == "providers":
            return {"providers": [{"name": p.name, "billing": p.billing, "ready": p.enabled(),
                                   "private": p.private, "models": list(p.models), "access":p.access, "profile":p.profile,
                                   "auto":p.auto_discover, "verified_until":p.verified_until,"manual_models":list(p.manual_models),
                                   "account_id":p.url.split("/accounts/",1)[1].split("/",1)[0] if p.name=="cloudflare" else "",
                                   "url":p.url if p.name not in smart.PRESETS and p.name!="codex" else "",
                                   "key_env":p.key_env if p.name not in smart.PRESETS and p.name!="codex" else ""} for p in smart.providers()]}
        if action == "setup":
            name = data["name"]
            models = [m.strip() for m in data.get("models", "").split(",") if m.strip()]
            # NVIDIA catalog access and inference authorization are separate.
            # A key-only save must not require a model ID or free-tier attestation.
            if name=="nvidia" and not models and not (data.get("auto") is True and data.get("confirm_free") is True):
                key=data.get("key","")
                if key:
                    connections.save_key(name,key,data.get("remember") is True)
                    self.routers.clear()
                if not profiles.get_key(name,smart.PRESETS[name][1]):
                    raise ValueError("Enter or select an NVIDIA API key first.")
                return {"ok":True,"pending_models":True,"name":name,
                        "profile":profiles.active_id(name),
                        "note":"Key available. Confirm free-only access and enable automatic discovery, or manually approve eligible model IDs before enabling inference."}
            verified = ""
            if name in ("groq", "nvidia", "cloudflare"):
                if data.get("confirm_free") is not True:
                    raise ValueError("Confirm free-only access before configuring direct free providers.")
                verified = (dt.date.today() + dt.timedelta(days=30)).isoformat()
            url, key_env = data.get("url", ""), data.get("key_env", "")
            key = data.get("key", "")
            if key and not connections.valid_key(key):
                raise ValueError("Invalid API key.")
            if key:
                if not isinstance(key, str) or len(key) > 4000 or "\n" in key or "\r" in key:
                    raise ValueError("Invalid API key.")
                env = smart.PRESETS[name][1] if name in smart.PRESETS else key_env
                if not env or name == "codex":
                    raise ValueError("This provider uses no API key in Studio.")
                if name in connections.KEY_NAMES:
                    connections.save_key(name,key,data.get("remember") is True)
                else:
                    if data.get("remember") is True:
                        raise ValueError("Use environment variables for custom provider keys.")
                    os.environ[env] = key
            smart.configure(name, models, verified, url, key_env,
                            data.get("private") is True, 0.5, data.get("auto") is True,
                            data.get("access") if name=="openrouter" else None, data.get("account_id",""))
            self.routers.clear()
            saved=next((p for p in smart.providers() if p.name==name),None)
            if saved is None or list(saved.models)!=models or saved.private!=(data.get("private") is True) or saved.auto_discover!=(data.get("auto") is True):
                raise ValueError("Saved provider settings could not be verified. Reload the provider form.")
            return {"ok":True,"saved":{"name":saved.name,"profile":saved.profile,"models":list(saved.models),"ready":saved.enabled(),"verified_until":saved.verified_until,"auto":saved.auto_discover}}
        if action == "chat":
            task = data.get("task", "")
            if not isinstance(task,str) or not task.strip() or len(task)>MAX_TASK:
                raise ValueError("Enter a task of up to 80,000 characters; no text is silently cut.")
            images=data.get("images",[])
            if not isinstance(images,list) or len(images)>1:
                raise ValueError("Attach at most one PNG or JPEG image per message.")
            for image in images:
                match=re.fullmatch(r"data:image/(png|jpeg);base64,([A-Za-z0-9+/=]+)",image) if isinstance(image,str) else None
                if not match:
                    raise ValueError("Unsupported image format.")
                try:
                    raw=base64.b64decode(match[2],validate=True)
                except (ValueError,binascii.Error):
                    raise ValueError("Invalid image data.") from None
                if len(raw)>1000000 or not (raw.startswith(b"\x89PNG\r\n\x1a\n") if match[1]=="png" else raw.startswith(b"\xff\xd8")):
                    raise ValueError("Image must be PNG or JPEG under 1 MB.")
            retry=data.get("retry") is True
            saved_scope,_=history.execution_scope(chat_id)
            access=data.get("agent_access",history.execution_access(chat_id))
            if saved_scope and access!="none":
                if images:raise ValueError("Image input is not yet supported in workspace execution conversations. Use a separate conversation for image analysis.")
                if retry:raise ValueError("Do not replay an execution request. Inspect the result, then send a new instruction.")
                c=history.get_chat(chat_id)
                scope=agent_runtime.validate_scope(saved_scope,c)
                if scope["root"]!=saved_scope["root"]:raise ValueError("Workspace path changed. Review and link it again.")
                return self._run_chat_agent(c,task,{**agent_runtime.effective_scope(scope,access),"pinned":True},data["_stop_requested"]) if "_stop_requested" in data else self._run_chat_agent(c,task,{**agent_runtime.effective_scope(scope,access),"pinned":True})
            if access!="none":raise ValueError("No approved project access. Link the workspace first.")
            if retry and images:
                raise ValueError("For an image retry, edit the original message and attach the image again.")
            if retry and task.endswith("[Image attached to this request; image bytes are not retained in history.]"):
                raise ValueError("Edit the original image message and reattach its image before retrying.")
            if images:
                task+="\n[Image attached to this request; image bytes are not retained in history.]"
            mode = data.get("context_mode", "balanced")
            if mode not in history.CONTEXT_MODES:
                raise ValueError("Unknown context mode.")
            prompt = history.context(chat_id, task, history.CONTEXT_MODES[mode],retry=retry)
            fallback = history.context(chat_id,task,history.CONTEXT_MODES["compact"],retry=retry) if mode!="compact" else None
            notice="No execution workspace is linked in this conversation. You cannot run commands or modify files. Do not claim that changes were executed. If actual project work is needed, tell the user to link project access once in Studio.\n\n"
            prompt=notice+prompt
            if fallback:fallback=notice+fallback
            if not retry:history.add_message(chat_id, "user", task)
            def run(router):
                with self.progress_lock:
                    self.progress = {"state":"discovering","model":"","text":""}
                router.stop_requested=data.get("_stop_requested",lambda:False)
                try:
                    answer = router.run(prompt, task_hint=task, on_event=self.event, stream=data.get("stream") is True, fallback_prompt=fallback, images=images)
                except smart.RequestStopped:
                    partial=self.snapshot_progress()
                    text=partial["text"] if partial["state"]=="streaming" else ""
                    answer=(text+"\n\n" if text else "")+"[Stopped by user. Response incomplete.]"
                    history.add_message(chat_id,"assistant",history.clip(answer),partial["model"])
                    return {"answer":history.clip(answer),"status":"stopped","model":partial["model"]}
                finally:
                    router.stop_requested=lambda:False
                    with self.progress_lock:
                        self.progress = {"state":"idle","model":"","text":""}
                history.add_message(chat_id, "assistant", history.clip(answer), getattr(router, "last_model", ""))
                return {"answer": history.clip(answer), "model": getattr(router, "last_model", ""),
                        "premium": router.premium_left if router.mode != "free" else self.premium_left}
            return self.routed(data, run)
        if action == "suggest":
            c = history.get_chat(chat_id)
            if not c["root"]:
                raise ValueError("Set the existing workspace path first.")
            return {"files": project_index.suggest(c["root"], data.get("task", ""))}
        if action == "preview-file":
            c = history.get_chat(chat_id)
            if not c["root"]:
                raise ValueError("Set the existing workspace path first.")
            name = data.get("path", "")
            root = Path(c["root"]).resolve(strict=True)
            record = workspace.snapshot(root, [name])[name]
            return {"path":name,"text":record["content"]}
        if action=="workflow-status":
            history.get_chat(chat_id)
            result=workspace.workflow_summary(workspace.load_workflow(chat_id))
            with self.auto_lock:
                job=self.workflow_auto.get(chat_id)
                result["auto_due"]=job["due"] if job else None
            result["auto_plan"]=self.workflow_results.get(chat_id,"")
            return result
        if action=="workflow-auto-cancel":
            if data.get("confirm") is not True:raise ValueError("Confirm cancelling automatic resume.")
            self._auto_cancel(chat_id)
            return {"cancelled":True}
        if action=="workflow-discard":
            if data.get("confirm") is not True:
                raise ValueError("Confirm discarding the local staged checkpoint.")
            self._auto_cancel(chat_id)
            workspace.discard_workflow(chat_id)
            return {"discarded":True}
        if action in ("plan","project-workflow","project-resume"):
            if action!="plan" and data.get("_automatic") is not True:
                self._auto_cancel(chat_id)
                self.workflow_results.pop(chat_id,None)
            c = history.get_chat(chat_id)
            if not c["root"]:
                raise ValueError("Set the existing workspace path first.")
            saved=workspace.load_workflow(chat_id) if action!="plan" else None
            if action=="project-resume":
                if not saved:raise ValueError("No saved workflow to resume.")
                if saved["root"]!=str(Path(c["root"]).resolve()):
                    raise ValueError("Workspace changed; discard the old checkpoint.")
                if saved.get("phase")=="blocked":
                    raise ValueError("Repair limit reached. Discard the checkpoint and revise the objective.")
                if saved["public"]!=(data.get("public") is True):
                    raise ValueError("Restore the original reviewed data permission before resuming.")
                task,names,tests,new=saved["task"],saved["names"],saved["tests"],saved["new"]
            else:
                if saved:raise ValueError("Resume or discard the existing project checkpoint first.")
                task=data.get("task","").strip()
                names,tests=data.get("files",[]),data.get("tests",[])
                new=data.get("new",[])
            if not task or len(task)>24000:
                raise ValueError("Enter a coding task within 24,000 characters.")
            if not all(isinstance(v, list) and all(isinstance(n, str) for n in v) for v in (names, tests, new)):
                raise ValueError("Select files explicitly.")
            context = saved["context"] if saved else history.context(chat_id, task, max_chars=9000)
            if action in ("project-workflow","project-resume") and data.get("confirm") is not True:
                raise ValueError("Confirm the approved project scope and automatic multi-step workflow.")
            gate = verification.PythonGate(c["root"], tests) if tests else None
            def store(plan, model):
                plan["chat_id"] = chat_id
                plan["task"] = task
                identifier = checkpoint["id"] if action!="plan" else uuid.uuid4().hex
                destination=economy.state_dir() / "plans" / (identifier + ".json")
                if destination.exists() and action!="plan":
                    existing=workspace.open_saved_plan(identifier,chat_id)
                    return {"plan":identifier,"diff":workspace.preview(existing),"tested":bool(existing.get("workflow",{}).get("tested")),"workflow":existing.get("workflow"),"premium":self.premium_left}
                workspace.save_plan(plan,destination)
                history.add_message(chat_id, "user", task)
                history.add_message(chat_id, "assistant", "Prepared local edit plan " + identifier
                                    + " for: " + ", ".join(plan["edits"])
                                    + (". Isolated tests passed." if gate else ". Review required."),
                                    model)
                return {"plan": identifier, "diff": workspace.preview(plan), "tested": bool(gate),
                        "workflow":plan.get("workflow"),"premium":self.premium_left}
            if action=="plan":
                def run(router):
                    return store(workspace.prepare(c["root"],context,names,new,router,gate),getattr(router,"last_model",""))
                return self.routed(data,run)
            use_codex=saved["codex"] if saved else data.get("codex_supervisor") is True
            if use_codex and preferences.load()["free_only"]:
                raise ValueError("Free-only lock is enabled. Start a project workflow with free/local agents.")
            review_model=saved.get("review_model","") if saved else data.get("review_model","")
            local_reviewer=None
            if review_model:
                available=next((p.manual_models for p in smart.providers() if p.billing=="local"),())
                if review_model not in available:
                    raise ValueError("Select a configured local review model.")
                local_reviewer=smart.Router("free",0,False,attempts=1)
                local_reviewer.select_local_model(review_model)
            needed=(int(not saved or not saved.get("steps"))+
                    int(not local_reviewer and (not saved or not saved.get("initial_review")))) if use_codex else 0
            fallback=bool(use_codex and (saved.get("allow_free_fallback",data.get("mode")=="smart") if saved else data.get("mode")=="smart"))
            if needed and (data.get("mode") not in ("smart","quality") or (not fallback and self.premium_left<needed)):
                required = "two authorized calls" if needed == 2 else "one authorized call"
                raise ValueError("Codex supervision requires Smart or Quality mode and " + required + " for the remaining stages.")
            checkpoint=saved or {"version":1,"id":uuid.uuid4().hex,"chat_id":chat_id,"root":str(Path(c["root"]).resolve()),
                                 "task":task,"context":context,"names":names,"new":new,"tests":tests,
                                 "codex":use_codex,"public":data.get("public") is True,"notes":c["notes"],"review_model":review_model}
            checkpoint["error"]=""
            checkpoint["allow_free_fallback"]=fallback
            worker=smart.Router("free",0,data.get("public") is True,attempts=3)
            supervisor=worker
            allowance=min(needed,self.premium_left)
            if needed and not checkpoint.get("routing_notice"):
                notice=""
                if not allowance:
                    notice="No authorized Codex calls remain. Continuing with free/local models."
                else:
                    try:
                        quota=economy.quota_status()
                        if not quota["allowed"] and data.get("live_quota") is True:
                            quota=codex_reader.refresh_quota()
                        if 0 in (quota.get("weekly_remaining"),quota.get("five_hour_remaining")):
                            notice="Codex quota exhausted. Continuing with free/local models."
                        elif not quota["allowed"]:
                            notice=("Codex reserve reached. Continuing with free/local models." if "weekly_remaining" in quota else
                                    "Codex quota could not be verified. Continuing with free/local models.")
                        else:
                            # Verify the native account without starting inference.
                            with native_runtime.Runtime() as runtime:
                                account=runtime.call("account/read",{"refreshToken":False}).get("account")
                                if not isinstance(account,dict) or account.get("type")!="chatgpt":
                                    raise ValueError("Existing ChatGPT login not confirmed.")
                    except (ValueError,OSError) as exc:
                        if not fallback:raise
                        notice="Codex account or quota could not be verified. Continuing with free/local models."
                if notice:
                    if not fallback:raise ValueError(notice.split(". Continuing",1)[0]+".")
                    checkpoint["routing_notice"]=notice
                else:
                    supervisor=smart.Router("quality",allowance,data.get("public") is True,attempts=1)
                    supervisor.provider_filter={"codex"}
                    supervisor.live_quota=data.get("live_quota") is True
            self.project_stop.clear()
            self.project_running=True
            with self.progress_lock:
                self.progress={"state":"Starting project workflow","model":"","text":""}
            try:
                plan=workspace.prepare_multistep(c["root"],context,names,new,supervisor,worker,gate,
                                                 self.event,self.project_stop.is_set,checkpoint=checkpoint,save=workspace.save_workflow,
                                                 objective=task+"\nProject notes:\n"+checkpoint.get("notes",""),local_reviewer=local_reviewer)
                if self.project_stop.is_set():
                    raise ValueError("Project workflow stopped. No project files were written.")
                result=store(plan,getattr(supervisor,"last_model",""))
                workspace.discard_workflow(chat_id)
            except (ValueError,OSError) as exc:
                checkpoint["error"]=str(exc)[:1600]
                # Save only after the workspace function created validated fingerprints.
                if "fingerprints" in checkpoint:
                    workspace.save_workflow(checkpoint)
                    self._schedule_workflow(checkpoint,data,exc)
                raise
            finally:
                if supervisor is not worker:
                    self.premium_left-=allowance-supervisor.premium_left
                self.project_running=False
                with self.progress_lock:
                    self.progress={"state":"idle","model":"","text":""}
            result["premium"]=self.premium_left
            return result
        if action == "plans":
            return {"plans": workspace.list_plans(chat_id)}
        if action == "plan-read":
            plan = workspace.open_saved_plan(data.get("plan", ""), chat_id)
            return {"diff": workspace.preview(plan), "root": plan["root"], "applied": bool(plan.get("applied"))}
        if action == "apply":
            if data.get("confirm") is not True:
                raise ValueError("Approve the reviewed diff first.")
            identifier = data.get("plan", "")
            if not isinstance(identifier, str) or len(identifier) != 32 or any(c not in "0123456789abcdef" for c in identifier):
                raise ValueError("Invalid plan ID.")
            c = history.get_chat(chat_id)
            plan = workspace.open_saved_plan(identifier, chat_id)
            if plan.get("applied"):
                raise ValueError("This plan has already been applied.")
            applied = workspace.apply_plan(plan, c["root"])
            plan["applied"] = True
            economy.atomic_write(economy.state_dir() / "plans" / (identifier + ".json"), json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
            history.add_message(chat_id, "assistant", "User approved and applied changes to: " + ", ".join(applied)
                                + ". Inspect git diff and run trusted project tests.", "local")
            return {"files": applied}
        raise ValueError("Unknown action.")

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        # Never log conversations, tokens or local paths.
        pass

    def valid_host(self):
        return self.headers.get("Host") == self.server.host

    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        try:
            self.end_headers()
            self.wfile.write(body)
        except ConnectionError:
            # The webview can cancel an in-flight reply when changing pages.
            self.close_connection = True

    def json_reply(self, status, data):
        self.reply(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        if not self.valid_host() or self.path != "/":
            self.reply(404, b"Not found", "text/plain")
            return
        self.reply(200, HTML.encode(), "text/html; charset=utf-8")

    def do_POST(self):
        if (self.path != "/api" or not self.valid_host()
                or self.headers.get("Origin") != "http://" + self.server.host
                or not hmac.compare_digest(self.headers.get("X-Economy-Token", ""), self.server.token)
                or self.headers.get("Content-Type", "").split(";")[0] != "application/json"):
            # Windows can reset a connection with an unread body before the client sees the 403.
            try:
                rejected_size = int(self.headers.get("Content-Length", "0"))
                if 0 < rejected_size <= 4096:
                    self.connection.settimeout(0.5)
                    self.rfile.read(rejected_size)
            except (OSError,ValueError):
                pass
            self.json_reply(403, {"error": "Local session authorization required."})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_REQUEST:
                raise ValueError("Request exceeds local size limit; reduce attachment size.")
            self.connection.settimeout(10)
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("Invalid request.")
            data.pop("_automatic",None)  # Internal scheduler marker cannot be supplied by a browser.
            data.pop("_stop_requested",None)
            if data.get("action") == "native-stop":
                running=self.server.app.native_running
                if running:self.server.app.native_stop.set()
                self.json_reply(200,{"requested":running})
                return
            if data.get("action") == "agent-approval-status":
                self.json_reply(200,self.server.app.agent_approval_status(data.get("id")))
                return
            if data.get("action") == "agent-approval-decide":
                self.json_reply(200,self.server.app.decide_agent_command(data))
                return
            if data.get("action") == "agent-stop":
                running=self.server.app.agent_running
                if running:self.server.app.agent_stop.set()
                self.json_reply(200,{"requested":running})
                return
            if data.get("action") == "project-stop":
                running=self.server.app.project_running
                if running:self.server.app.project_stop.set()
                self.json_reply(200,{"requested":running})
                return
            action=data.get("action")
            queue=self.server.app.chat_queue
            if action=="chat-enqueue":
                self.json_reply(200,queue.enqueue(data))
                return
            if action=="chat-queue":
                self.json_reply(200,queue.state(data.get("id","")))
                return
            if action=="chat-stop":
                self.json_reply(200,queue.stop(data.get("id"),data.get("request_id")))
                return
            if action=="chat-cancel":
                self.json_reply(200,queue.cancel(data.get("id"),data.get("request_id")))
                return
            if action=="chat-resume":
                self.json_reply(200,queue.resume(data.get("id")))
                return
            if action in ("get-page","plans","list","workflow-status","providers","provider-directory","connection-list",
                          "agent-access-set","integrations","tool-list"):
                self.json_reply(200,self.server.app.dispatch(data))
                return
            if queue.has_work_items() and action not in ("progress","preferences","save-preferences","usage"):
                # Do not let a queued task unexpectedly use a changed provider, identity,
                # workspace or native session. Resolve waiting messages first.
                if queue.state(data.get("id",""))["working"]:
                    raise ValueError("Chat queue is running. Wait for it to finish or remove waiting messages.")
                if action not in ("quota","quota-refresh","quota-manual","grant","integrations","provider-list","connection-list","workflow-auto-cancel","test-provider"):
                    raise ValueError("Resolve or dismiss the paused chat queue before changing this setting.")
            if data.get("action") == "progress":
                self.json_reply(200, self.server.app.snapshot_progress())
                return
            if data.get("action") in ("preferences","save-preferences"):
                with self.server.app.preferences_lock:
                    result=self.server.app.dispatch(data)
                self.json_reply(200,result)
                return
            if not self.server.app.lock.acquire(blocking=False):
                self.json_reply(409, {"error": "Another operation is running. Finish it first."})
                return
            try:
                result = self.server.app.dispatch(data)
            finally:
                self.server.app.lock.release()
            self.json_reply(200, result)
        except (ValueError, KeyError, TypeError, OSError, RuntimeError) as e:
            message = str(e) if isinstance(e, ValueError) and not isinstance(e, json.JSONDecodeError) else "Operation failed. Check local configuration."
            self.json_reply(400, {"error": message[:1600]})
        except Exception:
            self.json_reply(500, {"error": "Unexpected local error. No details were logged."})

class StudioServer(ThreadingHTTPServer):
    def server_close(self):
        if hasattr(self,"app"):self.app.close()
        super().server_close()

def make_server():
    server = StudioServer(("127.0.0.1", 0), Handler)
    server.host = "127.0.0.1:" + str(server.server_port)
    server.token = secrets.token_urlsafe(32)
    server.app = Application()
    return server

def launch(open_browser=True):
    with make_server() as server:
        url = "http://" + server.host + "/#" + server.token
        print("Economy Studio local interface: " + url)
        print("Keep this terminal open. Ctrl+C stops the local interface. Do not share the session URL.")
        if open_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStudio stopped.")
    return 0
