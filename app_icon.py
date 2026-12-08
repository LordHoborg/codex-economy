"""Small original Economy Studio icon; deterministic stdlib PNG/ICO generator."""
import struct
import zlib
from pathlib import Path

def png_chunk(kind,payload):
    return struct.pack(">I",len(payload))+kind+payload+struct.pack(">I",zlib.crc32(kind+payload)&0xffffffff)

def rounded(x,y,left,top,right,bottom,r):
    cx=max(left+r,min(right-r,x))
    cy=max(top+r,min(bottom-r,y))
    return (x-cx)**2+(y-cy)**2<=r*r

def pixel(x,y):
    if not rounded(x,y,0.055,0.055,0.945,0.945,0.19):
        return 0,0,0,0
    # Deep indigo tile, light geometric E, mint efficiency marker.
    bg=(int(30+15*(1-y)),int(40+19*(1-y)),int(70+32*(1-y)),255)
    if rounded(x,y,0.255,0.247,0.365,0.751,0.035) or rounded(x,y,0.28,0.247,0.711,0.355,0.035) or rounded(x,y,0.28,0.446,0.61,0.554,0.035) or rounded(x,y,0.28,0.643,0.711,0.751,0.035):
        return 221,231,255,255
    if rounded(x,y,0.672,0.442,0.791,0.561,0.04):
        return 105,226,176,255
    return bg

def png(size):
    raw=bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            samples=[pixel((x+dx)/size,(y+dy)/size) for dx in (.25,.75) for dy in (.25,.75)]
            a=sum(p[3] for p in samples)
            raw.extend([round(sum(p[c]*p[3] for p in samples)/a) if a else 0 for c in range(3)]+[round(a/4)])
    return b"\x89PNG\r\n\x1a\n"+png_chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,6,0,0,0))+png_chunk(b"IDAT",zlib.compress(raw,9))+png_chunk(b"IEND",b"")

def ico():
    images=[(n,png(n)) for n in (16,32,48,64,128,256)]
    offset=6+16*len(images)
    header=struct.pack("<HHH",0,1,len(images))
    for n,data in images:
        header+=struct.pack("<BBBBHHII",n%256,n%256,0,0,1,32,len(data),offset)
        offset+=len(data)
    return header+b"".join(data for _,data in images)

def write_icon(path):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.is_symlink():
        raise ValueError("Refusing symlinked app icon.")
    if not path.exists() or path.stat().st_size<100:
        path.write_bytes(ico())
    return path

def windows_app_id():
    import sys
    if sys.platform=="win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("EconomyStudio.LocalWorkspace")
        except Exception:
            pass

def windows_window_icon(path):
    """Best-effort native title/taskbar icon for this process only."""
    import sys
    if sys.platform!="win32":
        return []
    import ctypes
    from ctypes import wintypes as w
    import os
    user=ctypes.windll.user32
    handles=[]
    user.LoadImageW.argtypes=[w.HINSTANCE,w.LPCWSTR,w.UINT,ctypes.c_int,ctypes.c_int,w.UINT]
    user.LoadImageW.restype=w.HANDLE
    user.GetWindowThreadProcessId.argtypes=[w.HWND,ctypes.POINTER(w.DWORD)]
    user.GetWindowTextW.argtypes=[w.HWND,w.LPWSTR,ctypes.c_int]
    user.SendMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
    user.SendMessageW.restype=w.LPARAM
    callback_type=ctypes.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    @callback_type
    def visit(hwnd,_):
        pid=w.DWORD()
        user.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
        if pid.value!=os.getpid():
            return True
        title=ctypes.create_unicode_buffer(256)
        user.GetWindowTextW(hwnd,title,256)
        if title.value!="Economy Studio":
            return True
        for kind,size in ((0,16),(1,32)):
            handle=user.LoadImageW(None,str(path),1,size,size,0x10)
            if handle:
                handles.append(handle)
                user.SendMessageW(hwnd,0x80,kind,handle)
        return True
    user.EnumWindows.argtypes=[callback_type,w.LPARAM]
    user.EnumWindows(visit,0)
    return handles

def release_windows_icons(handles):
    if handles:
        import ctypes
        from ctypes import wintypes as w
        ctypes.windll.user32.DestroyIcon.argtypes=[w.HANDLE]
        for handle in handles:
            ctypes.windll.user32.DestroyIcon(handle)
