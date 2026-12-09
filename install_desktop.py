"""Install the Windows desktop app for the current user without admin rights."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv
import app_icon

FILES = ("economy.py","smart.py","workspace.py","studio.py","verification.py",
         "history.py","codex_reader.py","integrations.py","native_runtime.py","tool_gateway.py","chat_queue.py","agent_runtime.py","aider_pilot.py","quality_tools.py","project_index.py","desktop.py","ui_page.py",
         "streaming.py","connections.py","profiles.py","preferences.py","usage.py","app_icon.py","native_window.py","launch.py","install_desktop.py",
         "README.md","LICENSE","pyproject.toml","repair_manager.py","repair_launcher.py","Repair Studio.cmd")

def install():
    if sys.platform != "win32" or sys.version_info < (3,11):
        raise RuntimeError("Windows and Python 3.11+ are required for this installer.")
    source = Path(__file__).resolve().parent
    destination = Path(os.environ["LOCALAPPDATA"]) / "EconomyStudio"
    destination.mkdir(parents=True, exist_ok=True)
    envdir = destination / "venv"
    if not (envdir / "Scripts" / "python.exe").is_file():
        print("Creating an isolated Python environment...", flush=True)
        venv.EnvBuilder(with_pip=True).create(envdir)
    python = envdir / "Scripts" / "python.exe"
    print("Installing desktop dependencies from PyPI...", flush=True)
    subprocess.run([str(python), "-m", "pip", "--isolated", "install",
                    "pywebview>=5.4,<7", "keyring>=25,<26"], check=True)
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
    print("Installed. Open Economy Studio from the Start menu or desktop.")
    print("Your existing conversation database and provider settings were not changed.")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(install())
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print("Installation failed: "+str(exc),file=sys.stderr)
        raise SystemExit(1)
