"""Local integration discovery. Never read or export credential stores.

Inventory is passive; CLI checks are explicit and use the user's existing OS
identity. No discovered command, MCP server, skill or SSH target is executed
automatically. No inventory is sent to an inference provider.
"""
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tomllib

import history

MAX_CONFIG=512*1024
SAFE_NAME=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.@:-]{0,199}$")

def read_text(path, limit=MAX_CONFIG):
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size>limit:
            return ""
        return path.read_text(encoding="utf-8-sig",errors="replace")
    except OSError:
        return ""

def names(value):
    return sorted(k for k in value if isinstance(k,str) and SAFE_NAME.fullmatch(k))[:100] if isinstance(value,dict) else []

def codex_executable():
    # A user may set an absolute path to the official binary when the desktop
    # installation has not put it on PATH. Do not search arbitrary workspaces.
    override=os.environ.get("ECONOMY_CODEX_EXECUTABLE") or os.environ.get("CODEX_CLI_PATH","")
    if override:
        p=Path(override).expanduser()
        if p.is_absolute() and p.is_file() and p.name.lower() in ("codex","codex.exe"):
            return str(p)
        return None
    exe=shutil.which("codex")
    if exe:
        return exe
    if sys.platform=="win32" and os.environ.get("LOCALAPPDATA"):
        local=Path(os.environ["LOCALAPPDATA"])
        candidates=[local/"Programs"/"OpenAI"/"Codex"/"bin"/"codex.exe",local/"OpenAI"/"Codex"/"bin"/"codex.exe"]
        cache=local/"OpenAI"/"Codex"/"bin"
        try:
            candidates.extend(sorted((p/"codex.exe" for p in cache.iterdir() if p.is_dir() and not p.name.startswith(".") and not p.is_symlink()),key=lambda p:p.stat().st_mtime if p.is_file() else 0,reverse=True)[:30])
        except OSError:
            pass
        for path in candidates:
            if path.is_file() and not path.is_symlink():
                return str(path)
    return None

def config_summary(path):
    raw=read_text(path)
    try:
        config=tomllib.loads(raw) if raw else {}
    except (ValueError,TypeError):
        return {"present":path.is_file(),"parsed":False,"mcp":[],"plugins":[]}
    return {"present":path.is_file(),"parsed":bool(raw),
            "mcp":names(config.get("mcp_servers")),
            "plugins":names(config.get("plugins"))}

def ssh_aliases(home):
    # Literal Host names only. Do not expand Match exec, ProxyCommand,
    # environment substitutions or dynamic configuration.
    result=set()
    root=home/".ssh"
    pending=[root/"config"]
    visited=set()
    while pending and len(visited)<30:
        path=pending.pop()
        try:
            if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()) or path in visited:
                continue
        except (OSError,ValueError):
            continue
        visited.add(path)
        for line in read_text(path).splitlines():
            try:
                parts=shlex.split(line,comments=True,posix=True)
            except ValueError:
                continue
            if len(parts)<2:
                continue
            if parts[0].lower()=="host":
                result.update(x for x in parts[1:] if SAFE_NAME.fullmatch(x) and "@" not in x)
            elif parts[0].lower()=="include":
                for pattern in parts[1:]:
                    p=Path(pattern.replace("~/.ssh/", ""))
                    if not p.is_absolute() and ".." not in p.parts and "%" not in pattern and "$" not in pattern:
                        try:
                            pending.extend(x for x in list(root.glob(str(p)))[:30] if x.is_file())
                        except (OSError,ValueError,NotImplementedError):
                            pass
    return sorted(result)[:100]

def memory_candidates(home,root=None):
    """Only conventional instruction/memory files; no auth.json or raw logs."""
    paths=[("Codex global instructions",home/"AGENTS.md"),
           ("Codex memory summary",home/"memories"/"memory_summary.md"),
           ("Codex memory",home/"memories"/"MEMORY.md")]
    if root:
        paths.extend([("Project instructions",root/"AGENTS.md"),
                      ("Project instructions override",root/"AGENTS.override.md"),
                      ("Claude project instructions",root/"CLAUDE.md")])
    result=[]
    for label,p in paths:
        if not p.is_symlink() and p.is_file():
            try:
                result.append({"label":label,"size":p.stat().st_size,"id":label})
            except OSError:
                pass
    return result,dict(paths)

def inventory(root=""):
    home=Path.home()
    codex=history.codex_home()
    project=Path(root).expanduser().resolve() if root and Path(root).is_dir() else None
    global_config=config_summary(codex/"config.toml")
    project_config=config_summary(project/".codex"/"config.toml") if project else None
    memories,_=memory_candidates(codex,project)
    skills=set()
    for folder in (codex/"skills",home/".agents"/"skills",project/".agents"/"skills" if project else None):
        if folder and folder.is_dir() and not folder.is_symlink():
            try:
                for p in list(folder.iterdir())[:200]:
                    if not p.is_symlink() and SAFE_NAME.fullmatch(p.name) and (p/"SKILL.md").is_file():
                        skills.add(p.name)
            except OSError:
                pass
    return {"codex":bool(codex_executable()),"codex_home_present":codex.is_dir(),
            "claude":bool(shutil.which("claude")),"git":bool(shutil.which("git")),
            "rtk":bool(shutil.which("rtk")),"rg":bool(shutil.which("rg")),"docker":bool(shutil.which("docker")),
            "github":bool(shutil.which("gh")),"vercel":bool(shutil.which("vercel")),
            "ssh":bool(shutil.which("ssh")),"ssh_agent_hint":bool(os.environ.get("SSH_AUTH_SOCK")),
            "ssh_aliases":ssh_aliases(home),"global_config":global_config,
            "project_config":project_config,"skills":sorted(skills)[:100],"memory":memories,
            "project_selected":bool(project),"note":"Detected locally, not authenticated or tested. Hosted integrations may not be visible."}

def preview_memory(identifier,root=""):
    project=Path(root).expanduser().resolve() if root and Path(root).is_dir() else None
    _,paths=memory_candidates(history.codex_home(),project)
    if identifier not in paths:
        raise ValueError("Select a known local memory or instructions file.")
    content=read_text(paths[identifier],limit=100000)
    if not content:
        raise ValueError("Memory file unavailable, empty or over 100 KB.")
    # Local-only preview; never inject automatically. The user must review before copying.
    return {"text":content,"note":"Local preview. Review for secrets before using as model context."}

def check(service,root=""):
    """Read-only identity checks using installed official CLI; suppress all raw output."""
    commands={"github":("gh","auth","status"),"vercel":("vercel","whoami"),
              "codex":("codex","login","status"),"claude":("claude","auth","status"),
              "rtk":("rtk","--version"),
              "ssh-agent":("ssh-add","-l")}
    if service not in commands:
        raise ValueError("Unknown integration check.")
    args=commands[service]
    executable=codex_executable() if service=="codex" else shutil.which(args[0])
    if not executable:
        raise ValueError("Official executable not found on PATH.")
    # Do not pass keys that Studio loaded for model providers to these processes.
    env={k:v for k,v in os.environ.items() if not re.search(r"API_KEY|TOKEN|PASSWORD|SECRET",k,re.I)}
    # Identity checks deliberately run outside untrusted project configuration.
    try:
        result=subprocess.run([executable,*args[1:]],cwd=str(Path.home()),env=env,
                              stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=15)
    except (OSError,subprocess.TimeoutExpired):
        raise ValueError("Integration check failed or timed out.") from None
    return {"service":service,"ok":result.returncode==0,
            "note":"Existing CLI identity check only; no model inference or remote modification."}


def ssh_target(command):
    """Recognize simple ssh commands only, without returning their arguments."""
    if not isinstance(command,str) or len(command)>16000:
        return None
    try:
        parts=shlex.split(command,posix=True)
    except ValueError:
        return None
    if not parts or parts[0].lower() not in ("ssh","ssh.exe"):
        return None
    # Skip only known options taking one argument. Do not recover passwords,
    # key filenames, options, remote commands, or anything from tool output.
    i=1
    while i<len(parts):
        part=parts[i]
        if part=="--":
            i+=1
            break
        if part in ("-p","-i","-l","-o","-F","-J","-b","-B","-E","-L","-R","-D","-S","-W","-w"):
            i+=2
            continue
        if part in ("-4","-6","-T","-t","-tt","-v","-vv","-vvv","-q","-A","-a","-n","-N","-C","-f","-X","-x","-Y","-y"):
            i+=1
            continue
        if part.startswith("-"):
            return None
        break
    if i>=len(parts):
        return None
    target=parts[i]
    if not SAFE_NAME.fullmatch(target) or target.count("@")>1 or target.endswith("@"):
        return None
    return target

def ssh_source(chat):
    if chat.get("source")=="Codex":return chat
    origin=history.branch_origin(chat["id"]) if chat.get("id") else None
    if origin:
        c=history.get_chat(origin)
        if c["source"]=="Codex":return c
    title=re.sub(r"(?:\s*\(edited\))+\s*$","",chat.get("title",""),flags=re.I)
    if title==chat.get("title"):return None
    matches=[c for c in history.list_chats() if c["source"]=="Codex" and c["root"]==chat.get("root") and c["title"]==title]
    return history.get_chat(matches[0]["id"]) if len(matches)==1 else None

def ssh_history(chat):
    return sorted({x["target"] for x in ssh_profiles(chat)})

def ssh_profiles(chat):
    chat=ssh_source(chat)
    if not chat:return []
    locator=chat.get("locator","")
    home=history.codex_home()
    if not locator or locator=="official:codex":
        catalog,_,_=history.native_catalog(home)
        locator=catalog.get(chat.get("native_id"),{}).get("path","")
    if not locator:
        return []
    path=history.catalog_path(locator,home,[home/"sessions",home/"archived_sessions"])
    if path is None:
        return []
    targets={}
    try:
        for row in history.read_jsonl(path,history.MAX_CODEX_FILE,{"omitted":0}):
            p=row.get("payload")
            if row.get("type")!="response_item" or not isinstance(p,dict) or p.get("type")!="function_call" or p.get("name")!="exec_command":
                continue
            try:
                args=json.loads(p.get("arguments",""))
            except (TypeError,ValueError):
                continue
            target=ssh_target(args.get("cmd")) if isinstance(args,dict) else None
            if target:
                cmd=args.get("cmd","")
                hint=ssh_profile_hint(cmd,target)
                targets[(hint["target"],hint["port"],hint["root"])]=hint
            if len(targets)>=100:
                break
    except (OSError,ValueError):
        return []
    return sorted(targets.values(),key=lambda x:(x["target"],x["port"],x["root"]))

def ssh_profile_hint(command,target):
    # Recover only a literal port and a literal remote cd path; never replay options,
    # credentials, remote shell fragments, forwarding or ProxyCommand.
    parts=shlex.split(command,posix=True)
    port=0;root=""
    try:
        index=parts.index(target)
        for i in range(1,index):
            if parts[i]=="-p" and i+1<index and parts[i+1].isdigit():
                n=int(parts[i+1]);port=n if 1<=n<=65535 else 0
        remote=" ".join(parts[index+1:])
        m=re.match(r"^\s*cd\s+['\"]?(/[A-Za-z0-9_./-]+)['\"]?(?:\s*(?:&&|;)|\s*$)",remote)
        if m and ".." not in m[1].split("/") and len(m[1].split("/"))>=3:root=m[1]
    except (ValueError,IndexError):pass
    return {"target":target,"port":port,"root":root}

def probe_ssh(target,chat=None):
    known=set(ssh_aliases(Path.home()))
    if chat:
        known.update(ssh_history(chat))
    if not isinstance(target,str) or target not in known or not SAFE_NAME.fullmatch(target):
        raise ValueError("Select a detected SSH alias or historical target.")
    executable=shutil.which("ssh")
    if not executable:
        raise ValueError("OpenSSH client not found.")
    # No credential harvesting; reuse existing SSH configuration/agent. Explicit
    # user approval is required because ProxyCommand/Match may run local commands.
    args=[executable,"-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes",
          "-o","UpdateHostKeys=no","-o","ConnectTimeout=8","-o","ConnectionAttempts=1",
          "-o","ControlMaster=no","-o","ClearAllForwardings=yes","-o","ForwardAgent=no",
          "-o","ForwardX11=no","-o","PermitLocalCommand=no","--",target,"printf economy-studio-ok"]
    env={k:v for k,v in os.environ.items() if not re.search(r"API_KEY|TOKEN|PASSWORD|SECRET",k,re.I)}
    try:
        result=subprocess.run(args,cwd=str(Path.home()),env=env,stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=15)
    except (OSError,subprocess.TimeoutExpired):
        raise ValueError("SSH check failed or timed out.") from None
    return {"ok":result.returncode==0 and result.stdout.strip()==b"economy-studio-ok",
            "note":"Existing SSH authentication, known-host verification and a fixed remote marker only. No project files changed."}
