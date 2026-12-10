"""Optional Docker-based acceptance gate for selected Python files."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import uuid

import workspace

class AcceptanceFailure(ValueError):
    """An actual acceptance test failure, distinct from Docker setup errors."""

class PythonGate:
    def __init__(self, root, names, image="python:3.12-slim", local_only=False):
        self.root = Path(root).resolve(strict=True)
        if not names or len(names) > workspace.MAX_FILES or not all(
            Path(n).name.startswith("test_") and n.endswith(".py") for n in names
        ):
            raise ValueError("Select 1–5 trusted Python test_*.py files.")
        self.tests = workspace.snapshot(self.root, names)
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

    def check(self, edits, originals):
        if set(self.tests) & set(originals):
            raise ValueError("Acceptance tests cannot be edited by the model.")
        # Copy only the approved source and test snapshots, never the repository or home directory.
        with tempfile.TemporaryDirectory(prefix="economy-test-") as directory:
            root = Path(directory).resolve()
            root.chmod(0o755)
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
                       "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
                       "--mount", "type=bind,source=" + str(root) + ",target=/workspace,readonly",
                       "--workdir", "/workspace", "--env", "PYTHONDONTWRITEBYTECODE=1",
                       "--entrypoint", "python", self.image, "-m", "unittest",
                       *[n[:-3].replace("/", ".") for n in self.tests]]
            try:
                # Keep test output local; only inspect its last 16 KB.
                # Docker's log driver is disabled; the attached process emits only to local temp files.
                with tempfile.TemporaryFile() as output:
                    result = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT, timeout=45)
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
            if (result.returncode != 0 or not ran or
                int(ran[1])<=sum(int(m[1]) for m in (skipped,expected) if m)):
                failed=re.findall(r"^(?:FAIL|ERROR): ([A-Za-z0-9_. ()-]{1,160})$",report,re.MULTILINE)[:10]
                names=", ".join(failed)
                raise AcceptanceFailure("Candidate failed the isolated acceptance tests."+
                                        (" Failing test identifiers: "+names if names else "")+
                                        " Raw logs remain local.")
            return edits
