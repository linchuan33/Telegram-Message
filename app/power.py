import sys
import subprocess
class Power:
    def __init__(self): self.proc=None; self.active=False
    def set(self,enabled):
        if enabled==self.active: return
        if sys.platform=='win32':
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000003 if enabled else 0x80000000)
        elif sys.platform=='darwin':
            if enabled: self.proc=subprocess.Popen(['/usr/bin/caffeinate','-i'])
            elif self.proc: self.proc.terminate(); self.proc=None
        self.active=enabled
