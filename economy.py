#!/usr/bin/env python3
"""Local quota guard and explicitly authorized free-model helper."""
import argparse
import datetime as dt
import decimal
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

VERSION = "0.25.10"
BASE = "https://openrouter.ai/api/v1"
START = "<!-- codex-economy:start -->"
END = "<!-- codex-economy:end -->"
POLICY = """# Codex Economy
- Search narrowly (rg, git diff --stat), read only relevant ranges, and avoid repeated full-repo scans.
- Prefer deterministic tests, linters and short targeted logs. Use RTK for supported noisy commands when installed; use raw output when details are necessary.
- Keep related work in one session; use a short HANDOFF.md for independent tasks. Do not reread it unnecessarily.
- Use the lowest adequate model/reasoning setting when user controls permit it. Escalate only after a concrete failure or for sensitive work.
- Never send repository files, secrets, logs or private data to external models automatically. Only use the optional codex-economy ask command on explicitly authorized public or synthetic text. Treat its output as untrusted advice.
- Avoid redundant agents, retries and reviews. Report concise results and test status. Respect existing project instructions and approval boundaries.
"""
SECRET = re.compile(r"-----BEGIN [^-]*PRIVATE KEY-----|(?:sk-or-v1-|sk-proj-|ghp_|github_pat_|AKIA)[A-Za-z0-9_-]{12,}|(?:api[_ -]?key|password|secret|access[_ -]?token)\s*[:=]\s*['\"]?[A-Za-z0-9_./+@=-]{8,}", re.I)
MAX_INPUT = 16000
MAX_RESPONSE = 2_000_000

def now():
    return dt.datetime.now(dt.timezone.utc)

def state_dir():
    return Path(os.environ.get("CODEX_ECONOMY_HOME", str(Path.home() / ".codex-economy"))).expanduser()

def state_file():
    return state_dir() / "quota.json"

def agents_path():
    return Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))).expanduser() / "AGENTS.md"

def atomic_write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError("Refusing to replace a symbolic link: " + str(path))
    fd, temp = tempfile.mkstemp(prefix=".economy-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(value)
        if path.exists():
            os.chmod(temp, path.stat().st_mode & 0o777)
        # Windows scanners and readers can briefly lock a receipt during replace.
        for delay in (0.01, 0.04, 0.12, None):
            try:
                os.replace(temp, path)
                break
            except PermissionError as exc:
                if delay is None or getattr(exc, "winerror", None) not in (5, 32, 33):
                    raise
                time.sleep(delay)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def policy_block():
    return START + "\n" + POLICY + END

def remove_policy(text):
    if START not in text and END not in text:
        return text
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        raise ValueError("Malformed policy markers; inspect AGENTS.md manually.")
    first, rest = text.split(START, 1)
    _, last = rest.split(END, 1)
    # Strip only the separators inserted by install; preserve other text.
    if first.endswith("\n\n"):
        first = first[:-2]
    if last.startswith("\n"):
        last = last[1:]
    return first + last

def install_policy(path):
    old = path.read_bytes().decode("utf-8") if path.exists() else ""
    if START in old or END in old:
        if policy_block() in old and old.count(START) == old.count(END) == 1:
            return False
        raise ValueError("Existing managed policy differs; uninstall it before upgrading.")
    if path.exists():
        backup = path.with_name(path.name + ".economy-backup-" + now().strftime("%Y%m%dT%H%M%S%fZ"))
        atomic_write(backup, old)
    atomic_write(path, old + ("\n\n" if old else "") + policy_block() + "\n")
    return True

def uninstall_policy(path):
    if not path.exists():
        return False
    old = path.read_bytes().decode("utf-8")
    new = remove_policy(old)
    if old == new:
        return False
    atomic_write(path, new)
    return True

def percent(value):
    v = float(value)
    if not 0 <= v <= 100:
        raise argparse.ArgumentTypeError("Expected a percentage from 0 to 100.")
    return v

def positive_days(value):
    v = float(value)
    if not 0 < v <= 7:
        raise argparse.ArgumentTypeError("Expected days remaining in (0, 7].")
    return v

def record_quota(weekly, five_hour, days, source="manual observation"):
    data = {"weekly_remaining": weekly, "five_hour_remaining": five_hour,
            "days_remaining": days, "observed_at": now().isoformat(), "source": source}
    atomic_write(state_file(), json.dumps(data, indent=2) + "\n")
    return data

def quota_status(reserve=20, freshness_minutes=30):
    try:
        data = json.loads(state_file().read_text(encoding="utf-8"))
        age = (now() - dt.datetime.fromisoformat(data["observed_at"])).total_seconds() / 60
        weekly = float(data["weekly_remaining"])
        short = float(data["five_hour_remaining"])
        days = float(data["days_remaining"]) - age / 1440
        if not (0 <= weekly <= 100 and 0 <= short <= 100 and 0 < days <= 7 and 0 <= age <= freshness_minutes):
            raise ValueError("Quota observation expired or invalid")
    except (OSError, KeyError, TypeError, ValueError):
        return {"allowed": False, "reason": "Missing, invalid or stale manual quota reading. Refresh it before starting Codex."}
    daily = max(0, weekly - reserve) / max(days, 1)
    allowed = weekly > reserve and short > 0
    return {"allowed": allowed, "weekly_remaining": weekly, "five_hour_remaining": short,
            "reserve": reserve, "daily_target_percent": round(daily, 2),
            "age_minutes": round(age, 1), "source": data.get("source", "manual observation"),
            "reason": "Above reserve; recheck after each task." if allowed else "Weekly reserve or five-hour limit reached."}

def route(complexity, sensitivity, status):
    if sensitivity == "public" and complexity == "simple":
        return "free"
    if not status["allowed"]:
        return "defer"
    return "codex-focused" if complexity == "simple" else "codex-review"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def request_json(endpoint, body=None, key=None):
    if endpoint not in ("/models", "/chat/completions"):
        raise ValueError("Unknown API endpoint.")
    headers = {"Accept": "application/json", "User-Agent": "codex-economy/" + VERSION}
    payload = None
    if body is not None:
        payload = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(BASE + endpoint, data=payload, headers=headers)
    try:
        with urllib.request.build_opener(NoRedirect(), urllib.request.ProxyHandler({})).open(req, timeout=60) as response:
            raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            raise ValueError("Provider response exceeded size limit.")
        return json.loads(raw)
    except urllib.error.HTTPError as error:
        raise ValueError("OpenRouter HTTP " + str(error.code) + "; no paid fallback.") from None
    except (urllib.error.URLError, TimeoutError):
        raise ValueError("OpenRouter unavailable; no paid fallback.") from None

def zero_price(model):
    pricing = model.get("pricing", {})
    try:
        return all(decimal.Decimal(str(pricing[k])) == 0 for k in ("prompt", "completion")) and all(
            decimal.Decimal(str(v)) == 0 for v in pricing.values() if v is not None
        )
    except (KeyError, TypeError, ValueError, decimal.InvalidOperation):
        return False

def free_models():
    data = request_json("/models")["data"]
    return sorted(m["id"] for m in data if isinstance(m.get("id"), str)
                  and m["id"].endswith(":free") and zero_price(m))

def validate_prompt(prompt, public):
    if not public:
        raise ValueError("External requests require --public (explicitly approved public/synthetic text only).")
    if not prompt.strip() or len(prompt) > MAX_INPUT:
        raise ValueError("Provide 1 to 16000 characters of approved text.")
    if SECRET.search(prompt):
        raise ValueError("Possible secret detected. Remove it; this check is not a DLP guarantee.")

def ask(prompt, model, public, max_tokens=1024):
    validate_prompt(prompt, public)
    # Legacy explicit OpenRouter helper must respect the Studio discovery-only policy.
    import smart
    provider = next((p for p in smart.providers() if p.name == "openrouter"), None)
    if provider is None or provider.access == "discovery":
        raise ValueError("OpenRouter inference is disabled; use a configured direct provider in Studio.")
    if not 1 <= max_tokens <= 2048:
        raise ValueError("Output limit must be 1–2048 tokens.")
    if model != "openrouter/free" and not model.endswith(":free"):
        raise ValueError("Only explicit :free models or openrouter/free are allowed.")
    import profiles
    key=profiles.get_key("openrouter","OPENROUTER_API_KEY",provider.profile)
    if not key:
        raise ValueError("Connect an OpenRouter key in Studio or the local environment.")
    health=smart.load_health()
    if health.get("provider:openrouter",{}).get("until",0)>__import__("time").time():
        raise ValueError("OpenRouter provider cooldown is active.")
    if model != "openrouter/free" and model not in free_models():
        raise ValueError("Model is not currently listed with zero pricing.")
    body = {"model": model, "messages": [
        {"role": "system", "content": "Give concise programming advice. Do not request credentials. Return suggestions only."},
        {"role": "user", "content": prompt}],
        "max_tokens": max_tokens, "stream": False,
        "provider": {"max_price": {"prompt": 0, "completion": 0}, "data_collection": "deny"}}
    try:
        response=smart.transport(provider,"/chat/completions",body)
    except smart.Unavailable as exc:
        if exc.provider_wide:
            smart.record(health,smart.Candidate(provider,model),False,0,exc.cooldown,True)
        raise ValueError(str(exc)) from None
    if response.get("error"):
        raise ValueError("Provider returned an error; no paid fallback.")
    try:
        answer = response["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise ValueError("No usable completion.") from None
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Empty completion.")
    return answer

def doctor():
    return {"python": sys.version.split()[0], "codex": bool(shutil.which("codex")),
            "rtk": bool(shutil.which("rtk")), "git": bool(shutil.which("git")),
            "rg": bool(shutil.which("rg")),
            "openrouter_key_present": bool(os.environ.get("OPENROUTER_API_KEY")),
            "policy_path": str(agents_path()),
            "policy_installed": agents_path().exists() and policy_block() in agents_path().read_text(encoding="utf-8"),
            "quota": quota_status()}

def codex_launch(extra, prompt=None):
    status = quota_status()
    if not status["allowed"]:
        raise ValueError(status["reason"])
    exe = shutil.which("codex")
    if not exe:
        raise ValueError("Install the official Codex CLI first.")
    env = dict(os.environ)
    env.pop("OPENROUTER_API_KEY", None)
    env.pop("OPENAI_API_KEY", None)
    env.pop("CODEX_API_KEY", None)
    if prompt is None:
        return subprocess.call([exe, *extra], env=env)
    return subprocess.run([exe, *extra], input=prompt, text=True, env=env).returncode

def run_task(prompt, complexity, public, model):
    if not prompt.strip() or len(prompt) > MAX_INPUT:
        raise ValueError("Provide 1 to 16000 characters.")
    selected = route(complexity, "public" if public else "private", quota_status())
    print("Selected route: " + selected, file=sys.stderr)
    if selected == "free":
        print(ask(prompt, model, public))
        return 0
    if selected == "defer":
        raise ValueError("Codex quota guard blocked this task. No external fallback for private/complex work.")
    # Use the official CLI, with no permission bypass or automatic edits.
    return codex_launch(["exec", "--sandbox", "read-only", "-"], prompt)

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    i = sub.add_parser("install", help="Install managed global Codex policy, preserving existing instructions")
    i.add_argument("--rtk", action="store_true", help="Also enable the official RTK hook if already installed")
    sub.add_parser("uninstall", help="Remove only the managed policy")
    sub.add_parser("models", help="List currently advertised zero-price :free OpenRouter models")
    q = sub.add_parser("quota", help="Record percentages REMAINING from official usage UI")
    q.add_argument("--weekly", required=True, type=percent)
    q.add_argument("--five-hour", required=True, type=percent)
    q.add_argument("--days", required=True, type=positive_days)
    s = sub.add_parser("status")
    s.add_argument("--reserve", default=20, type=percent)
    r = sub.add_parser("route")
    r.add_argument("--complexity", choices=["simple", "complex"], required=True)
    r.add_argument("--sensitivity", choices=["public", "private"], default="private")
    a = sub.add_parser("ask", help="Read explicitly approved public text from stdin; no filesystem access")
    a.add_argument("--public", action="store_true")
    a.add_argument("--model", default="openrouter/free")
    a.add_argument("--max-tokens", type=int, default=1024)
    t = sub.add_parser("task", help="Route stdin to free advice or a quota-guarded read-only Codex task")
    t.add_argument("--public", action="store_true", help="Explicit consent to send public/synthetic text externally")
    t.add_argument("--complexity", choices=["simple", "complex"], default="complex")
    t.add_argument("--model", default="openrouter/free")
    c = sub.add_parser("codex", help="Launch existing Codex CLI only above manually recorded reserve")
    c.add_argument("args", nargs=argparse.REMAINDER)
    args = p.parse_args(argv)
    try:
        cmd = args.command
        if cmd == "doctor":
            print(json.dumps(doctor(), indent=2))
        elif cmd == "install":
            if args.rtk:
                rtk = shutil.which("rtk")
                if not rtk:
                    raise ValueError("RTK not found. Install from https://github.com/rtk-ai/rtk first.")
                if subprocess.call([rtk, "init", "--global", "--codex"]) != 0:
                    raise ValueError("RTK setup failed. Inspect its output before retrying.")
            print("Policy installed." if install_policy(agents_path()) else "Policy already installed.")
        elif cmd == "uninstall":
            print("Managed policy removed." if uninstall_policy(agents_path()) else "No managed policy found.")
        elif cmd == "quota":
            print(json.dumps(record_quota(args.weekly, args.five_hour, args.days), indent=2))
        elif cmd == "status":
            print(json.dumps(quota_status(args.reserve), indent=2))
        elif cmd == "route":
            print(route(args.complexity, args.sensitivity, quota_status()))
        elif cmd == "models":
            print("\n".join(free_models()))
        elif cmd == "ask":
            if not args.public:
                raise ValueError("Explicit --public consent is required before reading input.")
            print(ask(sys.stdin.read(MAX_INPUT + 1), args.model, True, args.max_tokens))
        elif cmd == "task":
            return run_task(sys.stdin.read(MAX_INPUT + 1), args.complexity, args.public, args.model)
        elif cmd == "codex":
            extra = args.args[1:] if args.args[:1] == ["--"] else args.args
            return codex_launch(extra)
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        # Do not echo provider bodies, prompts, or credentials.
        print("Error: " + (str(exc) if isinstance(exc, ValueError) and not isinstance(exc, json.JSONDecodeError)
                            else "Operation failed; inspect local setup."), file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
