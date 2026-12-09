"""Install the Windows desktop app for the current user without admin rights."""
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import venv
import app_icon
import economy

FILES = ("economy.py","smart.py","workspace.py","studio.py","verification.py",
         "history.py","codex_reader.py","integrations.py","native_runtime.py","tool_gateway.py","chat_queue.py","agent_runtime.py","aider_pilot.py","chat_editor.py","quality_tools.py","project_index.py","desktop.py","ui_page.py",
         "streaming.py","connections.py","profiles.py","preferences.py","usage.py","app_icon.py","native_window.py","launch.py","install_desktop.py",
         "README.md","LICENSE","pyproject.toml","repair_manager.py","repair_launcher.py","Repair Studio.cmd")

TOOL_PACKAGES=("aider-chat==0.84.0","ruff==0.11.13","ast-grep-cli==0.51.3")
TOOL_EXECUTABLES=("aider.exe","ruff.exe","ast-grep.exe")
TEST_IMAGE="python:3.12-slim"

def installer_env():
    # Keep network/proxy and OS settings, not loaded inference credentials or
    # caller-selected pip configuration that could change the package source.
    env={k:v for k,v in os.environ.items()
         if not re.search(r"API[_-]?KEY|TOKEN|PASSWORD|SECRET|CREDENTIAL",k,re.I)
         and not k.upper().startswith("PIP_")}
    env["PIP_CONFIG_FILE"]=os.devnull
    return env

def install_packages(python,packages):
    subprocess.run([str(python),"-m","pip","--isolated","--disable-pip-version-check",
                    "--no-input","install","--index-url","https://pypi.org/simple",
                    "--retries","2","--timeout","30",*packages],
                   env=installer_env(),timeout=1200,check=True)

def ensure_tool_environment(state):
    """Reuse the stable tool-env path; never erase state or existing tools."""
    tool_env=Path(state)/"tool-env"
    python=tool_env/"Scripts"/"python.exe"
    if not python.is_file():
        print("Creating the separate coding-tool environment...",flush=True)
        venv.EnvBuilder(with_pip=True).create(tool_env)
    check_version="import sys; sys.exit(0 if sys.version_info[:2] in ((3,11),(3,12)) else 1)"
    check=subprocess.run([str(python),"-c",check_version],env=installer_env(),
                         timeout=30,check=False)
    if check.returncode:
        raise RuntimeError("The existing tool environment needs Python 3.11 or 3.12. Its files have been preserved; repair the tool environment before updating.")
    print("Installing or updating Aider, Ruff and ast-grep to the tested versions...",flush=True)
    install_packages(python,TOOL_PACKAGES)
    subprocess.run([str(python),"-m","pip","--isolated","check"],
                   env=installer_env(),timeout=120,check=True)
    for name in TOOL_EXECUTABLES:
        if not (tool_env/"Scripts"/name).is_file():
            raise RuntimeError("A required coding-tool executable is missing after installation: "+name)
    print("Coding tools are installed and dependency checks passed.",flush=True)
    return tool_env

def prepare_test_image():
    """Only prepare the official test image on a running local Linux engine.

    Never install Docker Desktop, change engine configuration, start a daemon,
    modify remote contexts or upgrade a user's existing image automatically.
    """
    docker=shutil.which("docker")
    if not docker:
        return "Docker is not installed. Optional isolated acceptance tests are unavailable."
    env=installer_env()
    # Do not let inherited host variables redirect this installer to a remote engine.
    if env.get("DOCKER_HOST") or env.get("DOCKER_CONTEXT"):
        return "A Docker host/context override is set; image preparation skipped."
    def call(args,timeout=20):
        return subprocess.run([docker,*args],env=env,capture_output=True,
                              text=True,encoding="utf-8",errors="replace",
                              timeout=timeout,check=False)
    try:
        shown=call(["context","show"])
        context=shown.stdout.strip()
        if shown.returncode or not re.fullmatch(r"[A-Za-z0-9_.-]{1,120}",context):
            return "Cannot verify the active Docker context; image preparation skipped."
        inspected=call(["context","inspect",context,"--format","{{.Endpoints.docker.Host}}"])
        endpoint=inspected.stdout.strip().lower()
        if inspected.returncode or not endpoint.startswith(("npipe:////./pipe/","unix:///")):
            return "Docker context is not verified local; image preparation skipped."
        prefix=["--context",context]
        info=call([*prefix,"info","--format","{{.OSType}}"])
        if info.returncode or info.stdout.strip().lower()!="linux":
            return "Docker Linux engine is not running. Start Docker Desktop in Linux container mode and rerun the installer for the optional test image."
        if call([*prefix,"image","inspect",TEST_IMAGE]).returncode==0:
            return "Existing Docker acceptance-test image is ready."
        print("Downloading the missing official Docker acceptance-test image...",flush=True)
        result=call([*prefix,"pull",TEST_IMAGE],timeout=600)
        if result.returncode==0 and call([*prefix,"image","inspect",TEST_IMAGE]).returncode==0:
            return "Docker acceptance-test image is ready."
        return "Docker image could not be prepared; editing tools remain installed."
    except (OSError,subprocess.TimeoutExpired):
        return "Docker image preparation was unavailable or timed out; editing tools remain installed."

def install():
    if sys.platform != "win32" or sys.version_info[:2] not in ((3,11),(3,12)):
        raise RuntimeError("Windows and Python 3.11 or 3.12 are required for this tested installer.")
    source = Path(__file__).resolve().parent
    destination = Path(os.environ["LOCALAPPDATA"]) / "EconomyStudio"
    # Prepare the heavier optional editor dependencies before replacing any
    # installed application files. A failed download leaves the prior code intact.
    ensure_tool_environment(economy.state_dir())
    destination.mkdir(parents=True, exist_ok=True)
    envdir = destination / "venv"
    if not (envdir / "Scripts" / "python.exe").is_file():
        print("Creating an isolated Python environment...", flush=True)
        venv.EnvBuilder(with_pip=True).create(envdir)
    python = envdir / "Scripts" / "python.exe"
    print("Installing desktop dependencies from PyPI...", flush=True)
    install_packages(python,("pywebview>=5.4,<7","keyring>=25,<26"))
    print("Copying application files...", flush=True)
    for name in FILES:
        src = source / name
        dst = destination / name
        if src.resolve() != dst.resolve():
            shutil.copy2(src,dst)
    # Bundle the unchanged trusted tests used by the independent repair gate.
    (destination/"tests").mkdir(exist_ok=True)
    for test in (source/"tests").glob("*.py"):
        if test.name.startswith("test_") or test.name=="browser_smoke.py":
            dst=destination/"tests"/test.name
            if test.resolve()!=dst.resolve():shutil.copy2(test,dst)
    app_icon.write_icon(destination/"EconomyStudio.ico")
    # Use environment values rather than interpolating paths into a PowerShell command.
    env = dict(os.environ, ECONOMY_INSTALL_PATH=str(destination))
    ps = r'''
$ErrorActionPreference = 'Stop'
$root = $env:ECONOMY_INSTALL_PATH
$ws = New-Object -ComObject WScript.Shell
$start = [Environment]::GetFolderPath('Programs')
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
foreach ($dir in @($start,$desktop)) {
  if ($dir -and (Test-Path -LiteralPath $dir)) {
    $link = $ws.CreateShortcut((Join-Path $dir 'Economy Studio.lnk'))
    $link.TargetPath = Join-Path $root 'venv\Scripts\pythonw.exe'
    $link.Arguments = '"' + (Join-Path $root 'repair_launcher.py') + '" --native'
    $link.WorkingDirectory = $root
    $link.Description = 'Economy Studio - local AI coding workspace'
    $link.IconLocation = (Join-Path $root 'EconomyStudio.ico') + ',0'
    $link.Save()
    $repair = $ws.CreateShortcut((Join-Path $dir 'Repair Economy Studio.lnk'))
    $repair.TargetPath = Join-Path $root 'venv\Scripts\pythonw.exe'
    $repair.Arguments = '"' + (Join-Path $root 'repair_manager.py') + '" gui'
    $repair.WorkingDirectory = $root
    $repair.IconLocation = (Join-Path $root 'EconomyStudio.ico') + ',0'
    $repair.Save()
  }
}
'''
    subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",ps],
                   env=env,check=True)
    print(prepare_test_image(),flush=True)
    if not shutil.which("git"):
        print("Git is not on PATH. Optional independent patch replay and the live benchmark need an existing Git installation.",flush=True)
    print("Installed. Open Economy Studio from the Start menu or desktop.")
    print("Your existing conversation database and provider settings were not changed.")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(install())
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print("Installation failed: "+str(exc),file=sys.stderr)
        raise SystemExit(1)
