# Dashboard

**[Open it](https://caedmonjulian.com/stock-bot/)**. It has four pages:

- **Live:** market prices, what the leading strategies would hold now, and headlines.
- **Strategies:** every strategy, news mix, futures and options test tried, with capital in, profit, trades, risk and outcome.
  Type a starting amount and a monthly amount to see each result with your numbers. Deposits go in at the close of each month's first trading day, from the second month. The amounts are kept in your browser only.
  After-tax profit and the chance of luck come from `results/after_tax.csv` and `results/luck.csv`.
  The single stock table comes from `results/single_stocks.csv` and `results/single_stocks_by_rule.csv`.
- **History:** how the whole US market (since 1926) and 68 well-known stocks did over different periods and in every big crash.
- **Paper trading:** a pretend $10,000 in each of the 4 leading strategies and in SPY, from now on.

It only watches. No broker is connected and no orders are placed.

## Where the numbers come from

| Shown | Source | How fresh |
|---|---|---|
| Prices | Yahoo Finance's free feed | Saved about every 15 minutes in market hours. Some prices can be 15 minutes late or more |
| Holdings | The rules in `stockbot/`, run on daily closing prices | Once a day, after 5 PM New York time |
| Headlines | CNBC and Yahoo Finance news feeds | Each time the page is rebuilt |
| Market history | [Kenneth French's library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), with SPY for the newest weeks. Failed companies are included | Once a day |
| Stock history | Yahoo Finance. The list is hand-picked in `history.py`, and failed companies are missing | Once a day |
| Outcomes | `RESULTS.md` and `results/` | When new results are pushed |

A new strategy shows up on its own once results from `run.py` are pushed. Rules that pick from all S&P 500 stocks have no live holdings, because that needs a download of over 500 stocks. The page shows what the backtest last held instead.

No key or account is needed. Downloads go to `dashboard/.cache`, which is not uploaded.

## How paper trading stays fair

- Each trading day adds one line to `record.jsonl` on the [`paper-trading` branch](https://github.com/NinjaCad/stock-bot/tree/paper-trading). Old lines are never changed, and the branch history shows it.
- Orders are decided on closing prices, saved, and filled at the next market open after they were saved. Late orders wait for a later open.
- Costs, interest and order sizes match the backtester.
- The pass or fail rule in `paper_rules.py` was set on Dec 22, 2026, before the first pretend trade, and is judged on Dec 22, 2027. Don't change it.
- The 4 strategies were fixed at the start, so losers can't be swapped out.

Don't delete or edit that branch. Doing so would end the test.

## How it is published

`.github/workflows/pages.yml` rebuilds the page about every 15 minutes in market hours, about hourly otherwise, and whenever new results are pushed. It is free for a public repo and needs no key. GitHub can run it late, so the page shows when its prices were saved.

GitHub pauses scheduled updates after 60 days without any activity in the repo. To restart them, open the Actions tab, choose "Dashboard website" and press Enable workflow.

To see changes before pushing them, build the page and open http://localhost:8000:

```bash
python3 dashboard/build_site.py dashboard/.cache/site && python3 -m http.server -d dashboard/.cache/site
```

## Tests

```bash
python3 -m unittest discover dashboard
```
