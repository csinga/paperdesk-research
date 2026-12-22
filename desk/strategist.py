"""Select a playbook from completed observations. Output research or an exact plan only."""
import math
from .base import require

def choose(bars,condition,n):
    last=bars[-1]
    prev=bars[-n-1:-1]
    require(len(prev)==n,'Short playbook history')
    if condition=='Calm' and last.c>max(b.h for b in prev):
        return 'Breakout'
    if condition=='Ranging' and last.l<=min(b.l for b in prev) and last.c>last.o and last.c>(last.h+last.l)/2:
        return 'Rebound'
    return 'Cash'

def ticket(previous,equity,cash,r):
    limit=math.floor(previous*(1+r['max_opening_gap_percent']/100)*100)/100
    stop=math.floor(limit*(1-r['stop_percent']/100)*100)/100
    target=round(limit+(limit-stop)*r['reward_multiple'],2)
    side_cost=(r['fees_bps']+r['slippage_bps'])/10000
    unit=limit-stop+2*limit*side_cost+limit*r['funding_annual_percent']/100/365*30
    budget=min(equity,r['planning_dollars'])*r['risk_per_trade_percent']/100
    require(0<stop<limit<target and budget>0 and cash>=0,'Invalid size or stops')
    qty=math.floor(min(budget/unit,cash/(limit*(1+side_cost))))
    return dict(qty=qty,limit=limit,stop=stop,target=target,risk=math.ceil(qty*unit*100)/100)
