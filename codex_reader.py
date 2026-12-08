"""Small official Codex app-server reader; no login, turn or write RPCs."""
import json
import os
import queue
import re
import shutil
import subprocess
import threading
import time

import economy
import integrations

class Reader:
    experimental=True
    def __init__(self):
        self.proc = None
        self.queue = queue.Queue(maxsize=256)
        self.seq = 0

    def __enter__(self):
        exe = integrations.codex_executable()
        if not exe:
            raise ValueError("Official Codex CLI is not installed.")
        self.proc = subprocess.Popen([exe, "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, bufsize=-1,
                                     env={k: v for k, v in os.environ.items() if not re.search(r"API_KEY|TOKEN|PASSWORD|SECRET", k, re.I)})
        def read():
            try:
                while True:
                    line = self.proc.stdout.readline(2_000_001)
                    if not line or len(line) > 2_000_000:
                        break
                    try:
                        obj = json.loads(line)
                    except (ValueError, UnicodeError):
                        continue
                    if isinstance(obj, dict):
                        try:
                            self.queue.put(obj, timeout=1)
                        except queue.Full:
                            break
            finally:
                try:
                    self.queue.put_nowait(None)
                except queue.Full:
                    pass
        threading.Thread(target=read, daemon=True).start()
        try:
            self.call("initialize", {"clientInfo": {"name": "codex-economy", "version": "0.3.0"},
                                     "capabilities": {"experimentalApi": self.experimental, "explicitGatewayOauth": True}})
            self.send({"method": "initialized"})
            return self
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def __exit__(self, *_):
        if self.proc is None:
            return
        try:
            self.proc.stdin.close()
        except OSError:
            pass
        try:
            self.proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        self.proc.stdout.close()

    def send(self, value):
        try:
            self.proc.stdin.write((json.dumps(value) + "\n").encode())
            self.proc.stdin.flush()
        except OSError:
            raise ValueError("Codex app-server stopped.") from None

    def call(self, method, params=None):
        if method not in ("initialize", "thread/list", "thread/read", "account/rateLimits/read", "thread/items/list"):
            raise ValueError("Unsupported read-only app-server method.")
        self.seq += 1
        identifier = self.seq
        request = {"id": identifier, "method": method}
        if params is not None:
            request["params"] = params
        self.send(request)
        deadline = time.monotonic() + 15
        while True:
            try:
                obj = self.queue.get(timeout=max(0.01, deadline - time.monotonic()))
            except queue.Empty:
                raise ValueError("Codex app-server timed out; use local import/manual quota.") from None
            if obj is None or time.monotonic() > deadline:
                raise ValueError("Codex app-server unavailable.")
            # Never grant a server-initiated approval request or expose credentials.
            if "method" in obj and "id" in obj:
                self.send({"id": obj["id"], "error": {"code": -32601, "message": "Read-only client"}})
                continue
            if obj.get("id") != identifier:
                continue
            if "error" in obj or not isinstance(obj.get("result"), dict):
                raise ValueError("Codex read request not supported by this installation.")
            return obj["result"]

def quota_from_reply(reply, now=None):
    now = time.time() if now is None else now
    limits = reply.get("rateLimits")
    if not isinstance(limits, dict):
        raise ValueError("No compatible Codex rate-limit snapshot.")
    windows = {}
    for key in ("primary", "secondary"):
        w = limits.get(key)
        if isinstance(w, dict):
            duration = w.get("windowDurationMins")
            used, reset = w.get("usedPercent"), w.get("resetsAt")
            if duration in (300, 10080) and isinstance(used, (int, float)) and 0 <= used <= 100:
                windows[duration] = (100 - used, reset)
    if 300 not in windows or 10080 not in windows:
        raise ValueError("Expected five-hour and seven-day windows were not supplied.")
    weekly, reset = windows[10080]
    if not isinstance(reset, (int, float)) or not 0 < (reset - now) / 86400 <= 7:
        raise ValueError("Weekly reset timestamp missing or invalid.")
    if limits.get("spendControlReached") is True:
        weekly = 0
    return weekly, windows[300][0], (reset - now) / 86400

def refresh_quota():
    with Reader() as reader:
        result = reader.call("account/rateLimits/read")
    weekly, short, days = quota_from_reply(result)
    economy.record_quota(weekly, short, days, source="official Codex app-server snapshot")
    return economy.quota_status()

def list_threads(limit=100, cursor=None, archived=False, search=""):
    """Read one bounded native page; the caller can request the next cursor."""
    if cursor is not None and (not isinstance(cursor, str) or len(cursor) > 16000):
        raise ValueError("Invalid history cursor.")
    if not isinstance(search, str) or len(search) > 200:
        raise ValueError("Search text must be under 200 characters.")
    params = {"limit": min(100, max(1, limit)), "currentAccountOnly": True,
              "archived": bool(archived)}
    if cursor:
        params["cursor"] = cursor
    if search:
        params["searchTerm"] = search
    with Reader() as reader:
        result = reader.call("thread/list", params)
    data = result.get("data")
    if not isinstance(data, list):
        raise ValueError("Thread listing is not supported.")
    next_cursor = result.get("nextCursor")
    if not isinstance(next_cursor, str) or not next_cursor or next_cursor == cursor:
        next_cursor = None
    return {"threads": [{"id": t["id"], "title": t.get("name") or t.get("preview") or "Codex conversation",
                         "root": t.get("cwd") or ""} for t in data
                        if isinstance(t, dict) and isinstance(t.get("id"), str)],
            "next_cursor": next_cursor}

def read_thread(identifier):
    """Read newest native items first; older servers use legacy thread/read."""
    import history
    messages=[]
    partial=False
    with Reader() as reader:
        result=reader.call("thread/read",{"threadId":identifier,"includeTurns":False})
        thread=result.get("thread")
        if not isinstance(thread,dict) or thread.get("id")!=identifier:
            raise ValueError("Thread not available.")
        cursor=None
        seen=set()
        newest=[]
        retained=0
        try:
            for _ in range(250):
                params={"threadId":identifier,"sortDirection":"desc","limit":20}
                if cursor:params["cursor"]=cursor
                page=reader.call("thread/items/list",params)
                rows=page.get("data")
                if not isinstance(rows,list):
                    raise ValueError("Unsupported paginated native history.")
                stop=False
                for entry in rows:
                    if not isinstance(entry,dict):
                        continue
                    item=entry.get("item")
                    if not isinstance(item,dict):
                        continue
                    before=len(newest)
                    history.append_native_item(newest,item)
                    if len(newest)>before:
                        retained+=len(newest[-1]["text"])
                        if retained>history.MAX_TRANSCRIPT or len(newest)>history.MAX_MESSAGES:
                            newest.pop()
                            partial=True
                            stop=True
                            break
                if stop:
                    break
                cursor=page.get("nextCursor")
                if not cursor:
                    break
                if not isinstance(cursor,str) or cursor in seen:
                    partial=True
                    break
                seen.add(cursor)
            else:
                partial=bool(cursor)
            messages=list(reversed(newest))
        except (ValueError,OSError):
            if newest:
                messages=list(reversed(newest))
                partial=True
            else:
                # A legacy server may not support thread/items/list.
                result=reader.call("thread/read",{"threadId":identifier,"includeTurns":True})
                legacy=result.get("thread")
                if not isinstance(legacy,dict) or legacy.get("id")!=identifier:
                    raise ValueError("Thread not available.")
                for turn in legacy.get("turns",[]):
                    if not isinstance(turn,dict):
                        continue
                    for item in turn.get("items",[]):
                        if isinstance(item,dict):
                            history.append_native_item(messages,item)
                partial=True
    if not messages:
        raise ValueError("No visible native messages returned.")
    # A bounded latest page can start with an assistant answer. Keep it when
    # user messages also exist instead of treating it as a new conversation.
    record=history.make_record("Codex",identifier,thread.get("cwd",""),messages,thread.get("name",""))
    record["partial"]=bool(record["partial"] or partial)
    record["locator"]="official:codex"
    record["native_updated"]=history.stamp()
    return record
