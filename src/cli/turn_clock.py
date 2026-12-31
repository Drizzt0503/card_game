"""Optional real-time Terminal adapter; the rules/RL engine never reads time."""
import os
import sys
import time


class TurnTimeout(Exception):
    pass


class TurnClock:
    def __init__(self,clock=time.monotonic):
        self.clock=clock
        self.key=None
        self.deadline=None

    def sync(self,turn_number,limit):
        key=(turn_number,limit)
        if key!=self.key:
            self.key=key
            self.deadline=None if limit is None else self.clock()+limit

    def remaining(self):
        return None if self.deadline is None else max(0.0,self.deadline-self.clock())

    def read(self,prompt):
        remaining=self.remaining()
        if remaining is None:
            return input(prompt)
        if remaining<=0:
            raise TurnTimeout
        print(f"[{remaining:.1f}s] {prompt}",end="",flush=True)
        if os.name=="nt" and sys.stdin.isatty():
            return self._read_windows()
        import select
        readable,_,_=select.select([sys.stdin],[],[],remaining)
        if not readable or self.remaining()<=0:
            print()
            raise TurnTimeout
        line=sys.stdin.readline()
        if not line:
            raise EOFError
        return line.rstrip("\r\n")

    def _read_windows(self):
        import msvcrt
        chars=[]
        while self.remaining()>0:
            if not msvcrt.kbhit():
                time.sleep(min(0.02,self.remaining()))
                continue
            ch=msvcrt.getwch()
            if ch in ("\x00","\xe0"):
                if msvcrt.kbhit():
                    msvcrt.getwch()
                continue
            if ch=="\x03":
                raise KeyboardInterrupt
            if ch=="\r":
                print()
                return "".join(chars)
            if ch=="\b":
                if chars:
                    chars.pop()
                    print("\b \b",end="",flush=True)
            elif ch.isprintable():
                chars.append(ch)
                print(ch,end="",flush=True)
        print()
        raise TurnTimeout
