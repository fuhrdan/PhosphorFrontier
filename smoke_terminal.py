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
from frontier import tick_interval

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

def speed_smoke():
    results={}
    for percent in (50,100,200,400):
        s=Session("--practice-shots","-speed",str(percent))
        try:
            s.wait(b"DRILL W:curve up")
            s.send(b"w")
            s.wait(b"=+O=>.-")
            start=time.monotonic()
            s.wait(b"\x1b[8;1H"+b" "*42+b"/")
            elapsed=time.monotonic()-start
            expected=4*tick_interval(percent)
            assert abs(elapsed-expected)<max(.075,expected*.25),(percent,elapsed,expected)
            results[percent]=elapsed
            print(f"PASS: {percent}% actual 4-tick projectile interval {elapsed:.3f}s (target {expected:.3f}s).")
        finally:s.close()
    assert results[50]>results[100]>results[200]>results[400],results
    s=Session("--practice-shots","-speed","1")
    try:
        s.wait(b"DRILL W:curve up")
        # Idle mode starts immediately. During the long first tick, pause
        # and quit still respond without waiting almost twelve seconds.
        start=time.monotonic()
        s.send(b"w")
        s.wait(b"=+O=>.-",timeout=1)
        assert time.monotonic()-start<1
        s.send(b"p")
        s.wait(b"Paused. Press P to resume.",timeout=1)
        start=time.monotonic()
        s.send(b"q")
        s.proc.wait(timeout=1)
        assert time.monotonic()-start<1
        print("PASS: 1% speed starts the drill, pauses, and quits responsively.")
    finally:s.close()

def main():
    save=Path("FRONTIER.DAT")
    before=save.read_bytes() if save.exists() else None
    s=Session("--practice-combat")
    try:
        s.wait(b"DRILL W:curve up")
        s.send(b"W")
        s.wait(b"Wrecks:1")
        # Fire D as the wreck falls across the flight line.
        s.send(b"d")
        time.sleep(.36)
        s.send(b"d")
        s.wait(b"Wrecks:0")
        s.send(b"a")
        s.wait(b"DRILL WASD:fire")
        s.send(b"v");s.wait(b"EXPEDITION CHART")
        s.send(b"\t");s.wait(b"DRILL WASD:fire")
        print("PASS: W curved hit, D clears falling wreck, A does not open chart, V/Tab chart.")
    finally:s.close()
    s=Session("--practice-combat")
    try:
        s.wait(b"DRILL W:curve up")
        s.send(b"S")
        s.wait(b"Wrecks:1")
        print("PASS: S curves into the lower target and creates a wreck.")
    finally:s.close()
    s=Session("--practice-shots")
    try:
        s.wait(b"DRILL W:curve up")
        s.send(b"w")
        s.wait(b"=+O=>.-")
        # At the fifth dry step the rising bolt reaches x=42, y=7.
        s.wait(b"\x1b[8;1H"+b" "*42+b"/")
        s.send(b"s")
        s.wait(b"=+O=>.-")
        # The symmetric diving bolt reaches x=42, y=15.
        s.wait(b"\x1b[16;1H"+b" "*42+bytes([92]))
        print("PASS: actual terminal rows show a horizontal launch followed by rising and diving arcs.")
    finally:s.close()
    speed_smoke()
    after=save.read_bytes() if save.exists() else None
    assert before==after
    print("PASS: actual practice sessions left FRONTIER.DAT untouched.")

if __name__=="__main__":
    main()
