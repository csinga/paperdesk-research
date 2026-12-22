"""Calendar walk-forward research. No broker or approval access."""
from collections import Counter
import math
from .base import require, validate
from .scout import regime
from .strategist import choose,ticket

def signed(x):
    return round((x-1)*100,4)
def drawdown(curve):
    peak=curve[0]; worst=0
    for value in curve:
        peak=max(peak,value)
        worst=max(worst,1-value/peak)
    return round(100*worst,4)

def prepare(bars,r):
    validate(bars)
    # Key i uses days through i-1 ONLY. The first 51 sessions are warmup.
    records=[]
    for i,b in enumerate(bars):
        if i<51:
            records.append(('Warmup',{}))
        else:
            history=bars[i-51:i]
            cond=regime(history)
            records.append((cond,{n:choose(history,cond,n) for n in r['breakout_lookbacks']}))
    return records

def simulate(bars,signals,start,end,n,r,mode='Combined',detail=False):
    require(51<=start<end<=len(bars),'Invalid experiment range')
    init=r['planning_dollars']; cash=init
    fee=r['fees_bps']/10000; slip=r['slippage_bps']/10000; rate=r['funding_annual_percent']/36500
    expenses=0.; locked=False; streak=0; week=None; pos=None; logs=[]; equity=[init]; holds=[init]
    peak=init; active_days=0; pause=False; times=Counter(); path=[]
    # The reference portfolio has the same capital, long-only, whole shares and friction.
    op=bars[start].o
    units=math.floor(init/(op*(1+fee+slip)))
    bank=init-units*op*(1+fee+slip)
    for i in range(start,end):
        b=bars[i]; d=str(b.day); elapsed=(b.day-bars[i-1].day).days if i>start else 0
        bank-=units*bars[i-1].c*rate*elapsed
        holds.append(bank+units*b.c*(1-(fee+slip if i==end-1 else 0)))
        cond,actions=signals[i]; times[cond]+=1; action=actions[n]
        if b.day.isocalendar()[:2]!=week:
            week=b.day.isocalendar()[:2]; wbase=equity[-1]; pause=False
        if pos:
            charge=pos['qty']*bars[i-1].c*rate*elapsed
            cash-=charge; expenses+=charge
        if not pos and not locked and not pause and action!='Cash' and mode in ('Combined',action) and i<end-1:
            p=ticket(bars[i-1].c,cash,cash,r)
            # Marketable limit at first observation only. No later entry if the open is outside.
            if p['qty'] and p['stop']<b.o<=p['limit']:
                principal=p['qty']*b.o
                pos=dict(p,entry=d,basis=cash,signal=str(bars[i-1].day),kind=action,condition=cond)
                cash-=principal*(1+fee+slip)
                expenses+=principal*(fee+slip)
        if pos:
            active_days+=1
            # If both exits occur within the same bar, use the stop. Gaps can exceed planned loss.
            why=None
            if b.l<=pos['stop']:
                px=min(pos['stop'],b.o); why='Gap below stop' if b.o<pos['stop'] else 'Stop'
            elif b.h>=pos['target']:
                px=pos['target']; why='Target'
            elif i==end-1:
                px=b.c; why='Window end'
            if why:
                value=pos['qty']*px
                cash+=value*(1-fee-slip); expenses+=value*(fee+slip)
                pnl=cash-pos['basis']
                logs.append(dict(signal=pos['signal'],entry=pos['entry'],exit=d,kind=pos['kind'],reason=why,
                                 qty=pos['qty'],regime=pos['condition'],net=round(pnl,2)))
                streak=streak+1 if pnl<0 else 0
                if streak>=r['pause_after_losses']:
                    locked=True
                pos=None
        eq=cash+(pos['qty']*b.c if pos else 0)
        if eq<=wbase*(1-r['pause_week_percent']/100):
            pause=True
        if eq<=equity[-1]*(1-r['pause_day_percent']/100):
            # One evaluation per day, so a day halt also prevents any same-session re-entry.
            times['Day pause']+=1
        peak=max(eq,peak)
        if eq<=peak*(1-r['shutdown_drawdown_percent']/100):
            locked=True
        equity.append(eq)
        if detail:
            path.append([d,signed(eq/init),signed(holds[-1]/init),cond])
    st=signed(equity[-1]/init); hold=signed(holds[-1]/init); dd=drawdown(equity); bd=drawdown(holds)
    return dict(net=st,hold=hold,dd=dd,hold_dd=bd,trades=len(logs),cost=round(expenses,2),
                passed=st>hold and dd<bd and bool(logs) and dd<r['shutdown_drawdown_percent'],
                locked=locked,days=active_days,states=dict(times),
                **({'path':path,'journal':logs} if detail else {}))

def walk(bars,r,details=True,all_modes=True):
    sig=prepare(bars,r); first={}
    for i,b in enumerate(bars):
        first.setdefault(b.day.year,i)
    y0=min(first)+(1 if bars[0].day.month!=1 or bars[0].day.day>7 else 0)
    end=max(first); train=r['training_years']; rows=[]
    require(end-y0>=train, 'Not enough full training years')
    for year in range(y0+train,end+1):
        left=max(51,first[year-train]); mid=first[year]; stop=first.get(year+1,len(bars))
        row=dict(year=year,train=f'{year-train} to {year-1}',train_through=str(bars[mid-1].day),
                 start=str(bars[mid].day),end=str(bars[stop-1].day),results={})
        for mode in (('Combined','Breakout','Rebound') if all_modes else ('Combined',)):
            trials={}
            for n in r['breakout_lookbacks']:
                t=simulate(bars,sig,left,mid,n,r,mode)
                trials[n]=round(t['net']-t['dd'],4)
            winner=max(trials,key=lambda n:(trials[n],-n))
            result=simulate(bars,sig,mid,stop,winner,r,mode,details and mode=='Combined')
            result.update(window=winner,training_scores={str(k):v for k,v in trials.items()})
            row['results'][mode]=result
        rows.append(row)
    return rows

def verdict(rows):
    require(bool(rows),'No completed tests')
    failed=[x['year'] for x in rows if not all(m in x['results'] and x['results'][m]['passed']
                                               for m in ('Combined','Breakout','Rebound'))]
    n=sum(x['results']['Combined']['passed'] for x in rows)
    return {'cleared':not failed and len(rows)>=3,'passed':n,'total':len(rows),'failed_years':failed,
            'explanation':f'{n} of {len(rows)} combined periods beat buy and hold after costs with a smaller drawdown. '
                          'Every period and each component must qualify.'}
