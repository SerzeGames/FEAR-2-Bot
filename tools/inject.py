"""Inject build/f2devkit.dll into the running FEAR2.exe (needs admin: FEAR2 runs elevated).

    python inject.py            relaunches itself elevated (UAC) if needed
"""
import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DLL = os.path.join(ROOT, "build", "f2devkit.dll")
LOGF = os.path.join(ROOT, "build", "inject.log")

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
k32.WriteProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
k32.CreateRemoteThread.restype = wt.HANDLE
k32.CreateRemoteThread.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ctypes.c_void_p]


def fear2_pid():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq FEAR2.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        parts = [p.strip('"') for p in line.split('","')]
        if parts and parts[0].lower() == "fear2.exe":
            return int(parts[1])
    return None


def loadlibrary_w_32():
    # address of LoadLibraryW in the 32-bit kernel32 of the target: ask a 32-bit helper is
    # overkill; use the SysWOW64 kernel32 export RVA + the base seen in the target.
    import pefile

    pe = pefile.PE(r"C:\Windows\SysWOW64\kernel32.dll")
    rva = next(e.address for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.name == b"LoadLibraryW")
    return rva


def module_base(h, name):
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    arr = (ctypes.c_void_p * 1024)()
    needed = wt.DWORD()
    psapi.EnumProcessModulesEx(h, arr, ctypes.sizeof(arr), ctypes.byref(needed), 1)
    for hm in arr[: needed.value // ctypes.sizeof(ctypes.c_void_p)]:
        buf = ctypes.create_unicode_buffer(260)
        psapi.GetModuleBaseNameW(h, ctypes.c_void_p(hm), buf, 260)
        if buf.value.lower() == name:
            return hm
    return None


def main():
    if not ctypes.windll.shell32.IsUserAnAdmin():
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, f'"{os.path.abspath(__file__)}"', None, 0)
        print("relaunched elevated, see", LOGF)
        return
    log = open(LOGF, "w")
    pid = fear2_pid()
    if not pid:
        log.write("FEAR2.exe not running\n")
        return
    h = k32.OpenProcess(0x1F0FFF, False, pid)
    base = module_base(h, "kernel32.dll")
    fn = base + loadlibrary_w_32()
    path = (DLL + "\0").encode("utf-16le")
    mem = k32.VirtualAllocEx(h, None, len(path), 0x3000, 0x04)
    k32.WriteProcessMemory(h, mem, path, len(path), None)
    th = k32.CreateRemoteThread(h, None, 0, ctypes.c_void_p(fn), ctypes.c_void_p(mem), 0, None)
    k32.WaitForSingleObject(th, 10000)
    code = wt.DWORD()
    k32.GetExitCodeThread(th, ctypes.byref(code))
    log.write(f"pid={pid} kernel32={base:#x} LoadLibraryW={fn:#x} module={code.value:#x}\n")


if __name__ == "__main__":
    main()
