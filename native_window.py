"""Native OS window for the local Studio server; no JS-to-Python bridge."""
import sys
import threading
import economy
import app_icon
from pathlib import Path

def launch():
    import desktop
    try:
        import webview
    except ImportError:
        raise RuntimeError("Desktop dependencies are missing. Run Install Studio.cmd on Windows or install the desktop extra.") from None
    icon=app_icon.write_icon(economy.state_dir()/"EconomyStudio.ico")
    app_icon.windows_app_id()
    handles=[]
    with desktop.make_server() as server:
        url = "http://" + server.host + "/#" + server.token
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            # Use the modern native engine; do not silently fall back to Internet Explorer.
            webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
            window=webview.create_window("Economy Studio", url=url, width=1280, height=860,
                                  min_size=(760, 550), text_select=True)
            if sys.platform=="win32":
                def on_shown():
                    try:
                        handles.extend(app_icon.windows_window_icon(icon))
                    except Exception:
                        pass
                window.events.shown += on_shown
            options={}
            if sys.platform.startswith("linux"):
                png=icon.with_suffix(".png")
                if not png.exists():
                    png.write_bytes(app_icon.png(128))
                options["icon"]=str(png)
            webview.start(gui="edgechromium" if sys.platform=="win32" else None,
                          debug=False, private_mode=True, **options)
        finally:
            server.shutdown()
            worker.join(timeout=3)
            app_icon.release_windows_icons(handles)
    return 0

def main():
    try:
        return launch()
    except Exception as exc:
        # Keep errors visible even when launched from pythonw without a console.
        message = "Economy Studio could not open. " + str(exc)
        try:
            import tkinter
            from tkinter import messagebox
            root = tkinter.Tk()
            root.withdraw()
            messagebox.showerror("Economy Studio", message)
            root.destroy()
        except Exception:
            pass
        if sys.stderr:
            print(message, file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
