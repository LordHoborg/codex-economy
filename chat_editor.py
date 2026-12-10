"""Focused chat execution using the existing Aider, review and scoped-write engines.

One existing, explicitly named Python file. Other local imports are read-only
context. Aider never writes the actual project. The exact reviewed patch and
optional test command are shown in the existing chat approval panel.
"""
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import time
import uuid

import agent_runtime
import aider_pilot
import economy
import quality_tools
import verification

PYTHON_PATH = re.compile(
    r"(?<![\w./\\:-])(?:[A-Za-z0-9_-][A-Za-z0-9_.-]*/)*[A-Za-z0-9_][A-Za-z0-9_.-]*\.py(?![\w./\\:-])", re.I)
REFERENCE_CLAUSE = re.compile(
    r"(?:^|[\n;,،.!?])\s*(?:(?:respect|follow|preserve|use) (?:the )?"
    r"(?:existing )?(?:schema|contract) (?:in|from|of)|"
    r"قرارداد(?:\s+داده[‌ -]?های)?|(?:read-only )?references?)\s*[:：]?\s*`?$", re.I)

def reference_mentions(task):
    return {match[0] for match in PYTHON_PATH.finditer(task)
            if REFERENCE_CLAUSE.search(task[:match.start()])}

def named_dependencies(names, rows):
    selected = set()
    for name in names:
        matches = [row["path"] for row in rows
                   if row["path"] == name or PurePosixPath(row["path"]).name == name]
        if len(matches) != 1:
            raise ValueError("A named reference must match one direct local import of the edit target.")
        selected.add(matches[0])
    return selected

def target_for(task,scope):
    if scope.get("kind")!="local" or not scope.get("write") or not scope.get("pinned") or not agent_runtime.task_requests_change(task):
        return None
    editable = set()
    for match in PYTHON_PATH.finditer(task):
        name = match[0]
        if PurePosixPath(name).name.startswith("test_"):
            continue
        if not REFERENCE_CLAUSE.search(task[:match.start()]):
            editable.add(name)
    if len(editable)!=1:return None
    target = editable.pop()
    try:
        root=Path(scope["root"]).resolve(strict=True)
        if root!=Path(scope["root"]):return None
        # A missing target belongs to the existing creation workflow. An
        # existing supported target stays on the specialist path even if the
        # editor is missing or the source cannot be shared.
        aider_pilot.checked_file(root,target)
    except (ValueError,OSError):return None
    return target

def literal_python_paths(task):
    return list(dict.fromkeys(PYTHON_PATH.findall(task)))

def references_for(root,target,task):
    _,originals=aider_pilot.source_snapshot(root,[target])
    chosen=[];total=sum(map(len,originals.values()))
    rows=aider_pilot.dependency_candidates(root,[target])
    named = named_dependencies(reference_mentions(task), rows)
    if named:
        selected = sorted(named)
        aider_pilot.source_snapshot(root,[target,*selected])
        return selected
    # Schemas/contracts first, then persistence and transport helpers. Only
    # direct imports, not arbitrary paths suggested by a model.
    def rank(row):
        stem=PurePosixPath(row["path"]).stem.casefold()
        return (0 if stem in task.casefold() else
                1 if re.search(r"schema|rubric|contract|types|model",stem) else
                2 if re.search(r"store|auth|config|http|client",stem) else 3,row["path"])
    for row in sorted(rows,key=rank):
        if len(chosen)+1>=aider_pilot.MAX_FILES:break
        if not row["eligible_size"] or total+row["bytes"]>aider_pilot.MAX_TOTAL_BYTES:continue
        try:raw=aider_pilot.read_checked(root,row["path"])
        except (OSError,ValueError):continue
        if total+len(raw)>aider_pilot.MAX_TOTAL_BYTES:continue
        chosen.append(row["path"]);total+=len(raw)
    return chosen

def task_requests_test(task):
    return bool(re.search(r"\b(?:tests?|pytest|unittest|verify|verification)\b|تست|آزمون|صحت|اعتبارسنجی",task,re.I))

def test_for(root,target,task,scope):
    """Select an existing, unambiguous test and exact command, never run it here."""
    if not (scope.get("full") or scope.get("ask_commands") or scope.get("commands")):
        return None
    if not task_requests_test(task):
        return None
    explicit=[p for p in literal_python_paths(task) if PurePosixPath(p).name.startswith("test_")]
    p=PurePosixPath(target)
    candidates=explicit or list(dict.fromkeys([
        (p.parent/("test_"+p.name)).as_posix(),
        "tests/test_"+p.name,
        "tests/"+p.parent.as_posix()+"/test_"+p.name if len(p.parts)>1 else "tests/test_"+p.name,
    ]))
    found=[]
    for name in candidates:
        try:
            raw=verification.read_project_file(root,name)
            tree=ast.parse(raw.decode("utf-8"))
        except (ValueError,OSError,SyntaxError):continue
        found.append((name,raw,tree))
    if not found and not explicit:
        # A project-wide test may import the target rather than share its name.
        module=target[:-3].replace("/",".")
        package,_,stem=module.rpartition(".")
        directory=root/"tests"
        if directory.is_dir() and not directory.is_symlink() and not (hasattr(directory,"is_junction") and directory.is_junction()):
            paths=sorted(directory.glob("test_*.py"))
            if len(paths)<=40:
                for path in paths:
                    name=path.relative_to(root).as_posix()
                    try:
                        raw=verification.read_project_file(root,name)
                        tree=ast.parse(raw.decode("utf-8"))
                    except (ValueError,OSError,SyntaxError):continue
                    imports=any((isinstance(n,ast.Import) and any(a.name==module for a in n.names)) or
                                (isinstance(n,ast.ImportFrom) and n.level==0 and
                                 (n.module==module or (n.module==package and any(a.name==stem for a in n.names))))
                                for n in ast.walk(tree))
                    if imports:found.append((name,raw,tree))
    if len(found)!=1:return None
    name,raw,tree=found[0]
    uses_unittest=any(isinstance(n,ast.Import) and any(a.name=="unittest" for a in n.names)
                      or isinstance(n,ast.ImportFrom) and n.module=="unittest" for n in ast.walk(tree))
    argv=["python","-m","unittest",name[:-3].replace("/",".")] if uses_unittest else ["python","-m","pytest","-q",name]
    index=next((i for i,a in enumerate(scope.get("commands",[])) if a==argv),None)
    if index is None and not (scope.get("full") or scope.get("ask_commands")):return None
    return {"path":name,"sha256":hashlib.sha256(raw).hexdigest(),"argv":argv,"approved_index":index}

def test_evidence(result):
    if not result.get("ok") or result.get("uncertain"):return False
    output=result.get("output","")
    if not isinstance(output,str):return False
    match=re.search(r"\bRan ([1-9]\d*) tests?\b",output)
    if match:
        skipped=re.search(r"\bskipped=(\d+)",output)
        expected=re.search(r"\bexpected failures=(\d+)",output)
        return int(match[1])>sum(int(x[1]) for x in (skipped,expected) if x)
    return bool(re.search(r"\b[1-9]\d* passed\b",output))

def preapply_test(root,before,after,test):
    """Run only the existing approved unittest in a local no-network container.
    Missing dependencies, unsupported tests or a failed check never authorize
    writing the original. No image pulls, package installs or project mounts.
    """
    if test["argv"][1:3]!=["-m","unittest"]:
        return {"status":"unavailable","reason":"Only existing unittest tests are supported in the isolated preflight."}
    if "project_plan" in test:return verification.run_project_tests(root,before,after,test)
    try:
        gate=verification.PythonGate(root,[test["path"]],local_only=True)
        if gate.tests[test["path"]]["sha256"]!=test["sha256"]:
            return {"status":"unavailable","reason":"Selected test changed before isolated verification."}
        records={n:{"content":raw.decode("utf-8")} for n,raw in before.items()}
        edits={n:raw.decode("utf-8") for n,raw in after.items()}
        baseline="passed"
        try:gate.check({},records)
        except verification.AcceptanceFailure:baseline="failed_or_incomplete"
        try:
            gate.check(edits,records)
        except verification.AcceptanceFailure as exc:
            return {"status":"failed","baseline":baseline,"reason":str(exc)}
        return {"status":"passed","baseline":baseline}
    except (OSError,ValueError,RuntimeError,verification.subprocess.TimeoutExpired):
        return {"status":"unavailable","reason":"Local Docker image, test snapshot or isolated execution unavailable. Check prerequisites; no automatic installation or unverified write."}

def can_resume_review(receipt,chat,task,scope,target):
    if not isinstance(receipt,dict) or not scope.get("pinned") or scope.get("kind")!="local" or not scope.get("write"):
        return False
    if (receipt.get("chat")!=chat["id"] or receipt.get("objective")!=task or receipt.get("engine")!="aider"
        or receipt.get("status")!="blocked" or receipt.get("steps")!=[]
        or any(receipt.get("scope",{}).get(k)!=scope.get(k) for k in ("kind","root","target"))):
        return False
    report=receipt.get("editor_report",{})
    return (report.get("status")=="review_required" and report.get("changed_files")==[target]
            and report.get("semantic_review",{}).get("status") in ("unavailable","budget_exhausted")
            and report.get("syntax_checked") is True
            and report.get("patch_replay",{}).get("status")=="passed"
            and report.get("ruff",{}).get("status")=="no_new_critical_diagnostics"
            and bool(report.get("patch_sha256") and report.get("patch_path")))

def run(chat,task,scope,target,approve,event=lambda *_:None,stopped=lambda:False,
        pilot=aider_pilot.run_pilot,execute=agent_runtime.transport,resume=None,
        resume_pilot=aider_pilot.resume_review,preflight=preapply_test):
    """Route one focused local edit from ordinary chat, with an exact approval."""
    started=time.monotonic()
    run_id=uuid.uuid4().hex
    receipt={"version":1,"id":run_id,"chat":chat["id"],"scope":{"kind":"local","root":scope["root"],
        "target":scope["target"],"port":scope.get("port",0)},"objective":task,
        "status":"running","engine":"aider","access":agent_runtime.access_evidence(scope),
        "steps":[],"decision_errors":[],"budget_extensions":[],"suppressed":[]}
    def save():economy.atomic_write(agent_runtime.journal_path(run_id),json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
    save()
    report={};writes=0;commands=0;status="blocked";reason="Focused editing did not complete."
    def finish():
        receipt.update(status=status,stop_reason=reason if status!="done" else "",
            model_request_attempts=report.get("route_attempts",0),decision_budget=report.get("limits",{}).get("route_attempts",aider_pilot.MAX_ROUTE_ATTEMPTS),
            elapsed_seconds=round(time.monotonic()-started,2),editor_report=report)
        save()
        models=report.get("models",[])
        lines=["Execution status: "+status+" (model-reported completion is not independent verification).",
               "", "Engine: Aider (focused chat execution)", reason,
               "Verified file writes: "+str(writes)+"; successful approved commands: "+str(commands)+".",
               "Behavioral test: "+str(receipt.get("behavioral_test","not_run"))+".",
               "Model route attempts: "+str(report.get("route_attempts",0))+".",
               "Read-only references: "+(", ".join(report.get("reference_files",[])) or "none")+".",
               "Run ID: "+run_id]
        if report:
            if report.get("reused_saved_patch"):lines.append("Saved patch reused; no editing model was requested in this run.")
            rounds=report.get("rounds",[])
            outcome=rounds[-1].get("outcome","unknown") if rounds else "not_run"
            lines.append("Last editing outcome: "+outcome+"; successful editor responses: "+str(report.get("successful_editor_responses",0))+".")
            lines.append("Checks: syntax="+("passed" if report.get("syntax_checked") else "not_run")+
                "; Git="+report.get("patch_replay",{}).get("status","not_run")+
                "; Ruff="+report.get("ruff",{}).get("status","not_run")+
                "; schema contract="+report.get("schema_contract",{}).get("status","not_run")+
                "; independent review="+report.get("semantic_review",{}).get("status","not_run")+".")
            for finding in report.get("schema_contract",{}).get("findings",[]):
                lines.append("Missing schema property: "+finding["path"]+" / "+finding["schema"]+" / "+finding["key"])
            if report.get("preapply_test"):
                check=report["preapply_test"]
                lines.append("Isolated pre-apply test: "+check["status"]+"; baseline: "+check.get("baseline","not_run")+".")
                if check.get("environment")=="project_snapshot":
                    lines.append("Project test environment: restricted local Docker; cached dependencies: "+str(check.get("cached_image","unknown"))+".")
                    evidence=check.get("candidate_evidence",{})
                    if evidence:lines.append("Candidate tests: ran "+str(evidence["ran"])+", skipped "+str(evidence["skipped"])+", expected failures "+str(evidence["expected_failures"])+".")
            for failure in report.get("routing_failures",[]):
                lines.append("Routing failure ("+failure["stage"]+"): "+failure["model"]+" / "+failure["category"])
            for exhausted in report.get("routing_exhausted",[]):
                lines.append("Eligible providers ("+exhausted["stage"]+"): "+(", ".join(exhausted["eligible_providers"]) or "none")+
                    "; discovered: "+(", ".join(exhausted["discovered_providers"]) or "none")+
                    "; request-size-limited: "+(", ".join(exhausted["request_size_limited_providers"]) or "none")+
                    "; estimated input tokens: "+str(exhausted["estimated_input_tokens"])+".")
        if report.get("patch_path"):lines.append("Reviewable local patch: "+report["patch_path"])
        if receipt.get("review_findings"):
            lines.extend(["Independent review findings:"]+["- "+x for x in receipt["review_findings"]])
        return {"answer":"\n".join(lines),"status":status,"run_id":run_id,
                "steps":receipt["steps"],"model":models[-1] if models else "Studio/Aider"}
    try:
        if stopped():status="stopped";reason="Stopped before source selection.";return finish()
        if scope.get("kind")!="local" or not scope.get("write") or not scope.get("pinned"):
            raise ValueError("Aider chat edits require a pinned local write scope.")
        if not execute(scope,{"op":"probe"}).get("ok"):raise ValueError("Linked project changed; relink it.")
        root,_=aider_pilot.source_snapshot(scope["root"],[target])
        test=test_for(root,target,task,scope)
        if task_requests_test(task) and not test:
            report["preapply_test"]={"status":"unavailable","reason":"No authorized unambiguous existing test selected."}
            reason="No matching authorized test was found. Name an existing test_*.py file in the task."
            return finish()
        resuming_review = can_resume_review(resume,chat,task,scope,target)
        references = (resume["editor_report"]["reference_files"] if resuming_review
                      else references_for(root,target,task))
        if test and (root/"requirements.txt").exists():
            if test["argv"][1:3]!=["-m","unittest"]:
                raise ValueError("The project dependency environment currently supports unittest only.")
            event("context","Planning local project test snapshot and pinned dependencies")
            test["project_plan"]=verification.project_test_plan(root,target,test["path"])
            if test["project_plan"]["records"][test["path"]]["sha256"]!=test["sha256"]:
                raise ValueError("Selected test changed during project test planning.")
        captured=[]
        def capture(before,after):captured.append((before,after))
        if resuming_review:
            previous=resume["editor_report"]
            receipt["resumed_from"]=resume["id"]
            save()
            report,patch=resume_pilot(root,target,task,previous,event=event,stopped=stopped,candidate_sink=capture)
        else:
            event("context","Aider: focused chat edit with read-only dependencies")
            report,patch=pilot(root,[target],task,event=event,reference_names=references,
                               independent_review=not test,stopped=stopped,candidate_sink=capture)
        diagnostics=report.pop("editor_diagnostics",[])
        receipt["review_findings"]=[str(x)[:600] for d in diagnostics if isinstance(d,dict)
                                     for x in d.get("review_findings",[]) if isinstance(x,str)][:8]
        aider_pilot.save_proposal(report,patch)
        if stopped() or report.get("status")=="stopped":
            status="stopped";reason="Stopped before any original file was changed.";return finish()
        if report.get("schema_contract",{}).get("status")=="regression":
            reason="Proposed edit introduces missing schema properties; original source remains unchanged."
            return finish()
        required_review = "no_concerns_reported" if resuming_review or not test else "not_requested"
        if (report.get("status")!="proposal" or report.get("semantic_review",{}).get("status")!=required_review
            or report.get("patch_replay",{}).get("status")!="passed"
            or report.get("ruff",{}).get("status")!="no_new_critical_diagnostics"
            or report.get("syntax_checked") is not True or report.get("changed_files")!=[target]
            or len(captured)!=1 or not patch):
            rounds=report.get("rounds",[])
            outcome=rounds[-1].get("outcome") if rounds else None
            if outcome in ("routing_failed","no_model_response"):
                reason="The editor did not receive a usable model response for the current editing round. See routing diagnostics; original source was not changed."
            elif report.get("status")=="no_change":
                reason="The editor received responses but produced no actual code change. Original source was not changed."
            elif (report.get("semantic_review",{}).get("status") in ("unavailable","budget_exhausted")
                  and report.get("syntax_checked") is True and report.get("patch_replay",{}).get("status")=="passed"
                  and report.get("ruff",{}).get("status")=="no_new_critical_diagnostics" and patch):
                reason="Saved patch passed local checks, but independent review is unavailable. Original source was not changed. Send 'continue' in this chat to retry only review of the saved patch."
            else:
                reason="No candidate passed the required edit checks. Original source was not changed."
            reason+=" No fallback to the discovery agent."
            return finish()
        before,after=captured[0]
        if set(before)!={target,*references} or set(after)!={target} or before[target]==after[target]:
            raise ValueError("Candidate scope does not match the focused edit.")
        if aider_pilot.patch_bytes({target:before[target]},after)!=patch:
            raise ValueError("Candidate bytes do not match the independently replayed patch.")
        report["schema_contract"]=quality_tools.schema_contract_regressions(before,after)
        if report["schema_contract"]["status"]=="regression":
            reason="Proposed edit introduces missing schema properties; original source remains unchanged."
            return finish()
        # One explicit approval for exact patch and optional command. Nothing
        # model-generated is executed until approval; never approve a new scope.
        approval={"patch":patch.decode("utf-8"),"files":[target],"references":references,
                  "test_argv":test["argv"] if test else None,
                  "test_note":"Before any original write, the baseline and candidate will be checked in a local restricted Docker snapshot (no network). Only a passing candidate may be applied. Afterward the existing test runs with local project permissions." if test else
                  "No unambiguous authorized matching test found. Applying this patch does not establish behavioral correctness."}
        if test and "project_plan" in test:
            plan=test["project_plan"]
            approval["test_note"]=("Approve local isolated tests of "+str(len(plan["records"]))+
                " tracked text files. If not cached, Docker will install public PyPI wheels for these pinned packages (including their dependencies): "+
                ", ".join(plan["packages"])+". Only the package list enters the dependency build, never project source. "+
                "Baseline and candidate tests run offline with no original project mount. A passing candidate may be applied; no test code runs directly on the host.")
        if not approve(approval) or stopped():
            if stopped():status="stopped"
            reason="Reviewed patch was not approved; original source remains unchanged."
            return finish()
        if not execute(scope,{"op":"probe"}).get("ok"):raise ValueError("Linked project changed after review.")
        for name,raw in before.items():
            if aider_pilot.read_checked(root,name)!=raw:raise ValueError("Source changed after review; generate a new proposal.")
        guards={n:hashlib.sha256(raw).hexdigest() for n,raw in before.items()}
        if test:
            if hashlib.sha256(verification.read_project_file(root,test["path"])).hexdigest()!=test["sha256"]:
                raise ValueError("Selected test changed after review.")
            guards[test["path"]]=test["sha256"]
        if stopped():status="stopped";reason="Stopped before the approved write.";return finish()
        if test:
            event("context","Running approved isolated baseline and candidate tests before writing")
            report["preapply_test"]=preflight(root,before,after,test)
            save()
            if stopped():status="stopped";reason="Stopped after isolated tests, before the original write.";return finish()
            if report["preapply_test"].get("status")!="passed":
                reason="Isolated pre-apply test did not pass. "+report["preapply_test"].get("reason","")+" Original source was not changed."
                return finish()
            if not execute(scope,{"op":"probe"}).get("ok"):raise ValueError("Linked project changed during isolated verification.")
            if "project_plan" in test:
                if report["preapply_test"].get("environment")!="project_snapshot":
                    raise ValueError("Project environment verification evidence is missing.")
                verification.check_project_plan(root,test["project_plan"])
        step={"op":"patch","path":target,"state":"pending","approval":"reviewed_patch_once"}
        receipt["steps"].append(step);save()
        result=execute(scope,{"op":"apply_reviewed_candidate","path":target,"expected":guards[target],
                               "guards":guards,"text":after[target].decode("utf-8")})
        step.update(state="uncertain" if result.get("uncertain") else "finished",ok=bool(result.get("ok")),
                    verified=bool(result.get("verified")))
        if result.get("sha256"):step["sha256"]=result["sha256"]
        save()
        if not result.get("ok") or not result.get("verified"):
            status="uncertain" if result.get("uncertain") else "blocked"
            reason="Reviewed write was not verified. Inspect actual source before retrying."
            return finish()
        writes=1
        if stopped():status="stopped";reason="Stopped after the verified write, before tests. Changes remain.";return finish()
        if not test:
            reason="Reviewed patch applied and read back successfully, but no behavioral test ran. This is not a verified task completion."
            return finish()
        if "project_plan" in test:
            # The exact candidate already passed an offline test on a copied
            # project. Do not execute it with the host's unrestricted rights.
            try:verification.check_project_plan(root,test["project_plan"],after)
            except (OSError,ValueError):
                status="uncertain";reason="Project snapshot changed after write; isolated test evidence no longer matches final source."
                receipt["behavioral_test"]="passed_source_changed";return finish()
            receipt["behavioral_test"]="passed_isolated"
            status="done";reason="Approved candidate passed isolated project tests and the final source matched the tested snapshot. No host test was run."
            return finish()
        # The exact test bytes were guarded at apply; recheck before execution.
        if hashlib.sha256(verification.read_project_file(root,test["path"])).hexdigest()!=test["sha256"]:
            raise ValueError("Test changed before execution; do not run it automatically.")
        event("context","Running approved existing project test")
        check={"op":"command","state":"pending","approval":"reviewed_patch_once",
               "command_sha256":hashlib.sha256(json.dumps(test["argv"],ensure_ascii=False).encode()).hexdigest()}
        receipt["steps"].append(check);save()
        if test["approved_index"] is not None:
            result=execute(scope,{"op":"command","index":test["approved_index"]})
        else:
            result=execute({**scope,"commands":[test["argv"]]},{"op":"command","index":0})
        check.update(state="uncertain" if result.get("uncertain") else "finished",ok=bool(result.get("ok")),exit_code=result.get("exit_code"));save()
        commands=int(bool(result.get("ok")))
        if result.get("uncertain"):status="uncertain";reason="Test outcome uncertain; verified edit remains.";receipt["behavioral_test"]="uncertain"
        elif not test_evidence(result):reason="Existing project test failed or no passing test was observed; verified edit remains.";receipt["behavioral_test"]="failed_or_unverified"
        else:
            # Tests may themselves change source. A successful test is not a
            # verified final write if the candidate is no longer present.
            if aider_pilot.read_checked(root,target)!=after[target]:
                status="uncertain";reason="Test completed but the edited file changed afterward.";receipt["behavioral_test"]="passed_source_changed"
            else:
                status="done";reason="Reviewed change applied, verified by readback, and the approved existing test reported passing cases.";receipt["behavioral_test"]="passed"
        return finish()
    except (OSError,ValueError,RuntimeError) as exc:
        if receipt["steps"] and receipt["steps"][-1].get("state")=="pending":status="uncertain"
        reason="Focused editing stopped: "+(str(exc)[:300] if type(exc) is ValueError and not economy.SECRET.search(str(exc)) else "local execution or validation failed.")+" Check the saved receipt; no automatic replay."
        return finish()
