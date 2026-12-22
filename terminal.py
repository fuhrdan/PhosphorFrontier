import os, sys, select

PALETTES = {'default': '', 'green': '\x1b[92m', 'amber': '\x1b[93m', 'white': '\x1b[97m', 'cyan': '\x1b[96m'}

class Terminal:
    """ANSI rendering with Windows console VT activation and POSIX cbreak input."""
    def __init__(self,palette="default"):
        self.color=PALETTES[palette]
        self.windows=os.name=="nt"
        self.old_mode=None
        self.old_term=None
        self.buffer=b""

    def __enter__(self):
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            raise RuntimeError("Run the game in an interactive terminal (Command Prompt, PowerShell or Windows Terminal).")
        if self.windows:
            import ctypes
            self.kernel=ctypes.windll.kernel32
            self.kernel.GetStdHandle.restype=ctypes.c_void_p
            self.handle=self.kernel.GetStdHandle(-11)
            mode=ctypes.c_uint()
            if not self.kernel.GetConsoleMode(ctypes.c_void_p(self.handle),ctypes.byref(mode)):
                raise RuntimeError("Windows console mode is unavailable; use Windows Terminal.")
            self.old_mode=mode.value
            if not self.kernel.SetConsoleMode(ctypes.c_void_p(self.handle),mode.value|4):
                raise RuntimeError("Cannot enable ANSI rendering; use Windows Terminal.")
        else:
            import termios,tty
            self.old_term=termios.tcgetattr(sys.stdin.fileno())
            tty.setcbreak(sys.stdin.fileno())
        sys.stdout.write("\x1b[?1049h\x1b[?7l\x1b[?25l\x1b[2J\x1b[H"+self.color)
        sys.stdout.flush()
        return self

    def __exit__(self,*exc):
        sys.stdout.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()
        if self.windows and self.old_mode is not None:
            import ctypes
            self.kernel.SetConsoleMode(ctypes.c_void_p(self.handle),self.old_mode)
        elif self.old_term is not None:
            import termios
            termios.tcsetattr(sys.stdin.fileno(),termios.TCSADRAIN,self.old_term)

    def show(self,frame):
        # Position each row directly; wrap disabled to avoid scrolling.
        data=self.color+"".join(f"\x1b[{i+1};1H"+row for i,row in enumerate(frame.splitlines()))
        sys.stdout.write(data)
        sys.stdout.flush()

    def keys(self):
        if self.windows:
            import msvcrt
            keys=[]
            while msvcrt.kbhit():
                c=msvcrt.getwch()
                if c in ("\x00","\xe0"):
                    keys.append({"H":"up","P":"down","K":"left","M":"right"}.get(msvcrt.getwch(),""))
                else:
                    keys.append(map_key(c))
            return keys
        while select.select([sys.stdin],[],[],0)[0]:
            part=os.read(sys.stdin.fileno(),512)
            if not part:
                break
            self.buffer+=part
        keys=[]
        while self.buffer:
            if self.buffer.startswith(b"\x1b["):
                if len(self.buffer)<3:
                    break
                code=self.buffer[2:3]
                self.buffer=self.buffer[3:]
                keys.append({b"A":"up",b"B":"down",b"C":"right",b"D":"left"}.get(code,""))
            elif self.buffer[0]==27:
                if len(self.buffer)==1:
                    self.buffer=b""
                    keys.append("esc")
                else:
                    self.buffer=self.buffer[1:]
            else:
                b=self.buffer[:1]
                self.buffer=self.buffer[1:]
                keys.append(map_key(b.decode("ascii",errors="ignore")))
        return keys



def map_key(c):
    return {"\x1b":"esc","\r":"enter","\n":"enter"," ":"space","\t":"tab"}.get(c,c.lower())
