"""Explicit native Codex continuation using the installed app-server.

No token extraction, alternate login, quota bypass or automatic premium fallback.
This preview uses a read-only shell sandbox and denies server approval requests.
Configured native MCP tools retain their own policies; use only trusted sessions.
"""
import queue
import re
import time
from pathlib import Path
import codex_reader
import economy
import history

class Runtime(codex_reader.Reader):
    experimental=True

    def __init__(self,event=lambda *_:None,stop=None):
        super().__init__()
        self.event=event
        self.stop=stop
        self.thread_id=None
        self.turn_id=None
        self.completed=None
        self.answers={}
        self.interrupted=False

    def handle(self,obj):
        if "id" in obj and "method" in obj:
            if obj.get("method") in ("item/commandExecution/requestApproval","item/fileChange/requestApproval"):
                self.send({"id":obj["id"],"result":{"decision":"decline"}})
            else:
                self.send({"id":obj["id"],"error":{"code":-32601,"message":"Approval not granted by this preview client"}})
            self.event("delta","\n[Native approval request denied. Use the official app for operations needing approval.]\n")
            return
        method=obj.get("method")
        p=obj.get("params")
        if not isinstance(p,dict) or not self.thread_id or p.get("threadId")!=self.thread_id:
            return
        if method=="turn/started" and not self.turn_id:
            self.turn_id=p.get("turn",{}).get("id")
        if not self.turn_id or (p.get("turnId") and p["turnId"]!=self.turn_id):
            return
        if method=="item/agentMessage/delta" and isinstance(p.get("delta"),str):
            self.event("delta",p["delta"][:24000])
        elif method=="item/started":
            item=p.get("item",{})
            kind=item.get("type")
            if kind in ("commandExecution","fileChange","mcpToolCall","dynamicToolCall","webSearch"):
                self.event("context","Native tool: "+kind)
        elif method=="item/completed":
            item=p.get("item",{})
            if item.get("type")=="agentMessage" and isinstance(item.get("text"),str):
                key=str(item.get("id","answer"))
                if len(self.answers)<100:
                    self.answers[key]=item["text"][:100000]
        elif method=="turn/completed":
            turn=p.get("turn",{})
            if turn.get("id")==self.turn_id:
                self.completed=turn
                for item in turn.get("items",[]):
                    if isinstance(item,dict) and item.get("type")=="agentMessage" and isinstance(item.get("text"),str) and len(self.answers)<100:
                        self.answers[str(item.get("id","answer"))]=item["text"][:100000]

    def take(self,deadline):
        while time.monotonic()<deadline:
            try:
                obj=self.queue.get(timeout=min(.25,max(.01,deadline-time.monotonic())))
            except queue.Empty:
                if self.stop and self.stop.is_set() and self.turn_id and not self.interrupted:
                    self.interrupt()
                continue
            if obj is None:
                raise ValueError("Codex app-server ended; inspect original session before retrying.")
            if self.stop and self.stop.is_set() and self.turn_id and not self.interrupted:
                self.interrupt()
            return obj
        raise ValueError("Native operation timed out; inspect original Codex session before retrying.")

    def call(self,method,params=None):
        allowed=("initialize","thread/resume","thread/memory/read","mcpServerStatus/list","account/read","turn/start","turn/interrupt","thread/inject_items")
        if method not in allowed:
            raise ValueError("Unsupported native runtime method.")
        self.seq+=1
        identifier=self.seq
        request={"id":identifier,"method":method}
        if params is not None:
            request["params"]=params
        self.send(request)
        deadline=time.monotonic()+30
        while True:
            obj=self.take(deadline)
            if "method" in obj:
                self.handle(obj)
            elif obj.get("id")==identifier:
                if "error" in obj or not isinstance(obj.get("result"),dict):
                    raise ValueError("Codex rejected "+method+". Check native CLI version, account, thread state and permissions.")
                return obj["result"]

    def interrupt(self):
        if not self.turn_id or self.interrupted:
            return
        self.interrupted=True
        self.seq+=1
        self.send({"id":self.seq,"method":"turn/interrupt","params":{"threadId":self.thread_id,"turnId":self.turn_id}})
        self.event("context","Stopping native turn")

    def resume(self,identifier,root):
        self.thread_id=identifier
        result=self.call("thread/resume",{"threadId":identifier,"cwd":root,
                         "sandbox":"read-only","approvalPolicy":"on-request","approvalsReviewer":"user","excludeTurns":True})
        thread=result.get("thread",{})
        if thread.get("id")!=identifier:
            raise ValueError("Native thread mismatch. No turn started.")
        status=thread.get("status",{})
        if not isinstance(status,dict) or status.get("type")!="idle":
            raise ValueError("Native thread is not confirmed idle. Close other active work before continuing.")
        if thread.get("canAcceptDirectInput") is False:
            raise ValueError("Native thread does not accept direct input.")
        effective=result.get("sandbox",{})
        if not isinstance(effective,dict) or effective.get("type")!="readOnly" or effective.get("networkAccess") is not False:
            raise ValueError("Could not verify the native read-only shell policy. No turn started.")
        return result

    def run_turn(self,task):
        if self.turn_id is not None:
            raise ValueError("Native thread already reported an active turn.")
        if self.stop and self.stop.is_set():
            raise ValueError("Cancelled before native turn.")
        result=self.call("turn/start",{"threadId":self.thread_id,
                    "input":[{"type":"text","text":task,"text_elements":[]}],
                    "approvalPolicy":"on-request","approvalsReviewer":"user",
                    "sandboxPolicy":{"type":"readOnly","networkAccess":False}})
        received=result.get("turn",{}).get("id")
        if not isinstance(received,str) or (self.turn_id and self.turn_id!=received):
            raise ValueError("Native turn outcome uncertain; inspect the original session.")
        self.turn_id=received
        deadline=time.monotonic()+180
        try:
            while self.completed is None:
                self.handle(self.take(deadline))
        except ValueError:
            self.interrupt()
            raise
        state=self.completed.get("status")
        if state!="completed":
            raise ValueError("Native turn "+str(state)+". Check original session before retrying.")
        return {"answer":"\n\n".join(self.answers.values())[:100000],"thread_id":self.thread_id,
                "turn_id":self.turn_id,"status":"completed"}

def validated_chat(chat):
    if chat.get("source")!="Codex" or not re.fullmatch(r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}",chat.get("native_id","")):
        raise ValueError("Select an imported native Codex conversation.")
    root=chat.get("root","")
    if not root or not Path(root).is_dir():
        raise ValueError("Original local workspace unavailable. Select it in Project & changes.")
    return chat["native_id"],str(Path(root).resolve())

def continue_chat(chat,task,event,stop):
    identifier,root=validated_chat(chat)
    if not isinstance(task,str) or not task.strip() or len(task)>80000:
        raise ValueError("Enter a native task up to 80,000 characters.")
    if not economy.quota_status()["allowed"]:
        raise ValueError("Codex quota guard blocked this operation. Refresh quota and preserve the reserve.")
    with Runtime(event,stop) as runtime:
        account=runtime.call("account/read",{"refreshToken":False}).get("account")
        if not isinstance(account,dict) or account.get("type")!="chatgpt":
            raise ValueError("Native ChatGPT login not confirmed. No inference started.")
        resumed=runtime.resume(identifier,root)
        if resumed.get("modelProvider")!="openai":
            raise ValueError("Native OpenAI model provider not confirmed. No inference started.")
        return runtime.run_turn(task)

def transfer_context(chat, token):
    """Explicit, provenance-labelled reference injection; no model turn."""
    identifier,root=validated_chat(chat)
    preview=history.native_context_preview(chat["id"])
    if not preview["count"] or not isinstance(token,str) or token!=preview["token"]:
        raise ValueError("Preview the current Studio messages before transferring.")
    with Runtime() as runtime:
        account=runtime.call("account/read",{"refreshToken":False}).get("account")
        if not isinstance(account,dict) or account.get("type")!="chatgpt":
            raise ValueError("Native ChatGPT login not confirmed. No context transferred.")
        resumed=runtime.resume(identifier,root)
        if resumed.get("modelProvider")!="openai":
            raise ValueError("Native OpenAI model provider not confirmed. No context transferred.")
        batch=history.reserve_native_context(chat["id"],token)
        # Use a user-approved reference, never impersonate a native model answer.
        # The documented history-only RPC does not create a user turn.
        try:
            runtime.call("thread/inject_items",{"threadId":identifier,"items":[
                {"type":"message","role":"user","content":[{"type":"input_text","text":batch["text"]}]}]})
        except (ValueError,OSError) as exc:
            raise ValueError("Context transfer outcome uncertain or unsupported. Inspect the native session; retry is blocked.") from exc
        history.finish_native_context(chat["id"],batch)
    # A separate official read can detect visibility in the history projection.
    # An absent marker is not a failed injection and must never trigger a retry.
    visible=False
    try:
        record=codex_reader.read_thread(identifier)
        marker="Economy Studio external reference ["+token+"]"
        visible=any(marker in m.get("text","") for m in record.get("messages",[]))
    except (ValueError,OSError):
        pass
    return {"accepted":True,"visible_in_official_read":visible,"count":batch["count"],"more":batch["more"],
            "note":("Context accepted by Codex. Reference marker found in the official history read."
                    if visible else "Context accepted by Codex for model history. Visible transcript not verified.")+
                   (" More Studio messages remain; preview the next batch." if batch["more"] else "")}

def read_memory(chat):
    identifier,root=validated_chat(chat)
    with Runtime() as runtime:
        runtime.resume(identifier,root)
        data=runtime.call("thread/memory/read",{"threadId":identifier})
        summary=data.get("summary")
        if not isinstance(summary,str) or not summary.strip():
            raise ValueError("No compatible native memory summary returned.")
        if len(summary)>100000:
            raise ValueError("Native summary exceeds local preview limit.")
        return {"text":summary,"note":"Native local preview only. Review before sharing with another provider."}


def mcp_status(chat):
    identifier,root=validated_chat(chat)
    with Runtime() as runtime:
        runtime.resume(identifier,root)
        data=[]
        cursor=None
        seen=set()
        for _ in range(5):
            params={"threadId":identifier,"detail":"toolsAndAuthOnly","limit":20}
            if cursor:
                params["cursor"]=cursor
            page=runtime.call("mcpServerStatus/list",params)
            rows=page.get("data")
            if not isinstance(rows,list):
                raise ValueError("Native MCP status not supported by this installation.")
            for row in rows:
                if not isinstance(row,dict):
                    continue
                name=row.get("name")
                if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.@:-]{0,199}",name):
                    continue
                auth=row.get("authStatus")
                status=row.get("runtimeStatus")
                tools=row.get("tools")
                data.append({"name":name,"auth":auth if auth in ("unknown","unsupported","notLoggedIn","bearerToken","oAuth") else "unknown",
                             "status":status if isinstance(status,str) and status in ("starting","ready","failed","cancelled","connected","disconnected") else "unknown",
                             "tool_count":len(tools) if isinstance(tools,dict) else 0})
            cursor=page.get("nextCursor")
            if not isinstance(cursor,str) or not cursor or cursor in seen:
                break
            seen.add(cursor)
    return {"servers":data,"note":"Native MCP metadata only; existing authorization may not be portable to independent models."}
