import datetime as dt
from dataclasses import dataclass
import math

class Refusal(Exception):
    """A reason safe to show the operator."""
def require(ok, reason):
    if not ok:
        raise Refusal(reason)
def num(v):
    require(not isinstance(v,bool), 'Invalid numeric input')
    n = float(v)
    require(math.isfinite(n), 'Nonfinite input')
    return n
@dataclass(frozen=True)
class Bar:
    day:dt.date
    o:float
    h:float
    l:float
    c:float
    v:int
    def __post_init__(self):
        require(all(math.isfinite(x) and x>0 for x in (self.o,self.h,self.l,self.c,self.v))
                and self.l-1e-10<=min(self.o,self.c)<=max(self.o,self.c)<=self.h+1e-10,'Bad daily bar')
def validate(bars):
    require(len(bars)>=60 and all(x.day.weekday()<5 for x in bars) and
            all(0<(y.day-x.day).days<=7 for x,y in zip(bars,bars[1:])), 'Insufficient, unsorted or missing bars')
    return bars
