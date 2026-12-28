"""Optional Linux/POSIX interactive smoke tests using a real pseudo-terminal."""
import errno
import fcntl
import os
import pty
import select
import struct
import subprocess
import sys
import termios
import time
from pathlib import Path

class Session:
    def __init__(self,*args):
        self.master,slave=pty.openpty()
        fcntl.ioctl(slave,termios.TIOCSWINSZ,struct.pack("HHHH",25,80,0,0))
        self.proc=subprocess.Popen([sys.executable,"frontier.py","--seed","42","--graphics","ascii",*args],
                                   stdin=slave,stdout=slave,stderr=slave)
        os.close(slave)
        self.data=b""
    def wait(self,fragment,timeout=4):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if fragment in self.data:
                pos=self.data.index(fragment)+len(fragment)
                self.data=self.data[pos:]
                return
            if select.select([self.master],[],[],0.05)[0]:
                try:self.data+=os.read(self.master,65536)
                except OSError as e:
                    if e.errno==errno.EIO:break
                    raise
        raise AssertionError(f"Not seen: {fragment!r}; output tail: {self.data[-300:]!r}")
    def send(self,key):
        self.data=b""
        os.write(self.master,key)
    def close(self):
        if self.proc.poll() is None:
            try:self.send(b"q")
            except OSError:pass
            try:self.proc.wait(timeout=2)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
        os.close(self.master)
        assert self.proc.returncode==0, self.proc.returncode

def main():
    save=Path("FRONTIER.DAT")
    before=save.read_bytes() if save.exists() else None
    s=Session("--practice-combat")
    try:
        s.wait(b"DRILL Press W to start")
        s.send(b"W")
        s.wait(b"Wrecks:1")
        s.send(b"w")
        s.wait(b"Wrecks:0")
        # A must fire, not open the chart.
        s.send(b"a")
        s.wait(b"DRILL WASD:fire")
        s.send(b"v");s.wait(b"EXPEDITION CHART")
        s.send(b"\t");s.wait(b"DRILL WASD:fire")
        print("PASS: uppercase W, visible wreck, second W clears, A does not open chart, V/Tab map.")
    finally:s.close()
    s=Session("--practice-combat")
    try:
        s.wait(b"DRILL Press W to start")
        s.send(b"w")
        s.wait(b"Wrecks:1")
        s.wait(b"Falling wreckage destroyed your craft.")
        print("PASS: ignoring a falling wreck destroys the ship in normal mode.")
    finally:s.close()
    s=Session("--practice-combat","--angled-fire")
    try:
        s.wait(b"DRILL Press W to start")
        s.send(b"w")
        s.wait(b"ANGLED")
        s.wait(b"Wrecks:1")
        print("PASS: optional forward-angled W mode produces an actual enemy wreck.")
    finally:s.close()
    after=save.read_bytes() if save.exists() else None
    assert before==after
    print("PASS: actual practice sessions left FRONTIER.DAT untouched.")

if __name__=="__main__":
    main()
