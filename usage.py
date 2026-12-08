"""Local measured request usage and last provider-reported limits.

Never stores prompts, responses, raw headers, or credentials.
Token totals are partial when providers do not report usage.
"""
import datetime as dt
import json
import re
import sqlite3
import time
from contextlib import contextmanager
import economy

@contextmanager
def db():
    root=economy.state_dir()
    root.mkdir(parents=True,exist_ok=True)
    file=root/"usage.sqlite3"
    if file.is_symlink():
        raise ValueError("Refusing symlinked usage database.")
    conn=sqlite3.connect(file,timeout=5)
    conn.row_factory=sqlite3.Row
    try:
        with conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS calls(
                id INTEGER PRIMARY KEY, ts REAL, provider TEXT, profile TEXT, model TEXT,
                status TEXT, input INTEGER, output INTEGER, limits TEXT DEFAULT '{}')""")
            conn.execute("CREATE INDEX IF NOT EXISTS calls_ts ON calls(ts)")
            conn.execute("""CREATE TABLE IF NOT EXISTS balances(provider TEXT,profile TEXT,ts REAL, data TEXT, PRIMARY KEY(provider,profile))""")
            yield conn
    finally:
        conn.close()

def count(value):
    return value if type(value) is int and 0<=value<=1000000000 else None

def limits_from_headers(provider,headers):
    if not headers:
        return {}
    if provider=="groq":
        fields={"requests":("x-ratelimit-remaining-requests","x-ratelimit-limit-requests","x-ratelimit-reset-requests","requests/day"),
                "tokens":("x-ratelimit-remaining-tokens","x-ratelimit-limit-tokens","x-ratelimit-reset-tokens","tokens/min")}
    elif provider=="anthropic":
        fields={k:("anthropic-ratelimit-"+k+"-remaining","anthropic-ratelimit-"+k+"-limit","anthropic-ratelimit-"+k+"-reset",k+" / provider window") for k in ("requests","tokens","input-tokens","output-tokens")}
    else:
        fields={}
    result={}
    for name,(remaining,limit,reset,unit) in fields.items():
        try:
            left=int(headers.get(remaining,""))
            if not 0<=left<=1000000000:
                continue
        except (ValueError,TypeError):
            continue
        try:
            cap=count(int(headers.get(limit,"")))
        except (ValueError,TypeError):
            cap=None
        reset_value=str(headers.get(reset,""))
        if not re.fullmatch(r"[0-9A-Za-z:+.\-]{1,60}",reset_value):
            reset_value=""
        result[name]={"remaining":left,"limit":cap,"reset":reset_value,"unit":unit}
    return result

def token_counts(data):
    if not isinstance(data,dict):
        return None,None
    u=data.get("usage")
    if not isinstance(u,dict):
        return None,None
    return count(u.get("prompt_tokens",u.get("input_tokens"))),count(u.get("completion_tokens",u.get("output_tokens")))

def begin(provider,profile,model):
    try:
        with db() as conn:
            return conn.execute("INSERT INTO calls(ts,provider,profile,model,status) VALUES(?,?,?,?,?)",
                                (time.time(),provider,profile,model,"pending")).lastrowid
    except (OSError,ValueError,sqlite3.Error):
        return None

def finish(identifier,provider,status,data=None,headers=None):
    if identifier is None:
        return
    inp,out=token_counts(data)
    snapshot=limits_from_headers(provider,headers)
    try:
        with db() as conn:
            conn.execute("UPDATE calls SET status=?,input=?,output=?,limits=? WHERE id=?",
                         (status,inp,out,json.dumps(snapshot),identifier))
    except (OSError,ValueError,sqlite3.Error):
        pass

def save_balance(provider,profile,values):
    with db() as conn:
        conn.execute("INSERT OR REPLACE INTO balances(provider,profile,ts,data) VALUES(?,?,?,?)",(provider,profile,time.time(),json.dumps(values)))

def report(now=None):
    now=time.time() if now is None else now
    start=dt.datetime.fromtimestamp(now,dt.timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0).timestamp()
    with db() as conn:
        rows=[dict(r) for r in conn.execute("""SELECT provider,profile,model,COUNT(*) AS requests,
             SUM(status='ok') AS ok,SUM(status='error') AS errors,SUM(status='pending') AS pending,
             SUM(input) AS input_tokens,SUM(output) AS output_tokens,
             SUM(input IS NOT NULL AND output IS NOT NULL) AS token_reported
             FROM calls WHERE ts>=? GROUP BY provider,profile,model ORDER BY provider,profile,model""",(start,))]
        for row in rows:
            last=conn.execute("""SELECT ts,limits FROM calls WHERE provider=? AND profile=? AND model=?
                        AND limits!='{}' ORDER BY id DESC LIMIT 1""",(row["provider"],row["profile"],row["model"])).fetchone()
            row["limits"]=json.loads(last["limits"]) if last else {}
            row["observed_at"]=last["ts"] if last else None
        balances=[{"provider":r["provider"],"profile":r["profile"],"observed_at":r["ts"],**json.loads(r["data"])} for r in conn.execute("SELECT * FROM balances ORDER BY provider,profile")]
    return {"balances":balances,"day":dt.datetime.fromtimestamp(start,dt.timezone.utc).date().isoformat(),
            "rows":rows,"requests":sum(r["requests"] for r in rows),
            "reported_input":sum(r["input_tokens"] or 0 for r in rows),
            "reported_output":sum(r["output_tokens"] or 0 for r in rows),
            "token_reported":sum(r["token_reported"] for r in rows)}
