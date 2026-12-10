"""Optional Docker-based acceptance gate for selected Python files."""
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import tokenize
import uuid

import economy
import workspace

class AcceptanceFailure(ValueError):
    """An actual acceptance test failure, distinct from Docker setup errors."""

class PythonGate:
    def __init__(self, root, names, image="python:3.12-slim", local_only=False, tests=None):
        self.root = Path(root).resolve(strict=True)
        if not names or len(names) > workspace.MAX_FILES or not all(
            Path(n).name.startswith("test_") and n.endswith(".py") for n in names
        ):
            raise ValueError("Select 1–5 trusted Python test_*.py files.")
        self.tests = workspace.snapshot(self.root, names) if tests is None else tests
        if set(self.tests)!=set(names):raise ValueError("Invalid isolated test snapshot.")
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_./:@-]{0,180}", image):
            raise ValueError("Invalid local Docker image reference.")
        self.image = image
        self.docker = shutil.which("docker")
        if not self.docker:
            raise ValueError("Docker is not installed; use manual verification.")
        self.prefix=[self.docker]
        if local_only:
            if os.environ.get("DOCKER_HOST") or os.environ.get("DOCKER_CONTEXT"):
                raise ValueError("Docker host/context override prevents verified local test execution.")
            def inspect(args):
                return subprocess.run([self.docker,*args],capture_output=True,text=True,
                                      encoding="utf-8",errors="replace",timeout=15,check=False)
            shown=inspect(["context","show"])
            context=shown.stdout.strip()
            if shown.returncode or not re.fullmatch(r"[A-Za-z0-9_.-]{1,120}",context):
                raise ValueError("Docker context unavailable.")
            endpoint=inspect(["context","inspect",context,"--format","{{.Endpoints.docker.Host}}"])
            if endpoint.returncode or not endpoint.stdout.strip().lower().startswith(("npipe:////./pipe/","unix:///")):
                raise ValueError("Docker context is not verified local.")
            self.prefix.extend(["--context",context])
            info=inspect(["--context",context,"info","--format","{{.OSType}}"])
            if info.returncode or info.stdout.strip().lower()!="linux":
                raise ValueError("Local Linux Docker engine is unavailable.")
        result = subprocess.run([*self.prefix, "image", "inspect", image], capture_output=True, timeout=15)
        if result.returncode:
            raise ValueError("Required trusted image is not installed. No automatic pull.")

    def check(self, edits, originals, timeout=45):
        if set(self.tests) & set(originals):
            raise ValueError("Acceptance tests cannot be edited by the model.")
        # Copy only the approved source and test snapshots, never the repository or home directory.
        with tempfile.TemporaryDirectory(prefix="economy-test-") as directory:
            root = Path(directory).resolve()
            root.chmod(0o755)
            if not set(edits).issubset(originals):raise ValueError("Isolated edit leaves the approved snapshot.")
            for name, record in {**originals, **self.tests}.items():
                path = workspace.safe_path(root, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(edits.get(name, record["content"]).encode("utf-8"))
                path.chmod(0o644)
            container = "economy-test-" + uuid.uuid4().hex
            command = [*self.prefix, "run", "--log-driver", "none", "--rm", "--name", container, "--pull", "never",
                       "--network", "none", "--read-only", "--cap-drop", "ALL",
                       "--security-opt", "no-new-privileges", "--pids-limit", "64",
                       "--memory", "512m", "--cpus", "1", "--user", "65534:65534",
                       "--tmpfs", "/tmp:rw,noexec,nosuid,size=128m",
                       "--env", "HOME=/tmp",
                       "--mount", "type=bind,source=" + str(root) + ",target=/workspace,readonly",
                       "--workdir", "/workspace", "--env", "PYTHONDONTWRITEBYTECODE=1",
                       "--entrypoint", "python", self.image, "-m", "unittest",
                       *[n[:-3].replace("/", ".") for n in self.tests]]
            try:
                # Keep test output local; only inspect its last 16 KB.
                # Docker's log driver is disabled; the attached process emits only to local temp files.
                with tempfile.TemporaryFile() as output:
                    result = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT, timeout=timeout)
                    output.seek(0, os.SEEK_END)
                    output.seek(max(0, output.tell() - 16000))
                    report = output.read(16000).decode("utf-8", errors="replace")
            except (OSError, subprocess.TimeoutExpired):
                raise ValueError("Acceptance test timed out or Docker failed.") from None
            finally:
                try:
                    subprocess.run([*self.prefix, "rm", "-f", container], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, timeout=10)
                except (OSError, subprocess.TimeoutExpired):
                    pass
            ran=re.search(r"\bRan ([1-9]\d*) tests?\b",report)
            skipped=re.search(r"\bskipped=(\d+)",report)
            expected=re.search(r"\bexpected failures=(\d+)",report)
            self.last_evidence={"ran":int(ran[1]) if ran else 0,
                                "skipped":int(skipped[1]) if skipped else 0,
                                "expected_failures":int(expected[1]) if expected else 0,
                                "exit_code":result.returncode}
            if (result.returncode != 0 or not ran or
                int(ran[1])<=sum(int(m[1]) for m in (skipped,expected) if m)):
                failed=re.findall(r"^(?:FAIL|ERROR): ([A-Za-z0-9_. ()-]{1,160})$",report,re.MULTILINE)[:10]
                names=", ".join(failed)
                raise AcceptanceFailure("Candidate failed the isolated acceptance tests."+
                                        (" Failing test identifiers: "+names if names else "")+
                                        " Raw logs remain local.")
            return edits


# Local test context is separate from the smaller model context. Never send
# these snapshots to an external model or mount the actual project.
PROJECT_FILE_LIMIT=256*1024
PROJECT_TOTAL_LIMIT=8*1024*1024
PROJECT_COUNT_LIMIT=256
PROJECT_EXTENSIONS={".py",".html",".css",".js",".sql",".txt"}
PROJECT_EXCLUDED={"data","uploads","media","backups","logs","dist","build","vendor","site-packages",
                  "secrets","credentials","venv","node_modules","__pycache__"}
BASE_IMAGE="python:3.12-slim"
PIN=re.compile(r"([A-Za-z0-9][A-Za-z0-9_.-]{0,80})==([0-9][A-Za-z0-9.!+_-]{0,60})")

def project_source_has_secret(text, python):
    matches = list(economy.SECRET.finditer(text))
    if not matches or not python:
        return bool(matches)
    try:
        tokens = {tok.start: tok for tok in tokenize.generate_tokens(io.StringIO(text).readline)}
    except (SyntaxError, tokenize.TokenError):
        return True

    def token_at(offset):
        line = text.count("\n", 0, offset) + 1
        start = text.rfind("\n", 0, offset) + 1
        return tokens.get((line, offset - start))

    for match in matches:
        # A dotted function call is executable source, not a credential
        # literal. Token positions keep the exemption out of strings/comments.
        call = re.fullmatch(r"[a-z_]+\s*([=:])\s*([a-z_]\w*(?:\.[a-z_]\w*)*)", match[0], re.I)
        if not call:
            return True
        separator = token_at(match.start() + call.start(1))
        value = token_at(match.start() + call.start(2))
        paren = token_at(match.end())
        if not (separator and separator.type == tokenize.OP and separator.string == call[1]
                and value and value.type == tokenize.NAME and paren and paren.string == "("):
            return True
    return False


def read_project_file(root,name):
    root=Path(root).resolve(strict=True)
    path=workspace.safe_path(root,name)
    cursor=root
    for part in Path(name).parts:
        if part.casefold() in PROJECT_EXCLUDED or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*",part):
            raise ValueError("Excluded project test path.")
        cursor=cursor/part
        if cursor.is_symlink() or (hasattr(cursor,"is_junction") and cursor.is_junction()):
            raise ValueError("Linked project test paths are not permitted.")
    if not path.is_file() or path.resolve(strict=True)!=path or path.stat().st_nlink!=1:
        raise ValueError("Project test input is not a regular unlinked file.")
    with path.open("rb") as stream:raw=stream.read(PROJECT_FILE_LIMIT+1)
    if len(raw)>PROJECT_FILE_LIMIT or b"\0" in raw:raise ValueError("Project test input exceeds its local text limit.")
    try:text=raw.decode("utf-8")
    except UnicodeError:raise ValueError("Project test input is not UTF-8.") from None
    if project_source_has_secret(text, path.suffix.lower() == ".py"):
        raise ValueError(f"Possible secret detected in project test input: {name}")
    return raw

def pinned_requirements(raw):
    pins={}
    for line in raw.decode("utf-8").splitlines():
        line=line.strip()
        if not line or line.startswith("#"):continue
        match=PIN.fullmatch(line)
        if not match:raise ValueError("Only simple exact PyPI pins are supported; no URLs or pip options.")
        key=re.sub(r"[-_.]+","-",match[1]).casefold()
        if key in pins:raise ValueError("Duplicate project package pin.")
        pins[key]=key+"=="+match[2]
    if not 1<=len(pins)<=40:raise ValueError("Select 1–40 pinned packages.")
    return sorted(pins.values())

def tracked_source_names(root):
    git=shutil.which("git")
    if not git:raise ValueError("Git is required for a bounded project test snapshot.")
    env={k:v for k,v in os.environ.items() if not k.upper().startswith("GIT_")}
    top=subprocess.run([git,"-C",str(root),"rev-parse","--show-toplevel"],env=env,capture_output=True,timeout=10)
    if top.returncode or Path(os.fsdecode(top.stdout.strip())).resolve()!=root:
        raise ValueError("Project test snapshot requires the linked Git repository root.")
    with tempfile.TemporaryFile() as output:
        run=subprocess.run([git,"-C",str(root),"ls-files","--cached","-z"],env=env,
                           stdout=output,stderr=subprocess.DEVNULL,timeout=15)
        output.seek(0)
        data=output.read(1024*1024+1)
    if run.returncode or len(data)>1024*1024:raise ValueError("Git source inventory exceeds the local test limit.")
    selected=[]
    for raw in data.split(b"\0"):
        if not raw:continue
        try:name=raw.decode("utf-8")
        except UnicodeError:continue
        p=Path(name)
        if (p.suffix.lower() not in PROJECT_EXTENSIONS or
            any(x.startswith(".") or x.casefold() in PROJECT_EXCLUDED or
                re.search(r"secret|credential|password|private[_-]?key|token",x,re.I)
                for x in p.parts)):continue
        if p.suffix.lower()==".txt" and not any(x.casefold() in ("templates","tests","fixtures") for x in p.parts[:-1]):continue
        selected.append(name)
    selected=sorted(set(selected))
    if len(selected)>PROJECT_COUNT_LIMIT:raise ValueError("Project test source exceeds 256 tracked text files.")
    return selected

def project_test_plan(root,target,test_path):
    root=Path(root).resolve(strict=True)
    raw=read_project_file(root,"requirements.txt")
    pins=pinned_requirements(raw)
    names=tracked_source_names(root)
    if target not in names or test_path not in names:
        raise ValueError("Target and selected test must be tracked by Git for project-environment verification.")
    records={};total=0
    for name in names:
        content=read_project_file(root,name)
        total+=len(content)
        if total>PROJECT_TOTAL_LIMIT:raise ValueError("Project test snapshot exceeds 8 MiB.")
        records[name]={"content":content.decode("utf-8"),"sha256":hashlib.sha256(content).hexdigest()}
    return {"records":records,"requirements_sha256":hashlib.sha256(raw).hexdigest(),
            "packages":pins,"test_path":test_path,"target":target,"bytes":total}

def check_project_plan(root,plan,overrides=None):
    overrides=overrides or {}
    if set(tracked_source_names(root))!=set(plan["records"]):raise ValueError("Project test source inventory changed; start a fresh test plan.")
    if hashlib.sha256(read_project_file(root,"requirements.txt")).hexdigest()!=plan["requirements_sha256"]:
        raise ValueError("Project requirements changed; start a fresh test plan.")
    for name,record in plan["records"].items():
        expected=hashlib.sha256(overrides[name]).hexdigest() if name in overrides else record["sha256"]
        if hashlib.sha256(read_project_file(root,name)).hexdigest()!=expected:
            raise ValueError("Project test input changed; start a fresh test plan.")

def _inspect_image(prefix,image):
    result=subprocess.run([*prefix,"image","inspect","--format","{{.Id}}",image],
                          capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=15)
    value=result.stdout.strip()
    return value if result.returncode==0 and re.fullmatch(r"sha256:[a-f0-9]{64}",value) else None

def dependency_image(gate,packages):
    """Only build after explicit approval. The context contains no project
    source, project Dockerfile, user credentials or custom package indexes."""
    base_id=_inspect_image(gate.prefix,BASE_IMAGE)
    if not base_id:raise ValueError("Required local Python base image is missing.")
    recipe=(
        "FROM "+BASE_IMAGE+"\n"
        "COPY requirements.txt /tmp/studio-requirements.txt\n"
        "RUN python -m pip --isolated install --disable-pip-version-check --no-input "
        "--only-binary=:all: --index-url https://pypi.org/simple --no-cache-dir "
        "-r /tmp/studio-requirements.txt && python -m pip check && rm /tmp/studio-requirements.txt\n"
    )
    text="\n".join(packages)+"\n"
    if pinned_requirements(text.encode())!=packages:raise ValueError("Invalid dependency build plan.")
    key=hashlib.sha256((base_id+"\n"+recipe+text).encode()).hexdigest()
    tag="economy-studio-test:"+key[:32]
    image=_inspect_image(gate.prefix,tag)
    def matching():
        label=subprocess.run([*gate.prefix,"image","inspect","--format",'{{index .Config.Labels "org.economy-studio.requirements"}}',tag],
                             capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=15)
        return label.returncode==0 and label.stdout.strip()==key
    if image:
        if not matching():raise ValueError("Cached test image has an unexpected identity; do not use it.")
        return image,True
    with tempfile.TemporaryDirectory(prefix="economy-dependencies-") as directory:
        root=Path(directory)
        (root/"Dockerfile").write_text(recipe,encoding="utf-8")
        (root/"requirements.txt").write_text(text,encoding="utf-8")
        with tempfile.TemporaryFile() as output:
            # docker build uses the current context's default builder, not
            # an inherited custom Buildx/BuildKit endpoint.
            env={k:v for k,v in os.environ.items() if k.upper() not in
                 {"BUILDX_BUILDER","BUILDKIT_HOST","DOCKER_HOST","DOCKER_CONTEXT","DOCKER_BUILDKIT"}}
            result=subprocess.run([*gate.prefix,"build","--pull=false","--label",
                                   "org.economy-studio.requirements="+key,"-t",tag,str(root)],
                                  env=env,stdout=output,stderr=subprocess.STDOUT,timeout=300)
    image=_inspect_image(gate.prefix,tag)
    if result.returncode or not image or not matching() or _inspect_image(gate.prefix,BASE_IMAGE)!=base_id:
        raise ValueError("Dependency image build failed or base image changed; exact public wheels may be unavailable.")
    return image,False

def run_project_tests(root,before,after,test):
    plan=test["project_plan"]
    try:
        check_project_plan(root,plan)
        if any(plan["records"].get(n,{}).get("sha256")!=hashlib.sha256(raw).hexdigest() for n,raw in before.items()):
            raise ValueError("Editor and project test snapshots differ.")
        selected={test["path"]:plan["records"][test["path"]]}
        gate=PythonGate(root,[test["path"]],local_only=True,tests=selected)
        gate.image,cached=dependency_image(gate,plan["packages"])
        records={n:r for n,r in plan["records"].items() if n!=test["path"]}
        edits={n:raw.decode("utf-8") for n,raw in after.items()}
        baseline="passed"
        try:gate.check({},records,timeout=120)
        except AcceptanceFailure:baseline="failed_or_incomplete"
        base_evidence=dict(gate.last_evidence)
        try:gate.check(edits,records,timeout=120)
        except AcceptanceFailure as exc:
            return {"status":"failed","baseline":baseline,"baseline_evidence":base_evidence,
                    "candidate_evidence":dict(gate.last_evidence),"environment":"project_snapshot",
                    "cached_image":cached,"reason":str(exc)}
        check_project_plan(root,plan)
        return {"status":"passed","baseline":baseline,"baseline_evidence":base_evidence,
                "candidate_evidence":dict(gate.last_evidence),"environment":"project_snapshot",
                "cached_image":cached,"files":len(plan["records"])}
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:
        reason=str(exc) if type(exc) is ValueError and not economy.SECRET.search(str(exc)) else "Local project test environment unavailable or timed out."
        return {"status":"unavailable","environment":"project_snapshot","reason":reason[:300]}
