# Dashboard

**[Open it on the web](https://caedmonjulian.com/stock-bot/)**, or run it on your own computer for fresher prices. It has two pages:

- **Live:** market prices, what the leading strategies would hold now, and headlines.
- **Strategies:** every strategy and news mix tried, with capital in, profit, trades and outcome.

It only watches. No broker is connected and no orders are placed.

## Run it on your computer

Double-click `Open Dashboard.command` in this folder. Or, from the main folder:

```bash
python3 dashboard/serve.py --open
```

It opens http://localhost:8737. Close the window it started in, or press Control-C there, to stop it. It needs the same packages as the backtester.

## Where the numbers come from

| Shown | Source | How fresh |
|---|---|---|
| Prices | Yahoo Finance's free feed | Checked every 30 seconds while the market is open. Some prices can be 15 minutes late or more |
| Holdings | The rules in `stockbot/`, run on daily closing prices | Once a day, after 5 PM New York time |
| Headlines | CNBC and Yahoo Finance news feeds | Every 10 minutes |
| Outcomes | `RESULTS.md` and `results/` | Within a minute of running `run.py` |

A new strategy shows up on its own after `run.py` rewrites the results. Rules that pick from all S&P 500 stocks have no live holdings, because that needs a download of over 500 stocks. The page shows what the backtest last held instead.

No key or account is needed. Downloads go to `dashboard/.cache`, which is not uploaded.

## The web version

`.github/workflows/pages.yml` rebuilds the web page about every 15 minutes in market hours, about hourly otherwise, and whenever new results are pushed. It is free for a public repo and needs no key. GitHub can run it late, so the page shows when its prices were saved.

GitHub pauses scheduled updates after 60 days without any activity in the repo. To restart them, open the Actions tab, choose "Dashboard website" and press Enable workflow.

To build it yourself: `python3 dashboard/build_site.py site`

## Tests

```bash
python3 -m unittest discover dashboard
```
