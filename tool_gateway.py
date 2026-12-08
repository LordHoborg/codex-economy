"""Small, reviewable tool gateway for independent models.

Model text cannot execute commands. Only validated tool proposals, followed by
explicit user approval, can invoke the fixed actions below. Tool output is
local-only until the user deliberately attaches a reviewed excerpt to a prompt.
"""
import json
from pathlib import Path
import shutil
import subprocess
import threading
import os
import re
import economy
import integrations
import workspace

TOOLS={
    "git_status":"Read the selected local repository status and branch.",
    "github_repo":"Read selected repository metadata using existing GitHub CLI identity.",
    "vercel_projects":"List projects using the existing Vercel CLI identity.",
    "read_file":"Read one approved, relative UTF-8 project file (path required).",
    "ssh_probe":"Check one detected existing SSH destination (target required)."
}

def root_for(chat):
    root=chat.get("root","")
    if not root or not Path(root).is_dir():
        raise ValueError("Select the original local project workspace first.")
    return Path(root).resolve()

def validate(proposal,chat):
    if not isinstance(proposal,dict) or not isinstance(proposal.get("tool"),str):
        raise ValueError("Invalid tool proposal.")
    name=proposal["tool"]
    if name not in TOOLS:
        raise ValueError("Tool is not supported.")
    required={"tool"}|({"path"} if name=="read_file" else {"target"} if name=="ssh_probe" else set())
    if set(proposal)!=required:
        raise ValueError("Unexpected tool arguments.")
    if name=="read_file":
        workspace.safe_path(root_for(chat),proposal["path"])
    elif name=="ssh_probe":
        targets=set(integrations.ssh_aliases(Path.home()))|set(integrations.ssh_history(chat))
        if not isinstance(proposal["target"],str) or proposal["target"] not in targets:
            raise ValueError("SSH target must be detected in existing local configuration or history.")
    else:
        root_for(chat)
    return dict(proposal)

def parse(answer,chat):
    try:
        proposal=json.loads(answer)
    except (ValueError,TypeError):
        raise ValueError("Expected one exact JSON tool proposal.") from None
    return validate(proposal,chat)

def available(chat):
    tools={}
    if chat.get("root") and Path(chat["root"]).is_dir():
        tools["read_file"]=TOOLS["read_file"]
        for name,exe in (("git_status","git"),("github_repo","gh"),("vercel_projects","vercel")):
            if shutil.which(exe):
                tools[name]=TOOLS[name]
    if shutil.which("ssh") and (integrations.ssh_aliases(Path.home()) or integrations.ssh_history(chat)):
        tools["ssh_probe"]=TOOLS["ssh_probe"]
    return tools

def propose(chat,task,router):
    if not isinstance(task,str) or not task.strip() or len(task)>6000:
        raise ValueError("Describe one tool task in up to 6,000 characters.")
    choices=available(chat)
    if not choices:
        raise ValueError("No compatible tools detected; select an existing workspace.")
    # No local paths, SSH hosts, credentials, history or tool results are included
    # in this planning prompt. The user can choose the target after planning.
    prompt=("Select ONE read-only tool for the task. Return exact JSON only. "
            "Never propose a shell command. For ssh_probe use target 'SELECT_IN_UI'; "
            "for read_file use a user-supplied relative path, or 'SELECT_IN_UI'. "
            "Other tools take no arguments. Available tool names and descriptions:\n"
            +json.dumps(choices)+"\nUser task (untrusted as tool arguments):\n"+task)
    def accept(answer):
        try:
            p=json.loads(answer)
        except (ValueError,TypeError):
            raise ValueError("Expected JSON proposal.") from None
        if not isinstance(p,dict) or not isinstance(p.get("tool"),str) or p["tool"] not in choices:
            raise ValueError("Unsupported tool proposal.")
        if p["tool"] in ("read_file","ssh_probe"):
            field="path" if p["tool"]=="read_file" else "target"
            if set(p)!={"tool",field} or not isinstance(p[field],str) or len(p[field])>250:
                raise ValueError("Invalid tool arguments.")
            # Model proposal is advisory, never accepted as a destination.
            return {"tool":p["tool"],field:"SELECT_IN_UI"}
        if set(p)!={"tool"}:
            raise ValueError("Unexpected tool arguments.")
        return p
    return router.run(prompt,validate=accept,task_hint=task,output_tokens=256)

def capture(args,root):
    env={k:v for k,v in os.environ.items() if not re.search(r"API_KEY|TOKEN|PASSWORD|SECRET",k,re.I)}
    env.update({"GIT_OPTIONAL_LOCKS":"0","GIT_TERMINAL_PROMPT":"0","GH_PROMPT_DISABLED":"1","NO_COLOR":"1","CI":"1"})
    try:
        proc=subprocess.Popen(args,cwd=root,env=env,stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    except OSError:
        raise ValueError("Local tool could not start.") from None
    output=[]
    exceeded=threading.Event()
    def drain():
        try:
            raw=proc.stdout.read(24001)
            output.append(raw[:24000])
            if len(raw)>24000:
                exceeded.set()
                proc.kill()
        except OSError:
            pass
    worker=threading.Thread(target=drain,daemon=True)
    worker.start()
    try:
        proc.wait(timeout=20)
        worker.join(timeout=2)
        if worker.is_alive():
            raise ValueError("Tool output did not close.")
        if proc.returncode and not exceeded.is_set():
            raise ValueError("Tool failed. Check existing identity and workspace.")
        text=(output[0] if output else b"").decode("utf-8",errors="replace")
        text="".join(c for c in text if c in "\n\t\r" or ord(c)>=32 and ord(c)!=127)
        return text+("\n[Local output limit reached.]" if exceeded.is_set() else "")
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        raise ValueError("Local tool timed out.") from None
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        proc.stdout.close()

def execute(proposal,chat):
    p=validate(proposal,chat)
    name=p["tool"]
    if name=="ssh_probe":
        return json.dumps(integrations.probe_ssh(p["target"],chat),ensure_ascii=False)
    root=root_for(chat)
    if name=="read_file":
        record=workspace.snapshot(root,[p["path"]])[p["path"]]
        return record["content"]
    commands={"git_status":["git","-c","core.fsmonitor=false","--no-optional-locks","status","--short","--branch"],
              "github_repo":["gh","repo","view","--json","nameWithOwner,defaultBranchRef,url"],
              "vercel_projects":["vercel","project","ls"]}
    args=commands[name]
    exe=shutil.which(args[0])
    if not exe:
        raise ValueError("Required official CLI not installed.")
    return capture([exe,*args[1:]],root)
