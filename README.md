# PaperDesk · Walk-forward research

Can a strategy beat a buy-and-hold benchmark after costs while also reducing drawdown? I extracted the research portion of my PaperDesk prototype so the experiment can be inspected offline. The public version has no brokerage connection, credentials or order interface.

## Run the study

Use Python 3.11 or later. The standard library is sufficient.

```sh
python research.py
python -m unittest -v
```

Open `outputs/report.html` or inspect `outputs/results.json`. The bundled [sample report](example.html) uses a seeded synthetic weekday series. To run on your own local observations, use `python research.py --csv local/bars.csv` with ascending columns `date,open,high,low,close,volume`. Dates must be ISO weekdays. Use consistent adjustments and at least four calendar years of observations.

## Experiment design

1. [Classify conditions](desk/scout.py) using 51 completed bars. Today's data cannot enter today's signal.
2. [Choose a strategy](desk/strategist.py) from breakout, rebound and cash. Estimate size with explicit modeled costs.
3. [Fit and test](desk/lab.py) lookbacks of 5, 10 and 20 sessions on a rolling three-year training interval. Freeze the choice for the following year. The final year can be partial.
4. Compare each component and the combined strategy against whole-share buy and hold. When a bar touches both exit levels, the simulation uses the adverse exit first.
5. Require positive trade count, higher net return, lower drawdown than the benchmark and drawdown below the configured ceiling. All periods and both component strategies must pass for the aggregate check.

## Historical replay

I ran the same research code locally on 6,454 archived SPY observations from January 2000 to August 29, 2025. The combined strategy passed in 3 of 23 evaluation windows (2008, 2018 and 2022). The final window was partial. The aggregate check failed. For comparison, the separate synthetic fixture passes in 3 of 7 windows.

The historical replay uses the [archived daily series](https://github.com/OStochastic/Daily-SPY-data-from-2000-2025) in a six-column CSV. Source adjustments are uncertain. I used the supplied price scale consistently and added no separate dividend stream. This observation describes the replay only.

## Limits

The example assumptions are public test values. They differ from the settings of my original SPY study. The public package excludes historical price files, personal settings, logs and the execution components. A daily candle cannot establish intraday order or actual fills. These simulated results are a software demonstration and do not forecast returns.

Author · Cedric Singa
