"""Read observations, classify conditions and report evidence. No order capability."""
import statistics as stats
import math
from .base import require

def regime(bars):
    require(len(bars)>=51,'Insufficient regime history')
    c=[b.c for b in bars[-51:]]
    returns=[b/a-1 for a,b in zip(c,c[1:])]
    vol=stats.pstdev(returns[-20:])*math.sqrt(252)
    if returns[-1]<=-.05 or c[-1]/c[-6]-1<=-.08 or c[-1]/max(c[-20:])-1<=-.12:
        return 'Free fall'
    if vol>=.28 or c[-1]/c[-6]-1<=-.04 or c[-1]<.97*stats.fmean(c[-50:]):
        return 'Nervous'
    if c[-1]>stats.fmean(c[-20:])>stats.fmean(c[-50:]) and c[-1]>1.01*c[-21]:
        return 'Calm'
    return 'Ranging'
