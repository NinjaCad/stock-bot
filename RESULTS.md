# Results: 2017-01-03 to 2026-12-22

**4 of 38 strategies beat buying and holding.** Holding SPY turned $10,000 into $37,799, a profit of $27,799 from one trade (14.3% a year, worst drop -34%, Sharpe 0.69).

These 38 trade stocks and funds. [Futures and options](#futures-and-options) are scored separately below.

![Extra profit versus SPY](results/profit.png)

**"Worked" means:** more final profit than buying and holding SPY over the same dates, after trading costs. Stock-picking strategies must also beat holding all the stocks they choose from equally. The dates come after each rule was published, so newer rules start later, and no rule was tuned on this data.

## Worked: beat buy and hold

| Strategy | From | Capital in | Profit | SPY hold profit | Final value | Trades | Win rate | Per year | Worst drop | Sharpe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [Dow stock momentum](results/trades/stock_momentum.csv) | 2017 | $10,000 | **$32,334** | $27,799 | $42,334 | 218 | 56% | 15.6% | -33% | 0.72 |
| [Volatility managed](results/trades/vol_managed.csv) | 2017 | $10,000 | **$31,532** | $27,799 | $41,532 | 1 | n/a | 15.4% | -29% | 0.72 |
| [2x leverage above 200-day](results/trades/leverage_rotation.csv) | 2017 | $10,000 | **$30,836** | $27,799 | $40,836 | 27 | 37% | 15.2% | -36% | 0.60 |
| [Sector momentum](results/trades/sector_momentum.csv) | 2017 | $10,000 | **$29,633** | $27,799 | $39,633 | 72 | 61% | 14.8% | -30% | 0.72 |

## Didn't work: made money, but less than buy and hold

| Strategy | From | Capital in | Profit | SPY hold profit | Final value | Trades | Win rate | Per year | Worst drop | Sharpe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [S&P 500 momentum](results/trades/sp500_momentum.csv) | 2017 | $10,000 | **$27,169** | $27,799 | $37,169 | 1,718 | 56% | 14.1% | -37% | 0.57 |
| [Buy good earnings news](results/trades/earnings_good.csv) | 2017 | $10,000 | **$25,297** | $27,799 | $35,297 | 1,549 | 60% | 13.5% | -39% | 0.64 |
| [Dogs of the Dow](results/trades/dogs_of_dow.csv) | 2017 | $10,000 | **$23,380** | $27,799 | $33,380 | 28 | 94% | 12.9% | -34% | 0.67 |
| [Buy bad earnings news](results/trades/earnings_bad.csv) | 2017 | $10,000 | **$19,445** | $27,799 | $29,445 | 1,608 | 58% | 11.4% | -39% | 0.51 |
| [News mood: bet against it](results/trades/news_fade.csv) | 2017 | $10,000 | **$17,777** | $27,799 | $27,777 | 41 | 56% | 10.8% | -22% | 0.59 |
| [12-month trend](results/trades/tsmom_12m.csv) | 2017 | $10,000 | **$17,526** | $27,799 | $27,526 | 4 | 67% | 10.7% | -34% | 0.55 |
| [Low volatility stocks](results/trades/low_volatility.csv) | 2017 | $10,000 | **$17,170** | $27,799 | $27,170 | 104 | 60% | 10.5% | -26% | 0.60 |
| [55/20 breakout (Turtle)](results/trades/donchian.csv) | 2017 | $10,000 | **$16,859** | $27,799 | $26,859 | 545 | 45% | 10.4% | -15% | 0.68 |
| [200-day moving average](results/trades/sma200.csv) | 2017 | $10,000 | **$16,033** | $27,799 | $26,033 | 27 | 41% | 10.1% | -19% | 0.64 |
| [Golden cross 50/200](results/trades/golden_cross.csv) | 2017 | $10,000 | **$15,879** | $27,799 | $25,879 | 5 | 75% | 10.0% | -34% | 0.53 |
| [3x stocks and 3x bonds](results/trades/hedgefundie.csv) | 2020 | $10,000 | **$1,522** | $14,839 | $11,522 | 2 | n/a | 2.1% | -70% | 0.16 |
| [60/40 stocks and bonds](results/trades/sixty_forty.csv) | 2017 | $10,000 | **$14,454** | $27,799 | $24,454 | 2 | n/a | 9.4% | -22% | 0.63 |
| [S&P 500 low volatility](results/trades/sp500_low_vol.csv) | 2017 | $10,000 | **$13,939** | $27,799 | $23,939 | 639 | 62% | 9.2% | -36% | 0.49 |
| [Accelerating dual momentum](results/trades/accelerating.csv) | 2019 | $10,000 | **$9,420** | $23,289 | $19,420 | 34 | 61% | 8.7% | -36% | 0.42 |
| [Simple risk parity](results/trades/risk_parity.csv) | 2017 | $10,000 | **$12,855** | $27,799 | $22,855 | 3 | n/a | 8.6% | -22% | 0.65 |
| [S&P 500 near 52-week high](results/trades/sp500_high52.csv) | 2017 | $10,000 | **$12,273** | $27,799 | $22,273 | 4,043 | 52% | 8.4% | -31% | 0.43 |
| [Dual momentum (GEM)](results/trades/dual_momentum.csv) | 2017 | $10,000 | **$12,104** | $27,799 | $22,104 | 21 | 65% | 8.3% | -34% | 0.41 |
| [Vigilant asset allocation](results/trades/vigilant.csv) | 2018 | $10,000 | **$4,830** | $21,153 | $14,830 | 71 | 56% | 4.5% | -20% | 0.21 |
| [Faber 10-month average](results/trades/faber_10m.csv) | 2017 | $10,000 | **$11,440** | $27,799 | $21,440 | 11 | 60% | 8.0% | -24% | 0.46 |
| [Bollinger band bounce](results/trades/bollinger.csv) | 2017 | $10,000 | **$10,549** | $27,799 | $20,549 | 46 | 85% | 7.5% | -29% | 0.42 |
| [Sell in May](results/trades/halloween.csv) | 2017 | $10,000 | **$10,256** | $27,799 | $20,256 | 11 | 70% | 7.3% | -34% | 0.38 |
| [Permanent portfolio](results/trades/permanent.csv) | 2017 | $10,000 | **$10,132** | $27,799 | $20,132 | 3 | n/a | 7.3% | -17% | 0.63 |
| [Internal bar strength](results/trades/ibs.csv) | 2017 | $10,000 | **$9,795** | $27,799 | $19,795 | 275 | 62% | 7.1% | -22% | 0.41 |
| [RSI(2) on stocks](results/trades/stock_rsi2.csv) | 2017 | $10,000 | **$8,874** | $27,799 | $18,874 | 1,953 | 64% | 6.6% | -12% | 0.49 |
| [MACD crossover](results/trades/macd.csv) | 2017 | $10,000 | **$8,728** | $27,799 | $18,728 | 110 | 45% | 6.5% | -15% | 0.42 |
| [Double 7s](results/trades/double7.csv) | 2017 | $10,000 | **$8,234** | $27,799 | $18,234 | 98 | 76% | 6.2% | -12% | 0.40 |
| [Policy worry in the papers](results/trades/policy_calm.csv) | 2017 | $10,000 | **$8,212** | $27,799 | $18,212 | 55 | 53% | 6.2% | -22% | 0.38 |
| [Faber five-asset GTAA](results/trades/gtaa5.csv) | 2017 | $10,000 | **$8,093** | $27,799 | $18,093 | 52 | 42% | 6.1% | -7% | 0.54 |
| [Three down days](results/trades/three_down.csv) | 2017 | $10,000 | **$6,584** | $27,799 | $16,584 | 96 | 69% | 5.2% | -9% | 0.44 |
| [News mood: follow it](results/trades/news_mood.csv) | 2017 | $10,000 | **$6,089** | $27,799 | $16,089 | 42 | 39% | 4.9% | -26% | 0.27 |
| [RSI(2) dip buying](results/trades/rsi2.csv) | 2017 | $10,000 | **$5,722** | $27,799 | $15,722 | 88 | 68% | 4.6% | -10% | 0.35 |
| [Turn of the month](results/trades/turn_of_month.csv) | 2017 | $10,000 | **$5,603** | $27,799 | $15,603 | 120 | 58% | 4.6% | -9% | 0.30 |
| [VIX stretch](results/trades/vix_stretch.csv) | 2017 | $10,000 | **$4,928** | $27,799 | $14,928 | 74 | 62% | 4.1% | -11% | 0.27 |

## Didn't work: lost money

| Strategy | From | Capital in | Profit | SPY hold profit | Final value | Trades | Win rate | Per year | Worst drop | Sharpe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [Overnight only](results/trades/overnight.csv) | 2017 | $10,000 | **-$7,657** | $27,799 | $2,343 | 2,507 | 48% | -13.6% | -77% | -1.40 |

A trade is one position from first buy to full sale. Positions still open on the last day are counted at that day's price. Click a strategy for its full trade list. Sharpe is return per unit of risk (higher is better).

## Did tracking news help?

| News strategy | From | Profit | SPY hold profit | Same stocks, equal weight | Trades | Earlier period | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|
| Buy good earnings news | 2017 | $25,297 | $27,799 | $22,769 | 1,549 | not tested | Made money, lost to buy and hold |
| Buy bad earnings news | 2017 | $19,445 | $27,799 | $22,769 | 1,608 | not tested | Made money, lost to buy and hold |
| News mood: bet against it | 2017 | $17,777 | $27,799 | n/a | 41 | Made money, lost to buy and hold | Made money, lost to buy and hold |
| Policy worry in the papers | 2017 | $8,212 | $27,799 | n/a | 55 | Made money, lost to buy and hold | Made money, lost to buy and hold |
| News mood: follow it | 2017 | $6,089 | $27,799 | n/a | 42 | Made money, lost to buy and hold | Made money, lost to buy and hold |

- **News mood** is the San Francisco Fed's daily score of US newspaper economics articles. It is used 10 days late, because it is released weekly. The Fed built the method in 2020 and can revise old values, so older results may contain some hindsight.
- **Policy worry** counts newspaper articles about policy uncertainty. It is used 3 days late.
- **Earnings news** uses the exact time each release reached the SEC. The trade comes at the open after the first full trading day. It covers companies in the index at the end of 2016 that still trade today, so both it and its equal-weight benchmark are flattered.
- Individual headlines are not tested. The main free archive, GDELT, refused our requests for being too frequent, even when spaced minutes apart.

## Best strategies backed up by news

We took the 4 winners plus S&P 500 momentum and let each act only when the news agreed, trying 32 mixes. **Adding news raised profit in 7 of 32.** When we waited for good or calm news, it helped in 3 of 22.

### The fair test: choose on 2017 to 2021, then check on 2022 onwards

For each strategy we kept the news rule that earned most in 2017 to 2021. After that, 1 of 5 beat the same strategy without news (S&P 500 momentum).

Profit from 2022 onwards:

| Strategy | Acts only when | News mix | Same without news | SPY |
|---|---:|---:|---:|---:|
| Dow stock momentum | news mood is worse than its 1-year average, otherwise SPY | $10,163 | $11,574 | $6,345 |
| Volatility managed | news mood is better than its 1-year average, otherwise SPY | $7,186 | $7,603 | $6,345 |
| 2x leverage above 200-day | news mood is better than its 1-year average, otherwise SPY | $3,040 | $4,356 | $6,345 |
| Sector momentum | news mood is worse than its 1-year average, otherwise SPY | $9,299 | $10,002 | $6,345 |
| S&P 500 momentum | news mood is worse than its 1-year average, otherwise SPY | $11,252 | $9,484 | $6,345 |

Mixes that beat the no-news version in all three periods (before 2017, 2017 to 2021, and since): 0 of the 24 we could test that far back.

### All 32 mixes, 2017 onwards

| Strategy | Acts only when | Capital in | Profit | Same without news | SPY | Trades | Worst drop | Gain t-stat |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [Dow stock momentum](results/trades_with_news/stock_momentum__gloomy__spy.csv) | news mood is worse than its 1-year average, otherwise SPY | $10,000 | **$37,734** | $32,334 | $27,799 | 549 | -33% | 0.4 |
| [S&P 500 momentum](results/trades_with_news/sp500_momentum__gloomy__spy.csv) | news mood is worse than its 1-year average, otherwise SPY | $10,000 | **$37,133** | $27,169 | $27,799 | 2,951 | -36% | 0.8 |
| [2x leverage above 200-day](results/trades_with_news/leverage_rotation__calm__spy.csv) | papers mention policy worries less than usual, otherwise SPY | $10,000 | **$35,953** | $30,836 | $27,799 | 107 | -48% | 0.3 |
| [Volatility managed](results/trades_with_news/vol_managed__upbeat__spy.csv) | news mood is better than its 1-year average, otherwise SPY | $10,000 | **$35,226** | $31,532 | $27,799 | 1 | -37% | 0.4 |
| [Sector momentum](results/trades_with_news/sector_momentum__gloomy__spy.csv) | news mood is worse than its 1-year average, otherwise SPY | $10,000 | **$32,258** | $29,633 | $27,799 | 195 | -34% | 0.2 |
| [Volatility managed](results/trades_with_news/vol_managed__calm__spy.csv) | papers mention policy worries less than usual, otherwise SPY | $10,000 | **$32,110** | $31,532 | $27,799 | 1 | -39% | 0.1 |
| [Dow stock momentum](results/trades_with_news/stock_momentum__gloomy__cash.csv) | news mood is worse than its 1-year average, otherwise cash | $10,000 | **$28,075** | $32,334 | $27,799 | 507 | -22% | -0.5 |
| [S&P 500 momentum](results/trades_with_news/sp500_momentum__gloomy__cash.csv) | news mood is worse than its 1-year average, otherwise cash | $10,000 | **$27,596** | $27,169 | $27,799 | 2,909 | -25% | -0.1 |
| [2x leverage above 200-day](results/trades_with_news/leverage_rotation__upbeat__spy.csv) | news mood is better than its 1-year average, otherwise SPY | $10,000 | **$27,088** | $30,836 | $27,799 | 83 | -49% | -0.4 |
| [2x leverage above 200-day](results/trades_with_news/leverage_rotation__gloomy__spy.csv) | news mood is worse than its 1-year average, otherwise SPY | $10,000 | **$26,037** | $30,836 | $27,799 | 89 | -29% | -0.7 |
| [Dow stock momentum](results/trades_with_news/stock_momentum__calm__spy.csv) | papers mention policy worries less than usual, otherwise SPY | $10,000 | **$24,038** | $32,334 | $27,799 | 718 | -34% | -1.1 |
| [Sector momentum](results/trades_with_news/sector_momentum__gloomy__cash.csv) | news mood is worse than its 1-year average, otherwise cash | $10,000 | **$23,707** | $29,633 | $27,799 | 153 | -22% | -0.7 |
| [Volatility managed](results/trades_with_news/vol_managed__gloomy__spy.csv) | news mood is worse than its 1-year average, otherwise SPY | $10,000 | **$23,384** | $31,532 | $27,799 | 1 | -26% | -1.9 |
| [Sector momentum](results/trades_with_news/sector_momentum__calm__spy.csv) | papers mention policy worries less than usual, otherwise SPY | $10,000 | **$22,635** | $29,633 | $27,799 | 254 | -32% | -1.2 |
| [S&P 500 momentum](results/trades_with_news/sp500_momentum__earnings.csv) | each stock's latest earnings news was well received | $10,000 | **$20,751** | $27,169 | $27,799 | 1,942 | -35% | -1.7 |
| [Sector momentum](results/trades_with_news/sector_momentum__upbeat__spy.csv) | news mood is better than its 1-year average, otherwise SPY | $10,000 | **$20,086** | $29,633 | $27,799 | 202 | -30% | -1.5 |
| [Dow stock momentum](results/trades_with_news/stock_momentum__earnings.csv) | each stock's latest earnings news was well received | $10,000 | **$19,631** | $32,334 | $27,799 | 306 | -39% | -1.4 |
| [2x leverage above 200-day](results/trades_with_news/leverage_rotation__gloomy__cash.csv) | news mood is worse than its 1-year average, otherwise cash | $10,000 | **$18,745** | $30,836 | $27,799 | 47 | -25% | -0.8 |
| [Dow stock momentum](results/trades_with_news/stock_momentum__upbeat__spy.csv) | news mood is better than its 1-year average, otherwise SPY | $10,000 | **$18,439** | $32,334 | $27,799 | 569 | -34% | -1.8 |
| [S&P 500 momentum](results/trades_with_news/sp500_momentum__calm__spy.csv) | papers mention policy worries less than usual, otherwise SPY | $10,000 | **$18,105** | $27,169 | $27,799 | 3,729 | -34% | -1.4 |
| [S&P 500 momentum](results/trades_with_news/sp500_momentum__upbeat__spy.csv) | news mood is better than its 1-year average, otherwise SPY | $10,000 | **$15,296** | $27,169 | $27,799 | 2,905 | -34% | -1.8 |
| [2x leverage above 200-day](results/trades_with_news/leverage_rotation__calm__cash.csv) | papers mention policy worries less than usual, otherwise cash | $10,000 | **$14,716** | $30,836 | $27,799 | 51 | -41% | -1.2 |
| [Volatility managed](results/trades_with_news/vol_managed__gloomy__cash.csv) | news mood is worse than its 1-year average, otherwise cash | $10,000 | **$14,636** | $31,532 | $27,799 | 41 | -22% | -1.4 |
| [Volatility managed](results/trades_with_news/vol_managed__calm__cash.csv) | papers mention policy worries less than usual, otherwise cash | $10,000 | **$10,472** | $31,532 | $27,799 | 55 | -24% | -2.1 |
| [Volatility managed](results/trades_with_news/vol_managed__upbeat__cash.csv) | news mood is better than its 1-year average, otherwise cash | $10,000 | **$9,329** | $31,532 | $27,799 | 42 | -32% | -2.3 |
| [Dow stock momentum](results/trades_with_news/stock_momentum__calm__cash.csv) | papers mention policy worries less than usual, otherwise cash | $10,000 | **$8,308** | $32,334 | $27,799 | 662 | -17% | -2.4 |
| [Sector momentum](results/trades_with_news/sector_momentum__calm__cash.csv) | papers mention policy worries less than usual, otherwise cash | $10,000 | **$7,553** | $29,633 | $27,799 | 198 | -20% | -2.7 |
| [2x leverage above 200-day](results/trades_with_news/leverage_rotation__upbeat__cash.csv) | news mood is better than its 1-year average, otherwise cash | $10,000 | **$7,136** | $30,836 | $27,799 | 42 | -45% | -1.9 |
| [S&P 500 momentum](results/trades_with_news/sp500_momentum__calm__cash.csv) | papers mention policy worries less than usual, otherwise cash | $10,000 | **$5,116** | $27,169 | $27,799 | 3,673 | -25% | -2.1 |
| [Sector momentum](results/trades_with_news/sector_momentum__upbeat__cash.csv) | news mood is better than its 1-year average, otherwise cash | $10,000 | **$3,900** | $29,633 | $27,799 | 161 | -37% | -3.2 |
| [Dow stock momentum](results/trades_with_news/stock_momentum__upbeat__cash.csv) | news mood is better than its 1-year average, otherwise cash | $10,000 | **$3,139** | $32,334 | $27,799 | 528 | -35% | -3.5 |
| [S&P 500 momentum](results/trades_with_news/sp500_momentum__upbeat__cash.csv) | news mood is better than its 1-year average, otherwise cash | $10,000 | **$1,687** | $27,169 | $27,799 | 2,864 | -44% | -2.8 |

The t-stat compares each mix with its no-news version. None is convincing unless it is near 3. The base strategies were picked because they did well since 2017, so compare each mix with its own no-news column, not only with SPY.

## Futures and options

**Options: 0 of 14 beat holding SPY. Futures: 2 of 8.** The futures winners both hold S&P futures with borrowed exposure, so they win in a rising market and fall harder in a crash. Better return per unit of risk (Sharpe) than SPY over the same dates: none.

### Options

| Strategy | Data | From | Capital in | Profit | SPY profit | Worst drop | SPY worst drop | Sharpe | SPY Sharpe | Trades |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S&P plus VIX calls | options index | 2017 | $10,000 | **$21,366** | $27,943 | -30% | -34% | 0.67 | 0.69 | 119 |
| Buy put protection | options index | 2017 | $10,000 | **$17,935** | $27,799 | -23% | -34% | 0.67 | 0.69 | 119 |
| Collar | options index | 2017 | $10,000 | **$16,372** | $27,943 | -18% | -34% | 0.65 | 0.69 | 119 |
| Covered calls, 30 delta | options index | 2017 | $10,000 | **$14,919** | $27,943 | -32% | -34% | 0.51 | 0.69 | 119 |
| Covered calls, 2% higher | options index | 2017 | $10,000 | **$14,156** | $27,799 | -31% | -34% | 0.50 | 0.69 | 119 |
| Nasdaq covered call fund (QYLD) | real fund | 2017 | $10,000 | **$13,523** | $27,799 | -25% | -34% | 0.46 | 0.69 | 1 |
| Covered call fund (XYLD) | real fund | 2017 | $10,000 | **$11,466** | $27,799 | -33% | -34% | 0.43 | 0.69 | 1 |
| Sell S&P puts monthly | options index | 2017 | $10,000 | **$10,375** | $27,943 | -30% | -34% | 0.34 | 0.69 | 119 |
| Option income fund (JEPI) | real fund | 2020 | $10,000 | **$9,708** | $16,919 | -14% | -24% | 0.73 | 0.79 | 1 |
| Covered calls, at the money | options index | 2017 | $10,000 | **$9,223** | $27,799 | -30% | -34% | 0.37 | 0.69 | 119 |
| Sell S&P puts weekly | options index | 2017 | $10,000 | **$660** | $27,799 | -30% | -34% | -0.09 | 0.69 | 517 |
| Iron condor | options index | 2017 | $10,000 | **$314** | $27,799 | -21% | -34% | -0.26 | 0.69 | 119 |
| Iron butterfly | options index | 2017 | $10,000 | **-$2,680** | $27,943 | -45% | -34% | -0.43 | 0.69 | 119 |
| Crash protection fund (TAIL) | real fund | 2017 | $10,000 | **-$5,172** | $26,049 | -55% | -34% | -0.60 | 0.67 | 1 |

### Futures

| Strategy | Data | From | Capital in | Profit | SPY profit | Worst drop | SPY worst drop | Sharpe | SPY Sharpe | Trades |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [S&P futures at 2x](results/trades_futures/sp_2x.csv) | modelled futures | 2017 | $10,000 | **$67,774** | $27,799 | -61% | -34% | 0.66 | 0.69 | 1 |
| [S&P futures at 2x above the 200-day](results/trades_futures/sp_2x_trend.csv) | modelled futures | 2017 | $10,000 | **$39,548** | $27,799 | -36% | -34% | 0.69 | 0.69 | 30 |
| [Trend following, 12 markets](results/trades_futures/trend.csv) | modelled futures | 2017 | $10,000 | **$12,849** | $27,799 | -32% | -34% | 0.41 | 0.69 | 189 |
| Trend-following futures fund (DBMF) | real fund | 2019 | $10,000 | **$9,608** | $18,354 | -20% | -34% | 0.55 | 0.65 | 1 |
| [Turtle breakouts, 12 markets](results/trades_futures/turtle.csv) | modelled futures | 2017 | $10,000 | **$2,796** | $27,799 | -25% | -34% | 0.09 | 0.69 | 552 |
| [Short VIX futures](results/trades_futures/vix_short.csv) | real futures prices | 2017 | $10,000 | **$429** | $27,943 | -26% | -34% | -0.15 | 0.69 | 123 |
| [Short or long VIX futures](results/trades_futures/vix_both.csv) | real futures prices | 2017 | $10,000 | **-$2,471** | $27,943 | -51% | -34% | -0.29 | 0.69 | 164 |
| Short VIX fund (SVXY) | real fund | 2017 | $10,000 | **-$4,320** | $27,799 | -95% | -34% | 0.21 | 0.69 | 1 |

For option indexes, trades counts how many times the option was replaced. A real fund is one purchase.

### What happened in crashes

| Strategy | 2008 crash | Feb 2018 | 2020 crash | 2022 |
|---|---:|---:|---:|---:|
| S&P futures at 2x | -83% | -20% | -61% | -46% |
| S&P futures at 2x above the 200-day | -10% | -20% | -36% | -20% |
| S&P plus VIX calls | -44% | -10% | 28% | -30% |
| Buy put protection | -42% | -7% | -12% | -22% |
| Collar | n/a | -8% | -15% | -17% |
| Covered calls, 30 delta | -47% | -9% | -32% | -22% |
| Covered calls, 2% higher | -45% | -9% | -31% | -22% |
| Nasdaq covered call fund (QYLD) | n/a | -7% | -24% | -24% |
| Trend following, 12 markets | n/a | -14% | -3% | 39% |
| Covered call fund (XYLD) | n/a | -9% | -33% | -18% |
| Sell S&P puts monthly | -35% | -7% | -29% | -14% |
| Option income fund (JEPI) | n/a | n/a | n/a | -12% |
| Trend-following futures fund (DBMF) | n/a | n/a | -7% | 32% |
| Covered calls, at the money | -40% | -8% | -30% | -18% |
| Turtle breakouts, 12 markets | n/a | -10% | 14% | 18% |
| Sell S&P puts weekly | -26% | -9% | -25% | -20% |
| Short VIX futures | 8% | 0% | 0% | -7% |
| Iron condor | 1% | -5% | -9% | -6% |
| Short or long VIX futures | 63% | 1% | 33% | -18% |
| Iron butterfly | -2% | -4% | -3% | -5% |
| Short VIX fund (SVXY) | n/a | -93% | -55% | -23% |
| Crash protection fund (TAIL) | n/a | 6% | 28% | -4% |

### Is $10,000 enough?

- **Selling SPY puts or covered calls: no.** One contract covers 100 shares, about $72,870 at today's price. A fund such as XYLD is the small-account route.
- **One Micro S&P future: only just.** It controls about $37,074 of stock, 3.7 times a $10,000 account, so a 10% market fall would lose about $3,707.
- **Trend following across 12 markets: no.** With whole contracts, small accounts can only hold a few of them:

| Account | Markets it could trade | Return since 2017 | Worst drop | Peak margin used |
|---|---:|---:|---:|---:|
| $10,000 | 3 of 12 | 59% | -10% | 29% |
| $25,000 | 10 of 12 | 63% | -26% | 44% |
| $50,000 | 11 of 12 | 101% | -30% | 57% |
| $100,000 | 12 of 12 | 187% | -33% | 47% |
| $250,000 | 12 of 12 | 95% | -31% | 55% |
| $1,000,000 | 12 of 12 | 128% | -32% | 53% |

One Micro S&P contract in a $10,000 account, from its launch in May 2019:

| Plan | Profit | SPY profit | Worst drop | SPY worst drop | Trades |
|---|---:|---:|---:|---:|---:|
| Hold 1 Micro S&P contract | $22,983 | $18,185 | -46% | -34% | 1 |
| 1 contract, only above the 200-day average | $18,331 | $18,185 | -28% | -34% | 23 |

The contract was about 1.5 times the account in 2019. Starting today it would be more than twice that leverage, so do not expect the same worst drop.

### Before 2017

| Strategy | From | Profit | SPY profit | Worst drop | SPY worst drop | Sharpe |
|---|---:|---:|---:|---:|---:|---:|
| Short VIX futures | 2007 | $22,042 | $9,340 | -10% | -55% | 1.32 |
| Short or long VIX futures | 2007 | $35,035 | $9,340 | -14% | -55% | 1.26 |
| Short VIX fund (SVXY) | 2011 | $76,399 | $13,001 | -68% | -13% | 0.97 |
| Covered call fund (XYLD) | 2013 | $3,267 | $5,242 | -12% | -13% | 0.76 |
| Nasdaq covered call fund (QYLD) | 2013 | $1,555 | $3,366 | -12% | -13% | 0.48 |
| Trend following, 12 markets | 2008 | $6,630 | $11,139 | -34% | -47% | 0.43 |
| S&P futures at 2x above the 200-day | 2000 | $29,305 | $10,711 | -44% | -55% | 0.43 |
| Turtle breakouts, 12 markets | 2008 | $5,894 | $11,139 | -29% | -47% | 0.41 |
| S&P plus VIX calls | 2006 | $8,148 | $11,465 | -44% | -55% | 0.35 |
| Sell S&P puts monthly | 2000 | $14,709 | $10,711 | -37% | -55% | 0.34 |
| Covered calls, at the money | 2002 | $9,039 | $15,901 | -41% | -55% | 0.29 |
| S&P futures at 2x | 2000 | $11,683 | $10,711 | -83% | -55% | 0.28 |
| Covered calls, 30 delta | 2000 | $12,461 | $10,711 | -47% | -55% | 0.27 |
| Covered calls, 2% higher | 2000 | $11,333 | $10,711 | -45% | -55% | 0.24 |
| Sell S&P puts weekly | 2006 | $3,920 | $11,835 | -29% | -55% | 0.23 |
| Iron condor | 2000 | $6,543 | $10,711 | -18% | -55% | 0.21 |
| Collar | 2008 | $761 | $11,056 | -28% | -47% | 0.13 |
| Buy put protection | 2000 | $3,937 | $10,711 | -43% | -55% | 0.10 |
| Iron butterfly | 2000 | $2,456 | $10,711 | -37% | -55% | 0.03 |

### How real is this data?

- **Options index:** Cboe's own strategy indexes. They use real traded option prices and include dividends, but they are paper portfolios with no fees. We subtract the same trading cost as elsewhere each time the option is replaced. Values from before an index launched were back-filled by Cboe.
- **Modelled futures:** fund returns minus the T-bill rate, which is close to what a futures contract earns. For the S&P 500 this matched real futures month by month (0.997 correlation). Oil and gas use funds that hold futures, so their rolling losses are included. We charge for every roll, and position sizes use each contract's real dollar value.
- **Real futures prices:** daily settlement prices of every VIX contract from Cboe, with one full tick (0.05) of cost per side. The one-tenth-size Mini VIX future only began in 2020, so a small account could not have traded this before then.
- Margin is assumed to be 10% of contract value. Brokers can raise it without notice, usually during a crash.

**Not tested:** options on single stocks, same-day (0DTE) options, the wheel, spreads around earnings, and anything else that needs years of historical option quotes. The one free source we found, DoltHub, had no SPY quotes on the 2019 days we checked, and its public query service was too slow to run full tests on. Strategies based on the gap between futures months are also untested, except for VIX.

## Convertibles, preferred stock, IPOs and inverse funds

**0 of 10 beat holding SPY over the same dates.** These are real funds, so their fees are included. Each is bought once with $10,000 and held, with dividends reinvested.

### Convertible bonds

| Fund | Bought | Profit | SPY profit | Worst drop | SPY worst drop | Sharpe | SPY Sharpe | Result |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Convertible bond fund (CWB) | 2017-01-03 | **$16,492** | $27,799 | -32% | -34% | 0.56 | 0.69 | Made money, lost to buy and hold |
| Convertible bond fund (ICVT) | 2017-01-03 | **$18,009** | $27,799 | -33% | -34% | 0.57 | 0.69 | Made money, lost to buy and hold |

### Preferred stock

| Fund | Bought | Profit | SPY profit | Worst drop | SPY worst drop | Sharpe | SPY Sharpe | Result |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Preferred stock fund (PFF) | 2017-01-03 | **$2,967** | $27,799 | -34% | -34% | 0.07 | 0.69 | Made money, lost to buy and hold |
| Preferred stock fund (PGX) | 2017-01-03 | **$1,790** | $27,799 | -34% | -34% | 0.00 | 0.69 | Made money, lost to buy and hold |

### IPOs

| Fund | Bought | Profit | SPY profit | Worst drop | SPY worst drop | Sharpe | SPY Sharpe | Result |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| New IPO fund (IPO) | 2017-01-03 | **$13,474** | $27,799 | -69% | -34% | 0.35 | 0.69 | Made money, lost to buy and hold |
| Larger IPO fund (FPX) | 2017-01-03 | **$21,602** | $27,799 | -43% | -34% | 0.49 | 0.69 | Made money, lost to buy and hold |

### Bets against the market

| Fund | Bought | Profit | SPY profit | Worst drop | SPY worst drop | Sharpe | SPY Sharpe | Result |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Inverse S&P 500 fund (SH) | 2017-01-03 | **-$7,106** | $27,799 | -73% | -34% | -0.73 | 0.69 | Lost money |
| 2x inverse S&P 500 fund (SDS) | 2017-01-03 | **-$9,501** | $27,799 | -96% | -34% | -0.71 | 0.69 | Lost money |
| Inverse Nasdaq fund (PSQ) | 2017-01-03 | **-$8,560** | $27,799 | -87% | -34% | -0.84 | 0.69 | Lost money |
| 3x inverse Nasdaq fund (SQQQ) | 2017-01-03 | **-$9,996** | $27,799 | -100% | -34% | -0.83 | 0.69 | Lost money |

### In crashes

| Fund | 2008 crash | Feb 2018 | 2020 crash | 2022 |
|---|---:|---:|---:|---:|
| Convertible bond fund (CWB) | n/a | -7% | -32% | -22% |
| Convertible bond fund (ICVT) | n/a | -7% | -32% | -22% |
| Preferred stock fund (PFF) | -64% | -2% | -31% | -19% |
| Preferred stock fund (PGX) | n/a | -2% | -27% | -20% |
| New IPO fund (IPO) | n/a | -4% | -33% | -51% |
| Larger IPO fund (FPX) | -55% | -9% | -37% | -33% |
| Inverse S&P 500 fund (SH) | 93% | 11% | 42% | 29% |
| 2x inverse S&P 500 fund (SDS) | 196% | 22% | 90% | 56% |
| Inverse Nasdaq fund (PSQ) | 73% | 11% | 31% | 41% |
| 3x inverse Nasdaq fund (SQQQ) | n/a | 34% | 84% | 121% |

### From each fund's launch to the end of 2016

| Fund | From | Profit | SPY profit | Worst drop | SPY worst drop |
|---|---:|---:|---:|---:|---:|
| Convertible bond fund (CWB) | 2009-04-16 | $12,495 | $20,478 | -17% | -19% |
| Preferred stock fund (PFF) | 2007-03-30 | $4,396 | $9,264 | -66% | -55% |
| Preferred stock fund (PGX) | 2008-01-31 | $2,792 | $10,249 | -66% | -51% |
| New IPO fund (IPO) | 2013-10-16 | $489 | $3,986 | -37% | -13% |
| Larger IPO fund (FPX) | 2006-05-24 | $21,490 | $12,206 | -56% | -55% |
| Inverse S&P 500 fund (SH) | 2006-06-21 | -$6,728 | $12,408 | -81% | -55% |
| 2x inverse S&P 500 fund (SDS) | 2006-07-13 | -$9,341 | $12,149 | -97% | -55% |
| Inverse Nasdaq fund (PSQ) | 2006-06-21 | -$8,044 | $12,408 | -87% | -55% |
| 3x inverse Nasdaq fund (SQQQ) | 2010-02-11 | -$9,894 | $14,123 | -99% | -19% |

### What this does not show

- **Buying an IPO at its offering price.** These funds buy after trading starts. Professor Jay Ritter's [study of 9,253 US IPOs from 1980 to 2024](https://site.warrington.ufl.edu/ritter/files/IPOs-long-run-returns-on-IPOs.pdf) found an average first-day gain of 18.9% over the offering price. Bought at the first day's close instead, they trailed the overall market by an average of 20.5 points over the next three years. Ordinary buyers often cannot get shares at the offering price, especially in the popular ones.
- **Short-term bets against the market.** Inverse funds reset every day, so over months they drift away from the exact opposite of the market. We only test buying and holding them.
- **Picking single convertibles or preferred shares.** We found no free price history for those.

## Could borrowing or options grow a small account?

**Sometimes, but the same plans can lose almost everything.** In the good years since 2017, borrowing beat plain SPY, and a cheap loan nearly doubled its profit. Started in 2000, a margin loan made less than plain SPY and was down about 90% along the way. Putting the whole account into monthly calls lost at least 90% within five years from every starting month we tested.

### Every possible start: $10,000 held for 5 years

One test for each starting month since 2000 (264 starts). They overlap, so treat the percentages as rough.

| Plan | Made money | Beat SPY | Forced sale by broker | Lost 90% or more at some point | Typical ending | Worst ending |
|---|---:|---:|---:|---:|---:|---:|
| Hold SPY, no borrowing | 88% | n/a | n/a | 0% | $17,179 | $7,012 |
| Margin loan, cheap broker (T-bills + 1.2%) | 71% | 66% | 34% | 0% | $22,721 | $3,079 |
| Margin loan, big broker (T-bills + 8%) | 67% | 55% | 39% | 0% | $17,863 | $1,872 |
| 2x fund (SSO) | 73% | 67% | n/a | 0% | $22,284 | $3,015 |
| 3x fund (UPRO) | 70% | 64% | n/a | 23% | $25,527 | $1,108 |
| Calls at today's price, 5% of account a month | 81% | 58% | n/a | 0% | $17,393 | $6,279 |
| Calls at today's price, 25% of account a month | 58% | 50% | n/a | 28% | $16,794 | $107 |
| Calls at today's price, everything each month | 0% | 0% | n/a | 100% | $1 | $0 |
| Calls 2% higher, 5% of account a month | 58% | 12% | n/a | 0% | $11,560 | $4,408 |
| Calls 2% higher, everything each month | 0% | 0% | n/a | 100% | $0 | $0 |

### Starting in January 2017, a good time, with $10,000

| Plan | Ends with | Profit | Worst drop | Wiped out? | Detail |
|---|---:|---:|---:|---:|---:|
| Hold SPY, no borrowing | $37,784 | **$27,784** | -34% | no |  |
| Margin loan, cheap broker (T-bills + 1.2%) | $61,104 | **$51,104** | -51% | no | $4,465 interest, 0 forced sales |
| Margin loan, big broker (T-bills + 8%) | $47,077 | **$37,077** | -59% | no | $18,491 interest, 0 forced sales |
| 2x fund (SSO) | $67,717 | **$57,717** | -59% | no |  |
| 3x fund (UPRO) | $92,273 | **$82,273** | -77% | no |  |
| Calls at today's price, 5% of account a month | $39,146 | **$29,146** | -15% | no | 56 of 114 bets paid off |
| Calls at today's price, 25% of account a month | $111,037 | **$101,037** | -85% | no | 59 of 119 bets paid off |
| Calls at today's price, everything each month | $75 | **-$9,925** | -100% | yes | 1 of 3 bets paid off |
| Calls 2% higher, 5% of account a month | $23,315 | **$13,315** | -35% | no | 40 of 117 bets paid off |
| Calls 2% higher, everything each month | $10 | **-$9,990** | -100% | yes | 1 of 3 bets paid off |

### Starting in January 2017, a good time, with $500

| Plan | Ends with | Profit | Worst drop | Wiped out? | Detail |
|---|---:|---:|---:|---:|---:|
| Hold SPY, no borrowing | $1,889 | **$1,389** | -34% | no |  |
| 2x fund (SSO) | $3,386 | **$2,886** | -59% | no |  |
| 3x fund (UPRO) | $4,614 | **$4,114** | -77% | no |  |
| Calls at today's price, 5% of account a month | $640 | **$140** | -0% | no | could not afford one contract |
| Calls at today's price, 25% of account a month | $640 | **$140** | -0% | no | could not afford one contract |
| Calls at today's price, everything each month | $149 | **-$351** | -93% | no | 1 of 3 bets paid off |
| Calls 2% higher, 5% of account a month | $640 | **$140** | -0% | no | could not afford one contract |
| Calls 2% higher, everything each month | $5 | **-$495** | -100% | yes | 1 of 3 bets paid off |

### Starting in January 2000, a bad time, with $10,000

| Plan | Ends with | Profit | Worst drop | Wiped out? | Detail |
|---|---:|---:|---:|---:|---:|
| Hold SPY, no borrowing | $80,420 | **$70,420** | -55% | no |  |
| Margin loan, cheap broker (T-bills + 1.2%) | $50,240 | **$40,240** | -89% | no | $3,091 interest, 2 forced sales |
| Margin loan, big broker (T-bills + 8%) | $11,530 | **$1,530** | -96% | yes | $6,835 interest, 4 forced sales |
| 2x fund (SSO) | $93,576 | **$83,576** | -89% | no |  |
| 3x fund (UPRO) | $51,517 | **$41,517** | -98% | yes |  |
| Calls at today's price, 5% of account a month | $57,955 | **$47,955** | -32% | no | 142 of 321 bets paid off |
| Calls at today's price, 25% of account a month | $675 | **-$9,325** | -96% | yes | 5 of 27 bets paid off |
| Calls at today's price, everything each month | $21 | **-$9,979** | -100% | yes | 0 of 1 bets paid off |
| Calls 2% higher, 5% of account a month | $8,664 | **-$1,336** | -66% | no | 85 of 257 bets paid off |
| Calls 2% higher, everything each month | $17 | **-$9,983** | -100% | yes | 0 of 2 bets paid off |

### Starting in January 2000, a bad time, with $500

| Plan | Ends with | Profit | Worst drop | Wiped out? | Detail |
|---|---:|---:|---:|---:|---:|
| Hold SPY, no borrowing | $4,021 | **$3,521** | -55% | no |  |
| 2x fund (SSO) | $4,679 | **$4,179** | -89% | no |  |
| 3x fund (UPRO) | $2,576 | **$2,076** | -98% | yes |  |
| Calls at today's price, 5% of account a month | $839 | **$339** | -0% | no | could not afford one contract |
| Calls at today's price, 25% of account a month | $650 | **$150** | -22% | no | 0 of 1 bets paid off |
| Calls at today's price, everything each month | $36 | **-$464** | -95% | yes | 0 of 2 bets paid off |
| Calls 2% higher, 5% of account a month | $839 | **$339** | -0% | no | could not afford one contract |
| Calls 2% higher, everything each month | $22 | **-$478** | -97% | yes | 0 of 1 bets paid off |

### Details

- **Margin loans** need at least $2,000 of your own money in the US, so they are missing from the $500 tables. We borrow as much as you put in, never add cash, and the broker sells when your share falls below 30%. Loan rates are T-bills plus 1.2% or 8.0%, set to match December 2026 prices of about 5.5% and 12.3%.
- **2x and 3x funds** borrow inside the fund, so you cannot owe money or get a margin call. Before the funds launched (2006 and 2009) we use a model. Where both exist, the model earned 15.1% a year against the real 14.8% for 2x, and 31.3% against 30.7% for 3x.
- **Call options are modelled, not real quotes.** We price them from the VIX, tuned so that selling them matches Cboe's real covered-call indexes. One contract at today's price cost about $2,342 on 2026-11-20, so $500 cannot buy one today. Where the $500 tables show a few bets, that is because SPY was cheaper then. Calls at today's price lost money in 55% of months, and calls 2% higher in 67%.
- We compared the model with real quotes from DoltHub's free SPY option data on twelve days from 2020 to 2024. For calls at the money it was typically 2% too cheap, and between 14% too cheap and 17% too dear on single days. Calls 2% higher were less accurate, up to 79% too dear, so trust those rows least.
- The 25%-a-month result is fragile. If calls had cost 5% more, its profit since 2017 falls from $101,037 to $26,372, and at 10% more to $3,512.
- For call plans, the account is checked once a month at expiry, so their real worst drops were deeper than shown.
- Taxes are not included. Monthly options are normally taxed every year.

## Buying last year's best stock

**Since 2017 it turned $10,000 into $3,970,377, against $37,799 for SPY. From 2000 to 2016 the same rule turned $10,000 into $313, against $20,711.**

The rule: on the first trading day of January, put everything in the S&P 500 stock that rose most the year before, hold it all year, then pick again.

| Year | Bought | Its gain the year before | Its gain while held | SPY | Account | SPY account |
|---|---:|---:|---:|---:|---:|---:|
| 2000 | QCOM | 2619% | **-59%** | -11% | $4,123 | $8,938 |
| 2001 | EOG | 213% | **-28%** | -12% | $2,960 | $7,887 |
| 2002 | NVDA | 308% | **-83%** | -22% | $495 | $6,184 |
| 2003 | BSX | 76% | **79%** | 28% | $887 | $7,927 |
| 2004 | WMB | 266% | **68%** | 11% | $1,487 | $8,775 |
| 2005 | ADSK | 210% | **12%** | 5% | $1,661 | $9,199 |
| 2006 | VLO | 128% | **-2%** | 16% | $1,625 | $10,657 |
| 2007 | ATI | 153% | **-5%** | 5% | $1,546 | $11,205 |
| 2008 | NOV | 140% | **-67%** | -37% | $507 | $7,082 |
| 2009 | HRB | 26% | **2%** | 26% | $518 | $8,948 |
| 2010 | THC | 369% | **23%** | 15% | $638 | $10,296 |
| 2011 | NFLX | 219% | **-60%** | 2% | $255 | $10,491 |
| 2012 | ISRG | 80% | **6%** | 16% | $269 | $12,168 |
| 2013 | PHM | 188% | **12%** | 32% | $302 | $16,100 |
| 2014 | NFLX | 298% | **-8%** | 13% | $279 | $18,267 |
| 2015 | LUV | 126% | **2%** | 1% | $285 | $18,493 |
| 2016 | NFLX | 134% | **10%** | 12% | $313 | $20,711 |
| 2017 | NVDA | 227% | **88%** | 22% | $588 | $25,207 |
| 2018 | NRG | 134% | **41%** | -5% | $826 | $24,055 |
| 2019 | AMD | 80% | **151%** | 31% | $2,076 | $31,566 |
| 2020 | AMD | 148% | **100%** | 18% | $4,151 | $37,353 |
| 2021 | TSLA | 743% | **47%** | 29% | $6,118 | $48,084 |
| 2022 | DVN | 196% | **63%** | -18% | $9,994 | $39,344 |
| 2023 | OXY | 119% | **-4%** | 26% | $9,560 | $49,643 |
| 2024 | NVDA | 239% | **175%** | 25% | $26,258 | $61,998 |
| 2025 | PLTR | 340% | **136%** | 18% | $61,969 | $72,983 |
| 2026 | WDC | 284% | **102%** | 8% | $125,452 | $78,855 |

Started in 2000, the account was still behind SPY at the end of 2025.

### More than one stock

| Plan | 2000 to 2016 | Since 2017 | 2000 to now | After tax, 2000 to now | Worst drop since 2000 | Chance of luck since 2000, alone |
|---|---:|---:|---:|---:|---:|---:|
| Last year's best stock | $313 | $3,970,377 | **$125,452** | $97,462 | -98% | 7% |
| Last year's best 3 stocks | $27,408 | $641,307 | **$1,741,838** | $945,121 | -76% | under 1% |
| Last year's best 5 stocks | $16,361 | $172,513 | **$280,531** | $175,007 | -74% | 3% |
| Last year's best 10 stocks | $17,628 | $88,331 | **$155,741** | $106,258 | -71% | 8% |
| Last year's best 50 stocks | $26,521 | $44,534 | **$118,618** | $83,297 | -61% | 12% |

SPY over the same dates: $20,711, $37,799 and $78,855, or $65,357 after tax. Its worst drop was -55%.

### Does it have to be January?

The same rule, but picking the best stock of the last 12 months at the start of a different month:

| Picked each | Since 2017 | Worst drop since 2017 | 2000 to now |
|---|---:|---:|---:|
| February | $329,443 | -65% | $29,242 |
| March | $240,786 | -75% | $33,364 |
| April | $1,236 | -97% | $202 |
| May | $782 | -95% | $153 |
| June | $11,271 | -75% | $2,936 |
| July | $36,932 | -84% | $2,053 |
| August | $9,979 | -87% | $2,642 |
| September | $9,225 | -90% | $684 |
| October | $9,325 | -83% | $630 |
| November | $41,959 | -68% | $11,379 |
| December | $209,698 | -59% | $257,638 |

4 of the 11 other months beat SPY since 2017, and 1 of 11 since 2000.

### How far to trust it

- It beat SPY in 14 of 27 calendar years, and in 8 of 18 ten-year stretches.
- Its worst drop was -65% since 2017 and -98% since 2000.
- Chance of luck since 2017 is 22.4% after counting all 1,071 tests, but that only looks at the good stretch. Over the full history it is 7% even before allowing for the other tests.
- **How stocks were chosen:** only companies in the S&P 500 at each year end, and listed for that whole year. Our free prices cover 194 of about 500 companies for the first pick and 488 for the latest. Missing ones mostly failed or were bought, so early results are less certain and may name the wrong winner. The winners for 2015 to 2024 match [a published list](https://finviz.com/news/266652/the-sp-500s-best-stock-in-2025-may-soar-in-2026-as-the-artificial-intelligence-ai-boom-continues-hint-not-palantir). That list names Sandisk for 2025. It is left out here because it only began trading in February 2025.
- From the 30 Dow stocks as they stood at the end of 2016, the same rule turned $10,000 into $114,278 since 2017.
- Holding from one January to the next is often a few days short of the full year needed for the lower tax rate.

## The short list

**None of them passes all four tests.** We fixed five candidates and the tests before looking at any result: a strategy has to beat SPY after tax, beat it in most five-year stretches, stay ahead without its two best years, and have under a 5% chance of luck counting everything we have tried.

| $10,000 from 2016 to 2026 | Before tax | After tax | End of 2023 | Without its two best years | SPY without those years | Worst drop |
|---|---:|---:|---:|---:|---:|---:|
| Yearly pick | $128,213 | **$86,680** | $27,935 | $37,342 (2025 and 2026) | $34,074 | -50% |
| Blend of all 36 | $94,075 | **$65,626** | $30,450 | $41,925 (2025 and 2026) | $34,074 | -48% |
| MTUM fund | $41,965 | **$36,900** | $24,108 | $23,503 (2017 and 2020) | $30,093 | -34% |
| SPMO fund | $56,094 | **$48,748** | $28,145 | $30,101 (2020 and 2024) | $29,326 | -31% |
| PDP fund | $32,876 | **$29,390** | $21,516 | $21,518 (2020 and 2026) | $33,897 | -35% |

SPY: $43,338, $37,929 after tax, $27,284 at the end of 2023, worst drop -34%.

| Candidate | Beats SPY after tax | Beats SPY in most five-year stretches | Still ahead without its two best years | Under 5% chance of luck, counting everything tried | Luck: this one alone | Luck: every version of this idea | Luck: everything tried |
|---|---:|---:|---:|---:|---:|---:|---:|
| Yearly pick | Yes | Yes, 82% | Yes | **No** | 3% | 87% | over 99% |
| Blend of all 36 | Yes | Yes, 82% | Yes | **No** | 4% | 92% | over 99% |
| MTUM fund | **No** | **No**, 26% | **No** | **No** | 49% | over 99% | over 99% |
| SPMO fund | Yes | Yes, 86% | Yes | **No** | 16% | over 99% | over 99% |
| PDP fund | **No** | **No**, 8% | **No** | **No** | 80% | over 99% | over 99% |

Everything tried is 4,166 tests, including timing rules on single stocks that have little to do with these. Counting only the 3,095 versions of buying recent winners is kinder, and none pass that way either.

| Year | Yearly pick | Blend of all 36 | MTUM fund | SPMO fund | PDP fund | SPY |
|---|---:|---:|---:|---:|---:|---:|
| 2016 | 13% | 22% | 7% | 7% | 4% | 14% |
| 2017 | 45% | 29% | 37% | 28% | 23% | 22% |
| 2018 | -18% | -10% | -2% | -1% | -6% | -5% |
| 2019 | 27% | 30% | 27% | 26% | 33% | 31% |
| 2020 | 42% | 26% | 30% | 28% | 37% | 18% |
| 2021 | 6% | 19% | 13% | 23% | 8% | 29% |
| 2022 | 6% | -4% | -18% | -10% | -24% | -18% |
| 2023 | 4% | 16% | 9% | 18% | 21% | 26% |
| 2024 | 34% | 38% | 33% | 46% | 26% | 25% |
| 2025 | 63% | 36% | 22% | 27% | 8% | 18% |
| 2026 | 111% | 65% | 7% | 8% | 12% | 8% |

- **The blend** holds about 89 stocks and places about 682 orders a year. At 0.20% a trade instead of 0.05% it ends with $88,249.
- **The yearly pick** ended between $86,532 and $164,533 depending on its start day. Its strategy list was made after seeing these years, and so was the blend's.
- **Real funds** cannot benefit from hindsight in our rules or from missing companies. But we could only choose from funds that are still open, and one of three doing well is not proof. Chance of luck for SPMO alone is 16%.

### Full records

| Candidate | Since | Grew to | SPY | After tax | SPY after tax | Five-year stretches that beat SPY | Worst drop |
|---|---:|---:|---:|---:|---:|---:|---:|
| MTUM fund | 2013-04-19 | $61,421 | $59,438 | $53,135 | $51,169 | 49% | -34% |
| SPMO fund | 2015-10-13 | $57,654 | $43,561 | $50,041 | $38,091 | 87% | -31% |
| PDP fund | 2007-03-02 | $57,869 | $74,788 | $50,426 | $62,942 | 23% | -59% |
| Blend of all 36 | 2000-01-03 | $335,934 | $78,855 | $191,994 | $65,357 | 75% | -66% |

The blend's record before 2016 is flattered by failed companies missing from free prices.

### Does buying recent winners work at all?

Kenneth French's library goes back to 1927 and keeps companies that failed. After trading costs, before tax:

| Stocks held | Years | Yearly return | Whole market | Five-year stretches ahead | Worst drop |
|---|---:|---:|---:|---:|---:|
| Momentum, top 10% | 1927 to 1999 | 18.7% | 11.0% | 91% | -76% |
| Momentum, top 10% | 2000 to 2015 | 5.3% | 4.4% | 56% | -51% |
| Momentum, top 10% | 2016 to 2026 | 16.7% | 14.6% | 51% | -31% |
| Momentum, top 10% | 1927 to 2026 | 16.2% | 10.3% | 85% | -76% |
| Momentum, large stocks only | 1927 to 1999 | 14.9% | 11.0% | 88% | -77% |
| Momentum, large stocks only | 2000 to 2015 | 5.2% | 4.4% | 75% | -48% |
| Momentum, large stocks only | 2016 to 2026 | 13.4% | 14.6% | 10% | -24% |
| Momentum, large stocks only | 1927 to 2026 | 13.1% | 10.3% | 81% | -77% |

The idea has a long record: the strongest 10% of stocks returned 16.2% a year against 10.3%. Most of that came before 2000. Since 2016 the large-stock version returned 13.4% against 14.6%.

## Picking a new strategy every year

**Choosing again every January turned $10,000 into $128,213 from 2016 to 2026, against $43,338 for SPY, or $86,680 against $37,929 after tax.** Its worst drop was -50%, against -34%.

Each January it judges all 396 versions from the next section on the years since 2011, takes the one that ended behind SPY in the fewest three-year stretches, and holds it for that year. It never sees the year it is about to trade.

| Year | Strategy chosen | Return | SPY | Account | SPY account | Share of all versions it beat that year |
|---|---:|---:|---:|---:|---:|---:|
| 2016 | Best 3 of the last 9 months, switch every 3 months (rule: all four past-its-peak rules) | **13%** | 14% | $11,300 | $11,383 | 33% |
| 2017 | Best 3 of the last 9 months, switch every 3 months (rule: sales down on a year ago, two reports running) | **45%** | 22% | $16,424 | $13,854 | 92% |
| 2018 | Best 3 of the last 9 months, switch every 3 months (rule: sales down on a year ago, two reports running) | **-18%** | -5% | $13,422 | $13,221 | 43% |
| 2019 | Best 3 of the last 9 months, switch every 3 months (rule: sales down on a year ago, two reports running) | **27%** | 31% | $17,013 | $17,349 | 96% |
| 2020 | Best 5 of the last 6 months, switch every 6 months (rule: sales down on a year ago, two reports running) | **42%** | 18% | $24,112 | $20,529 | 91% |
| 2021 | Best 5 of the last 9 months, switch every 3 months (rule: sales down on a year ago, two reports running) | **6%** | 29% | $25,459 | $26,427 | 76% |
| 2022 | Best 5 of the last 9 months, switch every 3 months (rule: sales down on a year ago, two reports running) | **6%** | -18% | $26,954 | $21,624 | 38% |
| 2023 | Best 5 of the last 9 months, switch every 3 months (rule: sales down on a year ago, two reports running) | **4%** | 26% | $27,935 | $27,284 | 27% |
| 2024 | Best 5 of the last 9 months, switch every 3 months (rule: sales down on a year ago, two reports running) | **34%** | 25% | $37,342 | $34,074 | 78% |
| 2025 | Best 5 of the last 9 months, switch every 3 months (rule: sales down on a year ago, two reports running) | **63%** | 18% | $60,804 | $40,111 | 90% |
| 2026 | Best 5 of the last 9 months, switch every 3 months (rule: sales down on a year ago, two reports running) | **111%** | 8% | $128,213 | $43,338 | 89% |

It beat SPY in 6 of 11 years and was last behind at the end of 2021.

### How solid is it?

| Leaving out its best years against SPY | This plan | SPY |
|---|---:|---:|
| All years | $128,213 | $43,338 |
| Without 2026 | $60,804 | $40,111 |
| Without 2025, 2026 | $37,342 | $34,074 |
| Without 2022, 2025, 2026 | $35,271 | $41,642 |

- **Chance of luck:** 3% counting this one plan, 34% counting all 38 ways of choosing below. The usual bar is 5%.
- **Against random picks:** drawing one of the 396 versions at random each January gave $55,508 in the middle case, and 1% of random draws did as well as this plan. But 71% of random draws also beat SPY, so much of the lead comes from which strategies are on the list, and we made that list after seeing these years.
- **The ten years before**, 2006 to 2015, choosing on everything since 2000: $33,561 against $19,984 for SPY, with a worst drop of -64% against -55%. Free prices miss many failed companies in those years, which flatters this.

### Other ways of choosing

What the same yearly plan ended with if it judged differently:

| How it chooses | From | Since 2011 | Since 2000 | Last 3 years | Last 5 years | Last 10 years |
|---|---:|---:|---:|---:|---:|---:|
| Fewest three-year stretches behind SPY | All 396 | $128,213 | $35,039 |  | $53,639 | $100,772 |
| Fewest three-year stretches behind SPY | Only the 36 without extra rules | $90,570 | $116,454 |  | $66,188 | $128,597 |
| Fewest one-year stretches behind SPY | All 396 | $146,196 | $62,667 | $71,446 | $72,528 | $69,218 |
| Fewest one-year stretches behind SPY | Only the 36 without extra rules | $82,870 | $73,918 | $68,746 | $118,285 | $166,609 |
| Most money | All 396 | $175,204 | $126,848 | $65,566 | $113,681 | $109,840 |
| Most money | Only the 36 without extra rules | $168,806 | $196,847 | $110,218 | $178,277 | $92,432 |
| Best return for its risk | All 396 | $140,128 | $44,995 | $33,095 | $90,002 | $53,097 |
| Best return for its risk | Only the 36 without extra rules | $102,174 | $42,129 | $124,358 | $68,751 | $112,925 |

35 of 38 ways beat SPY's $43,338 by 2026, but only 6 of 38 were ahead at the end of 2023. Results ran from $33,095 to $196,847.

### What it would choose next

For 2027, the main plan picks "Best 5 of the last 9 months, switch every 3 months (rule: sales down on a year ago, two reports running)". The 38 ways of choosing name 16 different strategies, so the choice is not clear-cut. This is what the test would do next, not advice.

All ways of choosing are in `results/yearly_choice.csv`.

## Skipping stocks past their peak, and leaving on warning signs

**The full set of rules made things worse.** With everything together, the middle strategy turned $10,000 into $18,975 from 2019 to 2026, against $60,627 without the rules and $32,781 for SPY.

We added seven rules to 36 recent-winner strategies. The rules and the split were fixed first. We chose on 2011 to 2018 and tested on 2019 to 2026, because free sales data starts around 2011 and that gives two equal halves.

### What each rule did

| Rule added | Change in money, 2011 to 2018 | Change in money, 2019 to 2026 | Strategies it helped, 2019 to 2026 | Middle result, 2019 to 2026 | Worst drop, 2019 to 2026 |
|---|---:|---:|---:|---:|---:|
| No extra rules |  |  |  | $60,627 | -49% |
| No new all-time high in 3 years | +14% | -23% | 1 of 36 | $47,289 | -56% |
| Price over 3 times its 5-year average | +1% | +1% | 19 of 36 | $60,097 | -41% |
| Sales down on a year ago, two reports running | +11% | +5% | 24 of 36 | $63,814 | -49% |
| Lost money, two reports running | +2% | -5% | 11 of 36 | $56,763 | -53% |
| Late report, unreliable accounts or bankruptcy notice in the past year | +0% | +2% | 29 of 36 | $62,578 | -49% |
| Fell 15% more than SPY in one day in the past 3 months | -2% | -19% | 2 of 36 | $48,109 | -50% |
| SPY under its 10-month average while news mood is below normal | -11% | -66% | 0 of 36 | $20,159 | -50% |
| All four past-its-peak rules | +6% | -21% | 3 of 36 | $46,992 | -41% |
| All three warning rules | -12% | -67% | 0 of 36 | $19,255 | -50% |
| Everything together | -9% | -70% | 0 of 36 | $18,975 | -39% |

SPY: $23,364 for 2011 to 2018 and $32,781 since 2019, worst drop -34%.

- **Helped in both halves:** price over 3 times its 5-year average; sales down on a year ago, two reports running; late report, unreliable accounts or bankruptcy notice in the past year. The gains were small.
- **The market warning cost the most.** It sold after falls and missed the rebounds. It did work from 2000 to 2010, cutting the middle worst drop from -68% to -39%.

### Choosing one strategy, then testing it

Out of all 396 versions, the one behind SPY in the fewest three-year stretches of 2011 to 2018 was "Best 3 of the last 9 months, switch every 3 months" with the rule "sales down on a year ago, two reports running".

| Choice | Extra rules | 2011 to 2018 | 2019 to 2026 | After tax | Three-year stretches behind SPY | Worst drop |
|---|---:|---:|---:|---:|---:|---:|
| Best 3 of the last 9 months, switch every 3 months | Sales down on a year ago, two reports running | $61,961 | **$168,697** | $113,441 | 22% | -55% |
| Best 10 of the last 9 months, switch every month | No extra rules | $36,645 | **$51,852** | $40,952 | 62% | -44% |
| Best 3 of the last 6 months, switch every 3 months | Everything together | $35,258 | **$21,576** | $18,647 | 67% | -49% |

SPY: $32,781, $29,647 after tax. The first row is the best of everything, the second the best with no extra rules, the third the best with all rules.

- **Much of its lead came late.** At the end of 2023 it had $25,487 against $20,637 for SPY.
- **A narrow choice.** 4 versions tied on the rule when choosing, and the tie went to the one with the most money. The tied ones ended the test between $37,076 and $168,697.
- **Chance of luck** in the test years is 1%, counting this one choice only. The usual bar is 5%.
- **Choosing again every year** is tested in the section above.

### Winners the rules skipped

Each month we took the 20 strongest S&P 500 stocks of the last 6 months and checked how the skipped ones did over the next year:

| Rule | Skipped | Average next year, skipped | Average next year, kept | Skipped ones that lost over 20% | Kept ones that lost over 20% |
|---|---:|---:|---:|---:|---:|
| No new all-time high in 3 years | 1211 of 3580 | 18% | 19% | 14% | 13% |
| Price over 3 times its 5-year average | 165 of 3580 | 13% | 19% | 34% | 13% |
| Sales down on a year ago, two reports running | 502 of 3580 | 22% | 18% | 10% | 14% |
| Lost money, two reports running | 174 of 3580 | 18% | 19% | 15% | 14% |
| Late report, unreliable accounts or bankruptcy notice in the past year | 32 of 3580 | 3% | 19% | 25% | 14% |
| Fell 15% more than SPY in one day in the past 3 months | 33 of 3580 | 25% | 18% | 36% | 13% |

| Company | Rule that skipped it | Months skipped | Between | Average gain over the next year |
|---|---:|---:|---:|---:|
| Nvidia | No new all-time high in 3 years | 13 of 74 | 2011-01-31 and 2016-04-29 | 116% |
| Nvidia | Price over 3 times its 5-year average | 39 of 74 | 2016-09-30 and 2025-10-31 | 51% |
| Nvidia | Sales down on a year ago, two reports running | 6 of 74 | 2011-03-31 and 2020-01-31 | 51% |
| AMD | No new all-time high in 3 years | 21 of 46 | 2012-04-30 and 2019-12-31 | 58% |
| AMD | Price over 3 times its 5-year average | 16 of 46 | 2017-03-31 and 2021-12-31 | 35% |
| AMD | Sales down on a year ago, two reports running | 5 of 46 | 2013-05-31 and 2019-08-30 | 44% |
| AMD | Lost money, two reports running | 6 of 46 | 2013-05-31 and 2017-04-28 | -3% |
| AMD | Fell 15% more than SPY in one day in the past 3 months | 3 of 46 | 2018-10-31 and 2018-12-31 | 108% |
| Tesla | No new all-time high in 3 years | 1 of 15 | 2024-11-29 and 2024-11-29 | 29% |
| Tesla | Price over 3 times its 5-year average | 6 of 15 | 2020-12-31 and 2022-01-31 | -24% |
| Tesla | Sales down on a year ago, two reports running | 1 of 15 | 2025-09-30 and 2025-09-30 | -20% |
| Palantir | No new all-time high in 3 years | 1 of 13 | 2024-09-30 and 2024-09-30 | 403% |
| Palantir | Price over 3 times its 5-year average | 11 of 13 | 2024-11-29 and 2025-09-30 | 51% |
| Netflix | Price over 3 times its 5-year average | 7 of 58 | 2011-01-31 and 2018-06-29 | -26% |

### Limits

- Sales and profit come from company reports filed with the SEC. They start in 2009, so those rules do nothing before then. A company whose figures we could not read is never skipped.
- News means late-report notices, notices that old accounts cannot be trusted, bankruptcy notices, and the San Francisco Fed's daily news mood. Free headlines about single companies do not go back far enough.
- The rules were new, but we had already seen how the strategies under them did in the later years, so this is not a fully clean test.
- Companies that failed are still missing from the free prices, so the warning rules cannot show how well they avoid a collapse like Enron.

## Choosing on 2000 to 2014, then testing on 2015 to 2025

**The strategy that looked best in 2000 to 2014 went on to lose to SPY.** It turned $10,000 into $28,257 from 2015 to 2025, against $39,770.

We let the 160 combinations in the two sections below compete using only 2000 to 2014. The winner was the one that ended behind SPY in the fewest five-year stretches, a rule fixed before looking at what came next. It chose "Best 5 stocks of the last 6 months, switch every 3, with safety switch", which had turned $10,000 into $160,458 against $18,267 for SPY.

| Rule for choosing | It chose | 2000 to 2014 | 2015 to 2025 | After tax | Start months that beat SPY | Worst drop |
|---|---:|---:|---:|---:|---:|---:|
| Fewest five-year stretches behind SPY (the rule we fixed first) | Best 5 stocks of the last 6 months, switch every 3, with safety switch | $160,458 | **$28,257** | $23,393 | 1 of 3 | -53% |
| Most money | Best 3 stocks of the last 6 months, switch every 3, with safety switch | $209,158 | **$27,868** | $23,317 | 1 of 3 | -66% |
| Fewest ten-year stretches behind SPY | Best 3 stocks of the last 6 months, switch every 3, with safety switch | $209,158 | **$27,868** | $23,317 | 1 of 3 | -66% |
| Best return for its risk | Best 10 stocks of the last 6 months, switch every 3, with safety switch | $162,483 | **$26,800** | $22,237 | 0 of 3 | -34% |

SPY: $18,267 for 2000 to 2014, $39,770 for 2015 to 2025, $34,879 after tax, worst drop -34%.

- **Its place:** first of 160 when choosing, 109 of 160 afterwards. 75 of the 160 beat SPY in the later period, but the earlier ranking did not point to them.
- **Without the safety switch**, the same rule picks "Best 10 of the last 3 months, switch every month", which turned $10,000 into $33,234 in 2015 to 2025. That also trails SPY.
- **"Best 5 of the last 6 months, switch every 3 months"**, which looked best when we judged on all years, was number 69 of 160 on 2000 to 2014. It ended 2015 to 2025 with $66,814, but only hindsight would have picked it.
- **Its luck score** for 2015 to 2025 is 61%, counting this one choice only. The usual bar is 5%.
- **Other cut years:** choosing with data up to the end of each year from 2009 to 2020 and then running to 2025, the choice beat SPY in 1 of 12.
- **Not a fully clean test:** we had already seen 2015 to 2025 when we decided which combinations to try, which should help the later results, not hurt them.

### Are crashed companies in our data?

They are in the list of index members, so the rules know they existed. Their prices are not in the free Yahoo data, so the rules can never buy them:

| Company | Left the S&P 500 | Prices in our data |
|---|---:|---:|
| Enron | 2001-11-30 | **No** |
| WorldCom | 2002-05-15 | **No** |
| Nortel Networks | 2002-07-22 | **No** |
| Global Crossing | 2001-10-10 | **No** |
| Kmart | 2002-01-17 | **No** |
| Lehman Brothers | 2008-09-17 | **No** |
| Washington Mutual | 2008-09-30 | **No** |
| Bear Stearns | 2008-06-02 | **No** |
| Countrywide | 2008-07-01 | **No** |
| Fannie Mae | 2008-09-11 | **No** |
| Eastman Kodak | 2010-12-20 | **No** |
| Silicon Valley Bank | 2023-03-15 | **No** |
| First Republic | 2023-05-04 | **No** |

We have prices for 195 of 500 members at the end of 1999, 280 of 500 at the end of 2007, 347 of 502 at the end of 2014 and 490 of 503 at the end of 2025. Companies that were bought by others are missing too, so the gap is not only failures.

## Switching more often

We tried 100 combinations: the best 3, 5, 10 or 20 S&P 500 stocks of the last 1, 3, 6, 9 or 12 months, switching every week, 2 weeks, month, 3 months or 6 months. Each started on 5 different days. Amounts are what $10,000 became from the middle start day.

**Best 5 of the last 6 months, switch every 2 weeks** turned $10,000 into $103,722 since 2017, or $70,320 after tax, against $38,073 and $33,339 for SPY. It never lost money over 10 years, but it ended behind SPY in 41% of ten-year stretches, and its worst drop was -70%.

### How often to switch, for the best 5 of the last 6 months

| Combination | 2000 to 2016 | Since 2017 | Since 2017, after tax | Lost money over 10 years | Behind SPY after 10 years | Worst drop |
|---|---:|---:|---:|---:|---:|---:|
| Best 5 of the last 6 months, switch every week | $46,022 | $87,687 | $61,013 | 3% | 44% | -71% |
| Best 5 of the last 6 months, switch every 2 weeks | $71,871 | $103,722 | $70,320 | 0% | 41% | -70% |
| Best 5 of the last 6 months, switch every month | $83,786 | $80,810 | $58,181 | under 1% | 34% | -67% |
| Best 5 of the last 6 months, switch every 3 months | $76,505 | $113,118 | $74,693 | 0% | 6% | -75% |
| Best 5 of the last 6 months, switch every 6 months | $43,614 | $116,566 | $80,659 | 4% | 23% | -73% |

### How far back to look, for the best 5 switched every 2 weeks

| Combination | 2000 to 2016 | Since 2017 | Since 2017, after tax | Lost money over 10 years | Behind SPY after 10 years | Worst drop |
|---|---:|---:|---:|---:|---:|---:|
| Best 5 of the last 1 month, switch every 2 weeks | $27,734 | $21,108 | $17,969 | 10% | 53% | -76% |
| Best 5 of the last 3 months, switch every 2 weeks | $59,848 | $34,048 | $27,730 | under 1% | 49% | -68% |
| Best 5 of the last 6 months, switch every 2 weeks | $71,871 | $103,722 | $70,320 | 0% | 41% | -70% |
| Best 5 of the last 9 months, switch every 2 weeks | $117,805 | $86,488 | $60,852 | 0% | 10% | -66% |
| Best 5 of the last 12 months, switch every 2 weeks | $31,934 | $53,995 | $40,806 | 3% | 55% | -74% |

SPY: $20,711, $38,073 and $33,339 after tax. It lost money in 5% of ten-year stretches, and its worst drop was -55%.

### Best for a long-term investor

15 of 100 combinations beat SPY in both periods and after tax since 2017 from every start day, and never lost money over any ten years. These ended behind SPY least often:

| Combination | 2000 to 2016 | Since 2017 | Since 2017, after tax | Lost money over 10 years | Behind SPY after 10 years | Worst drop |
|---|---:|---:|---:|---:|---:|---:|
| Best 5 of the last 6 months, switch every 3 months | $76,505 | $113,118 | $74,693 | 0% | 6% | -75% |
| Best 10 of the last 9 months, switch every month | $79,120 | $64,463 | $47,138 | 0% | 8% | -62% |
| Best 5 of the last 9 months, switch every 2 weeks | $117,805 | $86,488 | $60,852 | 0% | 10% | -66% |
| Best 5 of the last 9 months, switch every week | $116,920 | $85,623 | $61,075 | 0% | 11% | -66% |
| Best 5 of the last 9 months, switch every month | $90,479 | $95,255 | $65,980 | 0% | 11% | -66% |
| Best 3 of the last 9 months, switch every 2 weeks | $134,440 | $145,401 | $99,980 | 0% | 15% | -70% |
| Best 3 of the last 9 months, switch every week | $147,385 | $103,441 | $73,785 | 0% | 17% | -68% |
| Best 10 of the last 6 months, switch every 3 months | $55,521 | $72,968 | $52,106 | 0% | 22% | -69% |

Looking back 9 months was the most dependable: on average those combinations ended ten years behind SPY 22% of the time, against 35% for 6 months and 63% for 12.

### How far to trust it

- **Trading costs matter.** At 0.20% a trade instead of 0.05%, best 5 of the last 6 months, switch every 2 weeks ends with $78,032 since 2017 instead of $103,722. It places about 165 orders a year.
- **Drops are deep.** The smallest worst drop of any combination is -58%, against -55% for SPY.
- **The early years are flattered**, because many failed companies are missing from free data. Against simply holding every stock we have, best 5 of the last 6 months, switch every 2 weeks ended ten years behind 54% of the time.
- **Choosing on the past.** The combination with the most money in 2000 to 2016 was "Best 3 of the last 9 months, switch every month". Since 2017 it turned $10,000 into $139,218. Across all 100, the link between the two periods' rankings is 0.40, where 1 is a perfect match and 0 is none.
- **Chance of luck** counts all 1,991 tests in this project. It is 95% for best 5 of the last 6 months, switch every 2 weeks. The lowest is 64%, for "Best 3 of the last 9 months, switch every 2 weeks". The usual bar is 5%.
- Ten-year stretches overlap, one starting each month, so they are far fewer independent tests than they look. They are before tax.

All combinations are in `results/fast_switch.csv`.

## A steadier version of last year's best stock

We tried 60 versions: the best 1, 3, 5, 10 or 20 stocks, ranked on the last 12 or 6 months, switching every 12, 6 or 3 months, with and without a safety switch that sits in cash while SPY is under its 10-month average. Each ran from every possible start month, 420 runs in all. Amounts are what $10,000 became in the middle start month.

| Version | 2000 to 2016 | Since 2017 | Start months that beat SPY in both | Ten-year stretches that beat SPY | Worst drop | Chance of luck |
|---|---:|---:|---:|---:|---:|---:|
| Best stock of the last 12 months, switch every 12 | $1,491 | $23,585 | 0 of 12 | 29% | -98% | 100% |
| Best 3 stocks of the last 12 months, switch every 12 | $16,674 | $56,798 | 3 of 12 | 51% | -79% | 97% |
| Best 3 stocks of the last 12 months, switch every 6 | $15,889 | $74,272 | 1 of 6 | 46% | -80% | 92% |
| Best 3 stocks of the last 6 months, switch every 6 | $68,633 | $176,667 | 5 of 6 | 76% | -75% | 27% |
| Best 5 stocks of the last 6 months, switch every 6 | $45,402 | $147,622 | 6 of 6 | 80% | -76% | 39% |
| Best 10 stocks of the last 6 months, switch every 6 | $40,926 | $79,508 | 6 of 6 | 81% | -68% | 45% |
| Best 20 stocks of the last 6 months, switch every 6 | $47,376 | $60,491 | 6 of 6 | 77% | -61% | 62% |

SPY: $20,711 for 2000 to 2016, $38,073 since 2017, worst drop -55%.

**Versions that beat SPY in both periods from every start month, switching every 6 or 12 months:** Best 20 stocks of the last 6 months, switch every 6; Best 10 stocks of the last 6 months, switch every 6; Best 5 stocks of the last 6 months, switch every 6.

### What made a difference

- **Ranking on 6 months beat ranking on 12.** Without the safety switch, 90 of 105 runs beat SPY since 2017 against 74 of 105. In both periods it was 78 against 33.
- **The safety switch cut drops but cost profit.** With it, 32 of 210 runs beat SPY since 2017. Without it, 164 of 210 did.
- **More stocks meant smaller drops**, but every version that beat SPY in both periods still fell further than SPY at its worst.

### Why this is not proven

- **Choosing on the past failed.** Picking the version with the best risk-adjusted return in 2000 to 2016 gives "Best 10 stocks of the last 6 months, switch every 3, with safety switch". Since 2017 it turned $10,000 into $31,020, and 0 of its 3 start months beat SPY. Picking the one with the most money gives "Best 3 stocks of the last 6 months, switch every 3, with safety switch", which turned it into $38,003, with 1 of 3 ahead.
- **The early years are flattered by missing companies.** Simply holding every stock we have prices for turned $10,000 into $57,439 in 2000 to 2016, against $20,711 for SPY, because many failed companies are missing. The version with the best 10 stocks over 6 months ended with $40,926, which is less than that. Since 2017 the gap is not there: holding them all ended with $31,251.
- **A library that includes dead companies shows a much smaller gain.** Its top 10% of stocks by past return turned $10,000 into $24,272 from 2000 to 2016 against $22,719 for the whole market, and $50,382 against $38,585 since 2017.
- **Chance of luck** counts all 420 runs over the full history. The lowest is 9%, for "Best 5 stocks of the last 6 months, switch every 3". The usual bar is 5%. Since 2017, counting all 1,491 tests in this project, the lowest is 95%.

All versions are in `results/steady.csv`.

## Trading one stock at a time

**The rules beat simply holding the same stock in 194 of 952 (20%) tests.** We ran 14 published timing rules on each of 68 well-known stocks, since 2017 or about 14 months after the stock listed.

| Rule | Beat holding the stock | After tax | Beat SPY | Smaller worst drop | Typical profit | Typical profit from holding | Beat holding before 2017 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Volatility managed | **22 of 68** | 17 of 68 | 23 of 68 | 9 of 68 | $12,932 | $16,990 | 46 of 63 |
| Golden cross 50/200 | **19 of 68** | 18 of 68 | 21 of 68 | 51 of 68 | $11,241 | $16,990 | 8 of 63 |
| Internal bar strength | **19 of 68** | 16 of 68 | 13 of 68 | 62 of 68 | $10,770 | $16,990 | 36 of 63 |
| Faber 10-month average | **18 of 68** | 16 of 68 | 17 of 68 | 56 of 68 | $12,561 | $16,990 | 15 of 63 |
| 12-month trend | **17 of 68** | 14 of 68 | 16 of 68 | 49 of 68 | $8,762 | $16,990 | 15 of 63 |
| MACD crossover | **17 of 68** | 14 of 68 | 10 of 68 | 62 of 68 | $8,068 | $16,990 | 4 of 63 |
| 200-day moving average | **16 of 68** | 15 of 68 | 13 of 68 | 58 of 68 | $9,729 | $16,990 | 10 of 63 |
| Double 7s | **13 of 68** | 11 of 68 | 6 of 68 | 58 of 68 | $6,158 | $16,990 | 12 of 63 |
| Sell in May | **13 of 68** | 8 of 68 | 7 of 68 | 52 of 68 | $9,480 | $16,990 | 19 of 63 |
| Bollinger band bounce | **11 of 68** | 10 of 68 | 2 of 68 | 66 of 68 | $6,624 | $16,990 | 5 of 63 |
| Three down days | **11 of 68** | 9 of 68 | 1 of 68 | 68 of 68 | $4,839 | $16,990 | 6 of 63 |
| RSI(2) dip buying | **9 of 68** | 7 of 68 | 2 of 68 | 68 of 68 | $4,466 | $16,990 | 6 of 63 |
| Turn of the month | **8 of 68** | 9 of 68 | 2 of 68 | 68 of 68 | $3,714 | $16,990 | 7 of 63 |
| Overnight only | **1 of 68** | 1 of 68 | 0 of 68 | 9 of 68 | -$7,732 | $16,990 | 5 of 63 |

Typical means the middle stock of the 68, on $10,000. Volatility managed can borrow up to half the account again, so its wins come partly from extra risk.

### Is a win on one stock worth trusting?

- **Wins mostly did not repeat.** Of the 148 winning pairs that could also be tested before 2017, 36% had won back then too. Across all pairs, winners or not, the figure was 22%.
- **None passes a luck test.** The strongest case, Volatility managed on NVDA, still has a 44% chance of being luck after counting all 1,054 tests in this project. The usual bar is 5%.
- Averaged over all the stocks, no rule had a lead over holding that passes the same bar. The best was Volatility managed, with a 91% chance of luck.
- Counting these extra tests also raises the luck score of the best result in the main tests, S&P futures at 2x, to 92%.

### How the choice of stocks tilts this

The 68 stocks were picked because people know them today, so companies that went bust are missing. That makes holding look better than it would have been for stocks picked back then. Holding beat SPY for 22 of the 68. The rules beat holding in 167 of 644 (26%) tests on stocks that trailed SPY, and in 27 of 308 (9%) on stocks that beat it. Rules that step aside help most on stocks that did badly, but you only know which those are afterwards.

Every pair is in `results/single_stocks.csv`.

## After tax, with monthly deposits, and luck

**13 of 102 tests ended ahead of SPY before tax, and 9 of the 96 we could tax ended ahead after tax.** Allowing for all 102 tests, none pass the usual 5% bar for ruling out luck.

These are ending values, not profits. The $100 a month columns are the deposits alone, 119 of them for a test that starts in January 2017. Holding SPY from then ends with $37,799 from $10,000, or $33,339 after tax. The deposits end as $24,906, or $22,868 after tax. The tests that beat SPY before tax:

| Test | From | $10,000 once | After tax | SPY after tax | $100 a month | After tax | SPY after tax | Chance of luck, alone | Chance of luck, all tests | Moves with SPY |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S&P futures at 2x | 2017 | $77,774 | **$55,715** | $33,339 | $38,516 | **$31,065** | $22,868 | 0% | 36% | 2.0x |
| S&P futures at 2x above the 200-day | 2017 | $49,548 | **$37,967** | $33,339 | $29,419 | **$24,867** | $22,868 | 17% | 99% | 1.2x |
| Dow stock momentum + news (news mood is worse than its 1-year average, otherwise SPY) | 2017 | $47,734 | **$35,404** | $33,339 | $28,482 | **$23,745** | $22,868 | 16% | 97% | 0.9x |
| 2x leverage above 200-day + news (papers mention policy worries less than usual, otherwise SPY) | 2017 | $45,953 | **$35,338** | $33,339 | $28,859 | **$24,353** | $22,868 | 21% | 99% | 1.3x |
| S&P 500 momentum + news (news mood is worse than its 1-year average, otherwise SPY) | 2017 | $47,133 | **$34,985** | $33,339 | $30,263 | **$24,928** | $22,868 | 14% | 96% | 1.0x |
| Volatility managed + news (news mood is better than its 1-year average, otherwise SPY) | 2017 | $45,226 | **$34,442** | $33,339 | $27,031 | **$23,044** | $22,868 | 3% | 76% | 1.1x |
| Dow stock momentum | 2017 | $42,334 | **$34,102** | $33,339 | $27,039 | **$23,695** | $22,868 | 33% | 100% | 0.8x |
| Volatility managed | 2017 | $41,532 | **$34,006** | $33,339 | $26,177 | **$23,193** | $22,868 | 34% | 100% | 1.0x |
| 2x leverage above 200-day | 2017 | $40,836 | **$33,839** | $33,339 | $24,908 | **$22,230** | $22,868 | 30% | 100% | 1.2x |
| Volatility managed + news (papers mention policy worries less than usual, otherwise SPY) | 2017 | $42,110 | **$32,326** | $33,339 | $26,089 | **$22,352** | $22,868 | 16% | 97% | 1.1x |
| Sector momentum + news (news mood is worse than its 1-year average, otherwise SPY) | 2017 | $42,258 | **$32,049** | $33,339 | $27,332 | **$22,928** | $22,868 | 31% | 100% | 0.9x |
| Sector momentum | 2017 | $39,633 | **$31,827** | $33,339 | $27,364 | **$23,628** | $22,868 | 39% | 100% | 0.8x |
| Dow stock momentum + news (news mood is worse than its 1-year average, otherwise cash) | 2017 | $38,075 | **$29,058** | $33,339 | $26,365 | **$22,185** | $22,868 | 54% | 100% | 0.4x |

- **Tax rates are a guess:** 22% on interest, bond payouts and gains held a year or less, and 15% on longer gains and most stock dividends. That fits a single person with about $50,400 to $105,700 of taxable income in 2026. State tax is not included. Everything is sold and taxed on the last day. Change the rates in `stockbot/config.py`.
- Futures and pure option tests use the 60% long-term, 40% short-term rule for index contracts. Tests that mix stock and options are not estimated.
- Losses only cancel gains. The yearly $3,000 deduction against wages, wash sales and tax-deductible interest are left out. This keeps results in proportion, so you can scale them to any amount.
- A retirement account such as an IRA would not pay these taxes each year.
- **Chance of luck** is how often a strategy with no real edge would look this good. We remove each strategy's average monthly lead over SPY, shuffle history in blocks of about six months 10,000 times, and count. "All tests" asks how often the best of all 102 would look this good. This is White's Reality Check. The borrowing plans and the ready-made portfolios of every US stock are not counted, so the true chance is a little higher.
- **Moves with SPY** above 1x means the lead came with extra market risk, which the luck score does not penalise.
- Every test, including the news mixes, is in `results/after_tax.csv` and `results/luck.csv`.

## Could the winners be luck?

| Strategy | Edge t-stat | Earlier period | Average invested |
|---|---:|---:|---:|
| Dow stock momentum | 0.5 | not tested | 100% |
| Volatility managed | 0.5 | Worked | 126% |
| 2x leverage above 200-day | 0.5 | Worked | 83% |
| Sector momentum | 0.2 | Worked | 100% |

A t-stat under about 2 means the monthly edge over SPY could easily be chance. With 38 strategies tested, about 3 is a fairer bar, because some will come out ahead by accident. Beat buy and hold in both periods: Volatility managed, 2x leverage above 200-day, Sector momentum.

Do they still win with slightly different settings, or from a different start year?

| Strategy | Nearby settings that also won | Later start years that also won |
|---|---|---|
| Volatility managed | 1 of 3 (cap=2.0) | 5 of 6 (2018, 2020, 2021, 2022, 2023) |
| 2x leverage above 200-day | 2 of 3 (days=100, days=150) | 2 of 6 (2020, 2021) |
| Sector momentum | 1 of 4 (n=2) | 5 of 6 (2018, 2019, 2020, 2021, 2022) |
| Dow stock momentum | 4 of 4 (months=6, months=9, n=5, n=15) | 5 of 6 (2018, 2020, 2021, 2022, 2023) |

## Every US stock, including dead ones, back to 2000

Ready-made portfolios from Kenneth French's free library, which includes companies that went bust. Profit on $10,000. There are no trade lists. The costs use our rough guess of how much each portfolio trades, and small stocks cost more than this in real life.

| Portfolio | 2000 to 2016 | t-stat | 2017 to 2026-10-31 | t-stat | Dot-com crash | 2008 crash |
|---|---:|---:|---:|---:|---:|---:|
| Whole US market | $12,719 |  | $28,585 |  | -45% | -50% |
| Momentum, top 10% | $14,272 | 0.5 | $40,382 | 0.9 | -48% | -51% |
| Momentum, large stocks only | $13,389 | 0.1 | $27,555 | -0.0 | -40% | -48% |
| Last month's losers | -$176 | -0.4 | $19,803 | 0.2 | -59% | -79% |
| Cheapest 10% (value) | $28,799 | 1.5 | $30,945 | 0.5 | -10% | -68% |
| Most profitable 10% | $22,945 | 1.3 | $41,788 | 1.6 | -27% | -41% |
| Slowest-growing 10% | $30,803 | 2.3 | $22,040 | -0.4 | -22% | -55% |
| Calmest 10% | $23,021 | 0.6 | $17,795 | -1.1 | -3% | -34% |
| Highest dividend 10% | $36,700 | 1.4 | $28,231 | 0.1 | 15% | -73% |
| Smallest 10% | $39,682 | 1.7 | $11,063 | -1.1 | -8% | -60% |
| Industry momentum, top 3 of 12 | $26,000 | 1.2 | $36,591 | 0.7 | -23% | -43% |

## Earlier period (up to the end of 2016)

Weaker evidence, because many of these rules were published using some of these years. Start dates differ because some funds are newer. Rules that need the end-2016 stock list are left out, since that would be hindsight.

| Strategy | From | Profit | SPY hold profit | Trades | Worst drop | Verdict |
|---|---:|---:|---:|---:|---:|---:|
| 3x stocks and 3x bonds | 2009-08-03 | $62,965 | $16,082 | 2 | -23% | Worked |
| Vigilant asset allocation | 2004-06-01 | $42,828 | $15,750 | 83 | -21% | Worked |
| Internal bar strength | 1994-01-03 | $87,016 | $63,398 | 692 | -27% | Worked |
| S&P 500 low volatility | 2001-01-02 | $30,697 | $13,019 | 680 | -39% | Made money, lost to buy and hold |
| 12-month trend | 1994-01-03 | $79,763 | $63,398 | 9 | -19% | Worked |
| Golden cross 50/200 | 1994-01-03 | $78,888 | $63,398 | 12 | -20% | Worked |
| Faber 10-month average | 1994-01-03 | $78,341 | $63,398 | 14 | -20% | Worked |
| S&P 500 momentum | 2001-01-02 | $26,592 | $13,019 | 2,554 | -57% | Made money, lost to buy and hold |
| Accelerating dual momentum | 2008-07-01 | $21,115 | $11,139 | 28 | -20% | Worked |
| Volatility managed | 1995-01-03 | $70,181 | $62,882 | 1 | -44% | Worked |
| S&P 500 near 52-week high | 2001-01-02 | $16,747 | $13,019 | 5,072 | -50% | Made money, lost to buy and hold |
| Simple risk parity | 2005-04-01 | $17,406 | $13,942 | 3 | -14% | Worked |
| Dual momentum (GEM) | 2004-11-01 | $17,442 | $15,302 | 18 | -23% | Worked |
| Sector momentum | 2000-01-03 | $12,217 | $10,711 | 148 | -46% | Worked |
| 2x leverage above 200-day | 2006-07-03 | $13,175 | $11,804 | 34 | -43% | Worked |
| Permanent portfolio | 2005-01-03 | $11,257 | $13,456 | 3 | -15% | Made money, lost to buy and hold |
| 60/40 stocks and bonds | 2004-01-02 | $12,478 | $16,006 | 2 | -36% | Made money, lost to buy and hold |
| Faber five-asset GTAA | 2007-01-03 | $4,122 | $9,340 | 46 | -15% | Made money, lost to buy and hold |
| Double 7s | 1994-01-03 | $57,571 | $63,398 | 233 | -16% | Made money, lost to buy and hold |
| Sell in May | 1994-01-03 | $51,898 | $63,398 | 24 | -36% | Made money, lost to buy and hold |
| 200-day moving average | 1994-01-03 | $41,783 | $63,398 | 83 | -24% | Made money, lost to buy and hold |
| RSI(2) dip buying | 1994-01-03 | $35,533 | $63,398 | 178 | -15% | Made money, lost to buy and hold |
| Bollinger band bounce | 1994-01-03 | $28,053 | $63,398 | 104 | -36% | Made money, lost to buy and hold |
| News mood: follow it | 1994-01-03 | $26,038 | $63,398 | 127 | -43% | Made money, lost to buy and hold |
| Three down days | 1994-01-03 | $23,955 | $63,398 | 189 | -15% | Made money, lost to buy and hold |
| VIX stretch | 1994-01-03 | $23,621 | $63,398 | 124 | -14% | Made money, lost to buy and hold |
| Policy worry in the papers | 1994-01-03 | $20,707 | $63,398 | 99 | -44% | Made money, lost to buy and hold |
| News mood: bet against it | 1994-01-03 | $17,887 | $63,398 | 126 | -57% | Made money, lost to buy and hold |
| Turn of the month | 1994-01-03 | $17,317 | $63,398 | 277 | -18% | Made money, lost to buy and hold |
| MACD crossover | 1994-01-03 | $14,065 | $63,398 | 240 | -25% | Made money, lost to buy and hold |
| Overnight only | 1994-01-03 | -$9,755 | $63,398 | 5,792 | -98% | Lost money |

## Smoother ride than SPY, but less profit

None had a better Sharpe ratio than SPY.

## Extra profit versus SPY at different trading costs

Cost is per side, in basis points (5 = 0.05%).

| Strategy | 0 bps | 5 bps | 10 bps | 20 bps |
|---|---:|---:|---:|---:|
| Dow stock momentum | $5,512 | $4,535 | $3,581 | $1,734 |
| Volatility managed | $4,248 | $3,733 | $3,225 | $2,230 |
| 2x leverage above 200-day | $4,136 | $3,037 | $1,968 | -$84 |
| Sector momentum | $2,803 | $1,835 | $893 | -$917 |
| S&P 500 momentum | $681 | -$630 | -$1,896 | -$4,386 |
| Buy good earnings news | -$1,148 | -$2,502 | -$3,809 | -$6,279 |
| Dogs of the Dow | -$4,340 | -$4,419 | -$4,499 | -$4,658 |
| Buy bad earnings news | -$7,193 | -$8,353 | -$9,469 | -$11,571 |
| News mood: bet against it | -$8,878 | -$10,022 | -$11,119 | -$13,180 |
| 12-month trend | -$10,195 | -$10,273 | -$10,350 | -$10,504 |
| Low volatility stocks | -$10,331 | -$10,629 | -$10,922 | -$11,487 |
| 55/20 breakout (Turtle) | -$9,529 | -$10,940 | -$12,278 | -$14,754 |
| 200-day moving average | -$11,072 | -$11,766 | -$12,440 | -$13,735 |
| Golden cross 50/200 | -$11,822 | -$11,920 | -$12,017 | -$12,210 |
| 3x stocks and 3x bonds | -$13,293 | -$13,317 | -$13,341 | -$13,388 |
| 60/40 stocks and bonds | -$13,328 | -$13,345 | -$13,362 | -$13,395 |
| S&P 500 low volatility | -$13,578 | -$13,860 | -$14,150 | -$14,704 |
| Accelerating dual momentum | -$13,225 | -$13,870 | -$14,493 | -$15,677 |
| Simple risk parity | -$14,841 | -$14,944 | -$15,047 | -$15,249 |
| S&P 500 near 52-week high | -$13,689 | -$15,526 | -$17,217 | -$20,216 |
| Dual momentum (GEM) | -$15,256 | -$15,695 | -$16,125 | -$16,957 |
| Vigilant asset allocation | -$15,255 | -$16,323 | -$17,316 | -$19,103 |
| Faber 10-month average | -$16,151 | -$16,358 | -$16,563 | -$16,967 |
| Bollinger band bounce | -$16,301 | -$17,250 | -$18,155 | -$19,842 |
| Sell in May | -$17,348 | -$17,543 | -$17,735 | -$18,114 |
| Permanent portfolio | -$17,655 | -$17,667 | -$17,677 | -$17,701 |
| Internal bar strength | -$11,757 | -$18,003 | -$22,744 | -$29,067 |
| RSI(2) on stocks | -$14,877 | -$18,925 | -$22,254 | -$27,239 |
| MACD crossover | -$16,922 | -$19,070 | -$20,994 | -$24,258 |
| Double 7s | -$17,707 | -$19,565 | -$21,248 | -$24,153 |
| Policy worry in the papers | -$18,575 | -$19,586 | -$20,542 | -$22,300 |
| Faber five-asset GTAA | -$19,530 | -$19,706 | -$19,880 | -$20,223 |
| Three down days | -$19,563 | -$21,215 | -$22,714 | -$25,308 |
| News mood: follow it | -$21,047 | -$21,710 | -$22,345 | -$23,537 |
| RSI(2) dip buying | -$20,649 | -$22,076 | -$23,382 | -$25,668 |
| Turn of the month | -$20,225 | -$22,196 | -$23,941 | -$26,856 |
| VIX stretch | -$21,743 | -$22,871 | -$23,917 | -$25,786 |
| Overnight only | -$9,086 | -$35,456 | -$37,589 | -$37,741 |

## The rules

| Strategy | Rule | Traded | Source |
|---|---|---|---|
| Dow stock momentum | Each month own the 10 Dow stocks with the best return over the past year, skipping the latest month. | 30 Dow stocks (end-2016 list) | Jegadeesh & Titman (1993) |
| Volatility managed | Each month scale SPY by its long-run variance over last month's variance, borrowing up to 1.5x (the cap is our choice). | S&P 500 (SPY) | [link](https://alphaarchitect.com/does-portfolio-timing-based-on-volatility-signals-outperform-buy-and-hold/) |
| 2x leverage above 200-day | Own the 2x S&P fund (SSO) while SPY is above its 200-day average, else cash. | 2x S&P 500 (SSO) | [link](https://www.cxoadvisory.com/volatility-effects/leveraging-the-u-s-stock-market-based-on-sma-rules/) |
| Sector momentum | Each month own the 3 of 9 sector funds with the best 12-month return. | 9 sector SPDR funds | [link](https://quantpedia.com/strategies/sector-momentum-rotational-system) |
| S&P 500 momentum | Each month own the 50 S&P 500 stocks with the best past year, skipping the latest month. | S&P 500 stocks (members on each date) | Jegadeesh & Titman (1993) |
| Buy good earnings news | Buy a stock that beats SPY by 5% on its earnings news. Hold 60 trading days, up to 40 stocks. | S&P 500 stocks (end-2016 members) | Post-earnings drift: Bernard & Thomas (1989), Chan, Jegadeesh & Lakonishok (1996) |
| Dogs of the Dow | Each New Year buy the 10 Dow stocks with the highest dividend yield. | 30 Dow stocks (end-2016 list) | Michael O'Higgins, Beating the Dow (1991) |
| Buy bad earnings news | The reverse: buy a stock that trails SPY by 5% on its earnings news. Same holding period. | S&P 500 stocks (end-2016 members) | Overreaction idea, De Bondt & Thaler (1985) |
| News mood: bet against it | Own SPY only while the tone of US economic news is worse than its 1-year average. | S&P 500 (SPY) | [link](https://www.frbsf.org/research-and-insights/data-and-indicators/daily-news-sentiment-index/) |
| 12-month trend | Check at month end: own SPY if its 12-month return beat T-bills, else cash. | S&P 500 (SPY) | Moskowitz, Ooi & Pedersen (2012), Time Series Momentum |
| Low volatility stocks | Each month own the 10 Dow stocks with the calmest past year. | 30 Dow stocks (end-2016 list) | Low-volatility anomaly, e.g. Baker, Bradley & Wurgler (2011) |
| 55/20 breakout (Turtle) | Buy Dow stocks at a 55-day high, sell at a 20-day low, up to 10 positions of 10%. | 30 Dow stocks (end-2016 list) | Richard Donchian / Turtle Traders channel rule, long side only |
| 200-day moving average | Own SPY while it is above its 200-day average, otherwise cash. | S&P 500 (SPY) | [link](https://www.cxoadvisory.com/volatility-effects/leveraging-the-u-s-stock-market-based-on-sma-rules/) |
| Golden cross 50/200 | Own SPY while its 50-day average is above its 200-day average. | S&P 500 (SPY) | Common chart rule, no single author |
| 3x stocks and 3x bonds | 55% in 3x stocks (UPRO) and 45% in 3x long bonds (TMF), rebalanced monthly. | UPRO, TMF | Bogleheads forum, 'Hedgefundie' (2019), so judged from 2020 |
| 60/40 stocks and bonds | 60% SPY and 40% bonds (AGG), rebalanced monthly. | SPY, AGG | Classic balanced portfolio |
| S&P 500 low volatility | Each month own the 50 calmest S&P 500 stocks. | S&P 500 stocks (members on each date) | Low-volatility anomaly, e.g. Baker, Bradley & Wurgler (2011) |
| Accelerating dual momentum | Each month own SPY or small foreign stocks (SCZ), whichever is stronger over 1, 3 and 6 months, or long bonds if both are falling. | SPY, SCZ, TLT | EngineeredPortfolio.com (2018), so judged from 2019 |
| Simple risk parity | SPY, long bonds and gold, with less money in whichever swings more. Monthly. | SPY, TLT, GLD | Inverse-volatility weighting, common simplification of risk parity |
| S&P 500 near 52-week high | Each month own the 50 S&P 500 stocks closest to their 52-week high. | S&P 500 stocks (members on each date) | George & Hwang (2004) |
| Dual momentum (GEM) | Each month own the 12-month winner of SPY and foreign stocks (EFA), or bonds (AGG) if SPY trails T-bills. | SPY, EFA, AGG | [link](https://files.advisorperspectives.com/articles/2019/05/06/global-equity-momentum-a-craftsmans-perspective) |
| Vigilant asset allocation | Each month own the strongest of 4 funds if all are rising, else the strongest of 3 bond funds. | 7 stock and bond funds | Keller & Keuning (2017), so judged from 2018 |
| Faber 10-month average | Check at month end: own SPY if above its 10-month average, else cash. | S&P 500 (SPY) | [link](https://alphaarchitect.com/are-uber-simple-asset-allocation-systems-robust/) |
| Bollinger band bounce | Buy SPY below the lower band (20 days, 2 deviations). Sell above the 20-day average. | S&P 500 (SPY) | John Bollinger's standard settings |
| Sell in May | Own SPY from the end of October to the end of April, otherwise cash. | S&P 500 (SPY) | [link](https://pure.eur.nl/en/publications/the-halloween-indicator-sell-in-may-and-go-away-another-puzzle/) |
| Permanent portfolio | 25% each in SPY, long bonds (TLT), gold (GLD) and cash, rebalanced monthly. | SPY, TLT, GLD, cash | Harry Browne (1987) |
| Internal bar strength | Buy SPY when it closes in the bottom 20% of the day's range. Sell when it closes in the top 20%. | S&P 500 (SPY) | [link](https://arxiv.org/html/2306.12434v1) |
| RSI(2) on stocks | The RSI(2) dip rule on Dow stocks, up to 10 positions of 10%. | 30 Dow stocks (end-2016 list) | [link](https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2) |
| MACD crossover | Own SPY while MACD (12, 26) is above its 9-day signal line. | S&P 500 (SPY) | Gerald Appel's standard settings |
| Double 7s | Above the 200-day average, buy SPY at a 7-day low close. Sell at a 7-day high close. | S&P 500 (SPY) | [link](https://strategyquant.com/blog/larry-connors-double-7-strategy-tested-on-spy-and-8-other-markets/) |
| Policy worry in the papers | Own SPY while newspapers mention policy uncertainty less than usual, else cash. | S&P 500 (SPY) | [link](https://fred.stlouisfed.org/series/USEPUINDXD) |
| Faber five-asset GTAA | 20% each in US stocks, foreign stocks, bonds, real estate and commodities, each only while above its 10-month average. | SPY, EFA, IEF, VNQ, DBC | [link](https://alphaarchitect.com/are-uber-simple-asset-allocation-systems-robust/) |
| Three down days | Above the 200-day average, buy SPY after 3 falling days. Sell above the 5-day average. | S&P 500 (SPY) | Common short-term dip rule |
| News mood: follow it | Own SPY while the tone of US economic news is better than its 1-year average, else cash. | S&P 500 (SPY) | [link](https://www.frbsf.org/research-and-insights/data-and-indicators/daily-news-sentiment-index/) |
| RSI(2) dip buying | Above the 200-day average, buy SPY when 2-day RSI is under 10. Sell above the 5-day average. | S&P 500 (SPY) | [link](https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2) |
| Turn of the month | Own SPY only for the last trading day of each month and the first three of the next. | S&P 500 (SPY) | [link](https://quantpedia.com/Screener/Details/41) |
| VIX stretch | Above the 200-day average, buy SPY after the VIX sits 5% over its 10-day average for 3 days. Sell when 2-day RSI tops 65. | S&P 500 (SPY) | Connors & Alvarez (2008), Short Term Trading Strategies That Work |
| Overnight only | Buy SPY at every close and sell at the next open. | S&P 500 (SPY) | [link](https://alphaarchitect.com/2020/06/16/trading-costs-wipe-out-the-overnight-return-anomaly/) |

## Assumptions and weak spots

- **Missing dead companies.** Yahoo drops most delisted stocks. Share of the real S&P 500 we have prices for: 2001: 42%, 2005: 47%, 2009: 58%, 2013: 66%, 2017: 76%, 2021: 88%, 2025: 96%. The missing ones skew towards companies that failed or were bought, so S&P 500 stock results are flattered, most of all in the early years. The table of every US stock does not have this problem.
- $10,000 starting cash, no deposits except in the after-tax section, fractional shares, profits reinvested.
- 5 basis points per side for spread and slippage, no commission. Taxes are left out except in [the after-tax section](#after-tax-with-monthly-deposits-and-luck).
- Signals use the closing price and trade at the next open. Calendar rules trade at the close.
- Idle cash earns the 3-month T-bill rate. Borrowing costs T-bills plus 1%.
- Prices are Yahoo Finance daily bars, adjusted for dividends and splits. They have not been checked against a second source.
- Dow strategies use the 30 members at the end of 2016, so later winners are not hand-picked. The list is not updated after that.
- One ten-year window dominated by a rising US market favours whatever stays invested. It says little about a long bear market.
- Past results do not predict future ones. This is research, not financial advice.
