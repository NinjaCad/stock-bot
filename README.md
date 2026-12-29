# stock-bot

A backtester that runs 38 published trading strategies on past prices and news and compares each one with simply buying and holding the S&P 500.

**See [RESULTS.md](RESULTS.md) for what worked and what didn't.** It shows the capital put in, profit, and trades taken for every strategy.

This only simulates past trades. It does not connect to a broker or place orders, and it is not financial advice.

**[Open the dashboard](https://caedmonjulian.com/stock-bot/)** to see prices, what the leading strategies hold now, and every result.

## Run it

```bash
pip3 install -r requirements.txt
```

```bash
python3 run.py --refresh
```

The second command downloads the latest data and rebuilds `RESULTS.md` and `results/`. It takes several minutes. Without `--refresh` it reuses the prices already in `data/`.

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
- `with_news.csv` and `trades_with_news/`: the best strategies acting only when the news agrees
- `futures_options.csv` and `trades_futures/`: futures and options tests, plus convertible bond, preferred stock, IPO and inverse funds (see the `group` column)
- `borrowing.csv` and `borrowing_every_start.csv`: margin loans, 2x and 3x funds and call options, compared with SPY
- `after_tax.csv`: ending value of every test before and after tax, for a lump sum and for monthly deposits
- `luck.csv`: chance that each result is luck, alone and after counting every test
- `with_news_daily.csv`: daily account values of the news mixes
- `single_stocks.csv` and `single_stocks_by_rule.csv`: timing rules on 68 stocks one at a time, compared with holding the same stock
- `last_winner.csv`, `last_winner_by_year.csv`, `last_winner_daily.csv` and `last_winner_trades.csv`: buying last year's best S&P 500 stock each January, with variations
- `steady.csv` and `steady_picks_top10_6months.csv`: 60 steadier versions of buying last year's best stock
- `fast_switch.csv` and `fast_switch_picks_top5_6months_2weeks.csv`: 100 combinations that switch every week to every 6 months, with tax and long holds
- `split_test*.csv`: choosing a strategy on 2000 to 2014 and testing it on 2015 to 2025
- `price_coverage.csv` and `crashed_companies.csv`: how much of the S&P 500 we have prices for, and which collapsed companies are missing
- `warning_signs*.csv`: skipping stocks that look past their peak and leaving on warning signs, each rule alone and together
- `yearly_choice.csv` and `yearly_choice_by_year.csv`: picking a new strategy every January using only earlier years
- `finalists*.csv` and `momentum_since_1927.csv`: the short list against four tests, and the longest record for buying recent winners
- `all_us_stocks.csv`: broader check on every US stock back to 2000
- `daily_account_values.csv`: account value each day

## Free data it uses

| Data | Source |
|---|---|
| Daily prices | Yahoo Finance |
| Who was in the S&P 500 on each date | [fja05680/sp500](https://github.com/fja05680/sp500) |
| Every US stock, including dead ones, as ready-made portfolios | [Kenneth French data library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) |
| Tone of economic news | [San Francisco Fed](https://www.frbsf.org/research-and-insights/data-and-indicators/daily-news-sentiment-index/) |
| Newspaper articles on policy uncertainty | [FRED](https://fred.stlouisfed.org/series/USEPUINDXD) |
| Option strategy indexes and VIX futures | [Cboe](https://www.cboe.com/us/indices/benchmark_indices/) |
| Exact time of each earnings release | [SEC EDGAR](https://www.sec.gov/search-filings) |

No account or key is needed. Downloads are cached in `data/`, which is not uploaded.

## Add a strategy

Write a function in `stockbot/strategies.py` that returns a table of target weights (1 = all in, 0 = out, blank = leave alone), then add it to the `STRATEGIES` list. The engine trades at the next day's open, so a rule cannot act on a price before it was known.

## Tests

```bash
python3 -m unittest
```

They check the profit arithmetic, that trade profits add up to the account's profit, and that deleting future prices never changes a past signal.
