"""Optional local code-quality tools; no inference, installs or project-code execution."""
import ast
from collections import Counter
import json
import os
from pathlib import Path, PurePosixPath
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


def _assigned(node,name):
    return any(isinstance(n,ast.Name) and n.id==name and isinstance(n.ctx,(ast.Store,ast.Del))
               for n in ast.walk(node))

def _schema_properties(module,name):
    """Recognize only a closed, literal JSON-schema property declaration.
    For the keyword-constructor idiom, require the exact constructor shape,
    rather than executing an imported helper or guessing its behavior.
    """
    matches=[n for n in module.body if isinstance(n,ast.Assign) and len(n.targets)==1
             and isinstance(n.targets[0],ast.Name) and n.targets[0].id==name]
    if len(matches)!=1:return None
    assignment=matches[0]
    if sum(isinstance(n,ast.Name) and n.id==name and isinstance(n.ctx,(ast.Store,ast.Del))
           for n in ast.walk(module))!=1:return None
    # Decline mutable schema declarations that visibly index/modify the object.
    if any(isinstance(n,ast.Subscript) and isinstance(n.ctx,(ast.Store,ast.Del))
           and any(isinstance(x,ast.Name) and x.id==name for x in ast.walk(n.value))
           for n in ast.walk(module)):return None
    value=assignment.value
    if isinstance(value,ast.Dict):
        for k,v in zip(value.keys,value.values):
            if isinstance(k,ast.Constant) and k.value=="properties" and isinstance(v,ast.Dict):
                if all(isinstance(x,ast.Constant) and isinstance(x.value,str) for x in v.keys):
                    return set(x.value for x in v.keys)
    if not isinstance(value,ast.Call) or not isinstance(value.func,ast.Name) or value.args or any(k.arg is None for k in value.keywords):
        return None
    helpers=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name==value.func.id]
    if len(helpers)!=1:return None
    helper=helpers[0]
    args=helper.args
    if helper.decorator_list or args.posonlyargs or args.args or args.kwonlyargs or args.vararg or not args.kwarg:
        return None
    if len(helper.body)!=1 or not isinstance(helper.body[0],ast.Return) or not isinstance(helper.body[0].value,ast.Dict):
        return None
    result=helper.body[0].value
    for k,v in zip(result.keys,result.values):
        if isinstance(k,ast.Constant) and k.value=="properties" and isinstance(v,ast.Name) and v.id==args.kwarg.arg:
            return set(k.arg for k in value.keywords)
    return None

def _imported_schemas(path,tree,trees):
    out={}
    package=list(PurePosixPath(path).parts[:-1])
    for n in tree.body:
        if not isinstance(n,ast.ImportFrom) or not n.module or n.level>len(package)+1:continue
        prefix=package[:len(package)-n.level+1] if n.level else []
        module="/".join(prefix+n.module.split("."))
        imported=trees.get(module+".py") or trees.get(module+"/__init__.py")
        if imported is None:continue
        for a in n.names:
            alias=a.asname or a.name
            if _assigned(tree,alias):continue
            keys=_schema_properties(imported,a.name)
            if keys is not None:out[alias]=keys
    return out

def _literal_groups(tree):
    groups={}
    for n in tree.body:
        if not isinstance(n,ast.Assign) or len(n.targets)!=1 or not isinstance(n.targets[0],ast.Name):continue
        name=n.targets[0].id
        if sum(isinstance(x,ast.Name) and x.id==name and isinstance(x.ctx,(ast.Store,ast.Del))
               for x in ast.walk(tree))!=1:continue
        # Immutable two-column registry: (section_name, (property_names...)).
        if not isinstance(n.value,ast.Tuple) or not n.value.elts or len(n.value.elts)>100:continue
        rows=[]
        for item in n.value.elts:
            if not isinstance(item,ast.Tuple) or len(item.elts)!=2:break
            label,values=item.elts
            if not isinstance(label,ast.Constant) or not isinstance(label.value,str) or not isinstance(values,ast.Tuple):break
            if not all(isinstance(x,ast.Constant) and isinstance(x.value,str) for x in values.elts):break
            rows.append((label.value,[x.value for x in values.elts]))
        else:groups[name]=rows
    return groups

def _schema_requirements(tree,schemas):
    """Trace direct positional arguments to a one-generator properties lookup.
    No project code runs. Unsupported dynamic flows are intentionally ignored.
    """
    funcs={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef) and not n.decorator_list}
    required={}
    parameters={name:[a.arg for a in f.args.posonlyargs+f.args.args] for name,f in funcs.items()}
    for name,f in funcs.items():
        for node in ast.walk(f):
            if not isinstance(node,ast.DictComp) or len(node.generators)!=1:continue
            g=node.generators[0]
            if g.ifs or g.is_async or not isinstance(g.target,ast.Name) or not isinstance(g.iter,ast.Name):continue
            param=g.iter.id
            if param not in parameters[name] or _assigned(f,param):continue
            val=node.value
            if not isinstance(val,ast.Subscript) or not isinstance(val.slice,ast.Name) or val.slice.id!=g.target.id:continue
            inner=val.value
            if not isinstance(inner,ast.Subscript) or not isinstance(inner.value,ast.Name) or not isinstance(inner.slice,ast.Constant) or inner.slice.value!="properties":continue
            schema=inner.value.id
            if schema in schemas:required.setdefault(name,set()).add((parameters[name].index(param),schema))
    # Fixed point for direct calls passing a parameter unchanged, including
    # a lambda closure passed to a quota/cache helper.
    for _ in range(min(12,len(funcs))):
        changed=False
        for name,f in funcs.items():
            dest=required.setdefault(name,set())
            for call in ast.walk(f):
                if not isinstance(call,ast.Call) or not isinstance(call.func,ast.Name) or _assigned(f,call.func.id):continue
                for index,schema in tuple(required.get(call.func.id,())):
                    if index>=len(call.args) or not isinstance(call.args[index],ast.Name):continue
                    p=call.args[index].id
                    if p in parameters[name] and not _assigned(f,p):
                        item=(parameters[name].index(p),schema)
                        if item not in dest:dest.add(item);changed=True
        if not changed:break
    return required

def _schema_findings(files):
    trees={}
    for name,raw in files.items():
        if not name.endswith(".py"):continue
        try:trees[name]=ast.parse(raw.decode("utf-8"))
        except (SyntaxError,UnicodeError):continue
    findings=set();checked=set()
    for path,tree in trees.items():
        schemas=_imported_schemas(path,tree,trees)
        if not schemas:continue
        groups=_literal_groups(tree)
        if not groups:continue
        required=_schema_requirements(tree,schemas)
        for loop in ast.walk(tree):
            if not isinstance(loop,ast.For) or not isinstance(loop.iter,ast.Name) or loop.iter.id not in groups:continue
            if not isinstance(loop.target,(ast.Tuple,ast.List)) or len(loop.target.elts)!=2 or not isinstance(loop.target.elts[1],ast.Name):continue
            field=loop.target.elts[1].id
            if any(_assigned(n,field) for n in loop.body):continue
            for body in loop.body:
                for call in ast.walk(body):
                    if not isinstance(call,ast.Call) or not isinstance(call.func,ast.Name):continue
                    for index,schema in required.get(call.func.id,()):
                        if index>=len(call.args) or not isinstance(call.args[index],ast.Name) or call.args[index].id!=field:continue
                        registry=loop.iter.id
                        checked.add((path,registry,schema))
                        for label,keys in groups[registry]:
                            for key in set(keys)-schemas[schema]:
                                findings.add((path,registry,schema,label,key))
    return findings,checked

def schema_contract_regressions(originals,after):
    """Narrow static check of literal section registries versus imported schemas.
    Reports only newly detected missing properties. Not a general type checker,
    not behavioral verification, and no inference when the pattern is absent.
    """
    before,_=_schema_findings(originals)
    current,checked=_schema_findings({**originals,**after})
    new=sorted(current-before)
    return {"status":"regression" if new else ("no_new_detected" if checked else "not_applicable"),
            "checked_contracts":len(checked),"new_missing_keys":len(new),
            "findings":[{"path":p,"registry":r,"schema":s,"section":l,"key":k}
                        for p,r,s,l,k in new[:12]]}
