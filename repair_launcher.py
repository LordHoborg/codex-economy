"""Stable launcher selecting a separately verified Studio release."""
import os
from pathlib import Path
import subprocess
import sys
from repair_manager import Manager

def main(argv=None):
    args=list(sys.argv[1:] if argv is None else argv)
    # The launcher is installed outside any model-editable candidate.
    manager=Manager(base=Path(__file__).resolve().parent)
    identifier=manager.active_id()
    root=manager.active_root()
    native=bool(args and args[0]=="--native")
    if native:args.pop(0)
    env=dict(os.environ,ECONOMY_REPAIR_BASE=str(manager.base))
    code=subprocess.call([sys.executable,str(root/("native_window.py" if native else "launch.py")),*args],env=env)
    if code and identifier:
        try:manager.rollback(True,expected=identifier)
        except (OSError,ValueError):pass
        # Do not silently retry or relaunch an already executed task.
        try:
            import tkinter as tk
            from tkinter import messagebox
            win=tk.Tk();win.withdraw()
            messagebox.showwarning("Economy Studio","Repaired Studio exited with an error. Rollback was requested for the next launch. No tasks were replayed.")
            win.destroy()
        except Exception:pass
    return code

if __name__=="__main__":raise SystemExit(main())
