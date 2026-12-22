# stock-bot

A backtester that runs 22 published trading strategies on past prices and compares each one with simply buying and holding the S&P 500.

**See [RESULTS.md](RESULTS.md) for what worked and what didn't.** It shows the capital put in, profit, and trades taken for every strategy.

This only simulates past trades. It does not connect to a broker or place orders, and it is not financial advice.

## Run it

```bash
pip3 install -r requirements.txt
```

```bash
python3 run.py --refresh
```

The second command downloads the latest prices from Yahoo Finance and rebuilds `RESULTS.md` and `results/`. Without `--refresh` it reuses the prices already in `data/`.

| Option | What it does |
|---|---|
| `--capital 5000` | Starting cash (default 10,000) |
| `--cost-bps 10` | Trading cost per side, in hundredths of a percent (default 5) |
| `--start 2020-01-01` | Judge strategies from this date |
| `--end 2025-12-31` | Stop on this date |

Tickers and other defaults are in `stockbot/config.py`.

## What's in `results/`

- `summary.csv`: one row per strategy
- `trades/<strategy>.csv`: every trade, with dates, prices, capital in and profit
- `earlier_period.csv`: the same test on the years before 2017
- `daily_account_values.csv`: account value each day

## Add a strategy

Write a function in `stockbot/strategies.py` that returns a table of target weights (1 = all in, 0 = out, blank = leave alone), then add it to the `STRATEGIES` list. The engine trades at the next day's open, so a rule cannot act on a price before it was known.

## Tests

```bash
python3 -m unittest
```

They check the profit arithmetic, that trade profits add up to the account's profit, and that deleting future prices never changes a past signal.
