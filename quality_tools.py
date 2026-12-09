"""Optional local code-quality tools; no inference, installs or project-code execution."""
from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import economy

TOOL_NAMES={"aider":"aider","opencode":"opencode","ruff":"ruff",
            "ast_grep":"ast-grep","git":"git","docker":"docker","ripgrep":"rg"}
LANGUAGES={".py":"python",".js":"javascript",".jsx":"jsx",".ts":"typescript",
           ".tsx":"tsx",".rs":"rust",".go":"go",".java":"java",".c":"c",
           ".cpp":"cpp",".h":"c",".html":"html",".css":"css",".json":"json",
           ".yaml":"yaml",".yml":"yaml"}
MAX_RESULT=2_000_000

def find_tool(name):
    exe=TOOL_NAMES[name]
    base=economy.state_dir()/"tool-env"
    local=base/("Scripts" if os.name=="nt" else "bin")/(exe+(".exe" if os.name=="nt" else ""))
    if local.is_file():return str(local.resolve())
    return shutil.which(exe)

def inventory():
    return {name:bool(find_tool(name)) for name in TOOL_NAMES}

def clean_env(home):
    # Prevent project/user configs, provider credentials and inherited Git
    # environment from altering these local-only invocations.
    keep={"PATH","PATHEXT","SYSTEMROOT","WINDIR","COMSPEC","LANG","LC_ALL"}
    env={k:v for k,v in os.environ.items() if k.upper() in keep}
    env.update({"HOME":str(home),"USERPROFILE":str(home),"APPDATA":str(home),
                "LOCALAPPDATA":str(home),"XDG_CONFIG_HOME":str(home),
                "XDG_CACHE_HOME":str(home),"TEMP":str(home),"TMP":str(home),
                "TMPDIR":str(home),"GIT_CONFIG_NOSYSTEM":"1",
                "GIT_CONFIG_GLOBAL":os.devnull,"GIT_TERMINAL_PROMPT":"0",
                "NO_COLOR":"1","PYTHONUTF8":"1"})
    return env

def local_run(executable,args,raw,home):
    # Trusted local CLI, fixed argument structure, no shell and no source
    # execution. Output goes to a private temp file instead of unbounded RAM.
    with tempfile.TemporaryFile() as output:
        proc=subprocess.run([str(Path(executable).resolve()),*args],
                            cwd=home,env=clean_env(home),input=raw,
                            stdout=output,stderr=subprocess.DEVNULL,
                            timeout=20,check=False)
        if output.tell()>MAX_RESULT:
            raise ValueError("Local tool output exceeds the bounded result limit.")
        output.seek(0)
        return proc.returncode,output.read(MAX_RESULT)

def verify_patch(originals,after,patch,executable=None):
    """Independently replay only our generated patch on a second disposable copy."""
    if not patch:return {"status":"not_applicable"}
    executable=executable or find_tool("git")
    if not executable:return {"status":"unavailable"}
    try:
        with tempfile.TemporaryDirectory(prefix="studio-patch-check-") as directory:
            home=Path(directory).resolve()
            for name,raw in originals.items():
                target=home/name;target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(raw)
            flags=["apply","--no-index","--whitespace=nowarn"]
            code,_=local_run(executable,[*flags,"--check","-"],patch,home)
            if code:return {"status":"failed","stage":"check","exit_code":code}
            code,_=local_run(executable,[*flags,"-"],patch,home)
            if code:return {"status":"failed","stage":"replay","exit_code":code}
            for name,raw in after.items():
                if (home/name).read_bytes()!=raw:
                    return {"status":"failed","stage":"byte_comparison"}
            return {"status":"passed","checked_files":len(after)}
    except (OSError,ValueError,subprocess.TimeoutExpired):
        return {"status":"error"}

def ruff_diagnostics(executable,name,raw,home):
    code,data=local_run(executable,["check","--isolated","--no-cache","--no-fix",
             "--select","E9,F63,F7,F82","--output-format","json",
             "--stdin-filename",name,"-"],raw,home)
    if code not in (0,1):raise ValueError("Ruff failed.")
    items=json.loads(data)
    if not isinstance(items,list):raise ValueError("Invalid Ruff result.")
    diagnostics=Counter()
    for item in items:
        code=item.get("code")
        if not isinstance(code,str) or not re.fullmatch(r"[A-Z][A-Z0-9]{1,15}",code):
            raise ValueError("Invalid Ruff rule code.")
        # Count identical diagnostic messages to distinguish new undefined
        # names from old ones; do not emit source or messages in the report.
        diagnostics[(code,str(item.get("message",""))[:300])]+=1
    return diagnostics

def ruff_regressions(originals,after,executable=None):
    names=[name for name in after if name.endswith(".py") and originals[name]!=after[name]]
    if not names:return {"status":"not_applicable"}
    executable=executable or find_tool("ruff")
    if not executable:return {"status":"unavailable"}
    try:
        results=[];total_new=0;total_current=0
        with tempfile.TemporaryDirectory(prefix="studio-ruff-") as directory:
            home=Path(directory).resolve()
            for name in names:
                before=ruff_diagnostics(executable,name,originals[name],home)
                current=ruff_diagnostics(executable,name,after[name],home)
                new=current-before
                rules=Counter()
                for (rule,_),count in new.items():rules[rule]+=count
                total_new+=sum(new.values());total_current+=sum(current.values())
                results.append({"path":name,"baseline":sum(before.values()),
                                "current":sum(current.values()),"new_rules":dict(rules)})
        return {"status":"regression" if total_new else "no_new_critical_diagnostics",
                "new_diagnostics":total_new,"current_diagnostics":total_current,
                "files":results}
    except (OSError,ValueError,TypeError,AttributeError,subprocess.TimeoutExpired):
        return {"status":"error"}

def structural_search(files,pattern,executable=None):
    """Find syntax patterns in explicitly selected in-memory source; never rewrite."""
    if not isinstance(pattern,str) or not pattern.strip() or len(pattern)>500 or "\0" in pattern:
        raise ValueError("Enter a bounded ast-grep syntax pattern.")
    executable=executable or find_tool("ast_grep")
    if not executable:raise ValueError("Install the optional ast-grep CLI first.")
    results=[];skipped=[];limited=False
    with tempfile.TemporaryDirectory(prefix="studio-ast-search-") as directory:
        home=Path(directory).resolve()
        for name,raw in files.items():
            lang=LANGUAGES.get(Path(name).suffix.lower())
            if not lang:skipped.append(name);continue
            if len(raw)>32000:raise ValueError("Source exceeds the structural search limit.")
            code,output=local_run(executable,["run","--stdin","--lang",lang,
                    "--pattern="+pattern,"--json=compact","--color","never"],raw,home)
            if code==1 and not output.strip():continue
            if code not in (0,1):raise ValueError("ast-grep rejected this pattern or language.")
            matches=json.loads(output)
            if not isinstance(matches,list):raise ValueError("Invalid ast-grep output.")
            for match in matches:
                if len(results)>=100:limited=True;break
                region=match["range"]
                results.append({"path":name,"start_line":int(region["start"]["line"])+1,
                                "end_line":int(region["end"]["line"])+1})
            if limited:break
    return {"matches":results,"skipped":skipped,"limited":limited,"model_requests":0}
