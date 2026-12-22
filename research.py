"""PaperDesk, an offline walk-forward experiment with no execution service."""
import argparse
import csv
from datetime import date, timedelta
from html import escape
import json
from pathlib import Path
from random import Random

from desk.base import Bar, Refusal, validate
from desk.lab import walk, verdict

# Example assumptions in arbitrary simulation units, unrelated to account settings.
RULES = dict(planning_dollars=100000, fees_bps=2, slippage_bps=3, funding_annual_percent=0,
             max_opening_gap_percent=.5, stop_percent=2, reward_multiple=2,
             risk_per_trade_percent=.2, pause_after_losses=3, pause_week_percent=2,
             pause_day_percent=1, shutdown_drawdown_percent=5,
             training_years=3, breakout_lookbacks=[5,10,20])


def synthetic():
    rng=Random(67)
    bars=[]
    day=date(2015,1,1)
    close=100
    while day<date(2025,1,1):
        if day.weekday()<5:
            opening=close*(1+rng.gauss(0,.003))
            close=opening*(1+rng.gauss(.0003,.011))
            high=max(opening,close)*(1+rng.uniform(0,.01))
            low=min(opening,close)*(1-rng.uniform(0,.01))
            bars.append(Bar(day,opening,high,low,close,rng.randrange(10000,50000)))
        day+=timedelta(days=1)
    return bars


def read(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return validate([Bar(date.fromisoformat(row["date"]),
                             *(float(row[k]) for k in ("open","high","low","close")),
                             int(row["volume"])) for row in csv.DictReader(f)])


def render(rows,source):
    score=verdict(rows)
    header="""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width"><title>PaperDesk research</title>
    <style>body{font:17px/1.6 system-ui;margin:5% auto;max-width:940px;padding:1em;background:#101e2a;color:#f5f8f9}
    h1{font-size:clamp(34px,6vw,62px);margin:0}small{color:#7ee6d2;letter-spacing:.12em}
    table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
    td,th{padding:9px;border-bottom:1px solid #385460;text-align:right;white-space:nowrap}
    td:first-child,th:first-child{text-align:left}.good{color:#7ee6d2}div{overflow:auto}</style>"""
    parts=[header,"<small>PAPERDESK / OFFLINE STUDY</small><h1>Walk-forward results</h1>",
           "<p>"+escape(source)+"</p><p>"+escape(score["explanation"])+"</p>",
           "<p>All component checks passed: "+str(score["cleared"])+"</p>",
           "<div><table><tr><th>Test window</th><th>Lookback</th><th>Strategy</th>"
           "<th>Hold</th><th>Drawdown</th><th>Hold drawdown</th><th>Trades</th></tr>"]
    for row in rows:
        r=row["results"]["Combined"]
        cls="good" if r["passed"] else "miss"
        parts.append(f"<tr class='{cls}'><td>{row['start']} to {row['end']}</td>"
                     f"<td>{r['window']}</td><td>{r['net']:.2f}%</td><td>{r['hold']:.2f}%</td>"
                     f"<td>{r['dd']:.2f}%</td><td>{r['hold_dd']:.2f}%</td><td>{r['trades']}</td></tr>")
    parts.append("</table></div><p>Combined simulation. Results include modeled costs. "
                 "Green rows meet the combined rule. The final window may be partial.</p></html>")
    return "\n".join(parts)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv",type=Path)
    parser.add_argument("--out",default=Path("outputs"),type=Path)
    args=parser.parse_args()
    try:
        bars=read(args.csv) if args.csv else synthetic()
        source="User-supplied observations" if args.csv else "Synthetic weekday series, 2015 to 2024"
        rows=walk(bars,RULES,details=False)
        args.out.mkdir(parents=True,exist_ok=True)
        (args.out/"report.html").write_text(render(rows,source),encoding="utf-8")
        record=dict(source=source,assumptions=RULES,verdict=verdict(rows),periods=rows)
        (args.out/"results.json").write_text(json.dumps(record,indent=2),encoding="utf-8")
        print(record["verdict"]["explanation"])
    except (Refusal,ValueError,KeyError,OSError) as exc:
        parser.error(str(exc))
