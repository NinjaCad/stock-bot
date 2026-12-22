# Results: 2017-01-03 to 2026-12-22

**4 of 22 strategies beat buying and holding SPY.** Holding SPY turned $10,000 into $37,799, a profit of $27,799 from one trade (14.3% a year, worst drop -34%, Sharpe 0.69).

![Profit by strategy](results/profit.png)

**"Worked" means:** more final profit than buying and holding SPY over the same dates, after trading costs. Dow stock strategies must also beat holding all 30 stocks equally ($26,684 profit). The dates come after each rule was published, and no rule was tuned on this data.

## Worked: beat buy and hold

| Strategy | Capital in | Profit | SPY hold profit | Final value | Trades | Orders | Win rate | Per year | Worst drop | Sharpe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [Stock momentum 12-1](results/trades/stock_momentum.csv) | $10,000 | **$32,334** | $27,799 | $42,334 | 218 | 1,257 | 56% | 15.6% | -33% | 0.72 |
| [Volatility managed](results/trades/vol_managed.csv) | $10,000 | **$31,532** | $27,799 | $41,532 | 1 | 116 | n/a | 15.4% | -29% | 0.72 |
| [2x leverage above 200-day](results/trades/leverage_rotation.csv) | $10,000 | **$30,836** | $27,799 | $40,836 | 27 | 54 | 37% | 15.2% | -36% | 0.60 |
| [Sector momentum](results/trades/sector_momentum.csv) | $10,000 | **$29,633** | $27,799 | $39,633 | 72 | 399 | 61% | 14.8% | -30% | 0.72 |

## Didn't work: made money, but less than buy and hold

| Strategy | Capital in | Profit | SPY hold profit | Final value | Trades | Orders | Win rate | Per year | Worst drop | Sharpe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [Dogs of the Dow](results/trades/dogs_of_dow.csv) | $10,000 | **$23,380** | $27,799 | $33,380 | 28 | 115 | 94% | 12.9% | -34% | 0.67 |
| [12-month trend](results/trades/tsmom_12m.csv) | $10,000 | **$17,526** | $27,799 | $27,526 | 4 | 7 | 67% | 10.7% | -34% | 0.55 |
| [Low volatility stocks](results/trades/low_volatility.csv) | $10,000 | **$17,170** | $27,799 | $27,170 | 104 | 1,055 | 60% | 10.5% | -26% | 0.60 |
| [55/20 breakout (Turtle)](results/trades/donchian.csv) | $10,000 | **$16,859** | $27,799 | $26,859 | 545 | 1,080 | 45% | 10.4% | -15% | 0.68 |
| [200-day moving average](results/trades/sma200.csv) | $10,000 | **$16,033** | $27,799 | $26,033 | 27 | 54 | 41% | 10.1% | -19% | 0.64 |
| [Golden cross 50/200](results/trades/golden_cross.csv) | $10,000 | **$15,879** | $27,799 | $25,879 | 5 | 9 | 75% | 10.0% | -34% | 0.53 |
| [Dual momentum (GEM)](results/trades/dual_momentum.csv) | $10,000 | **$12,104** | $27,799 | $22,104 | 21 | 41 | 65% | 8.3% | -34% | 0.41 |
| [Faber 10-month average](results/trades/faber_10m.csv) | $10,000 | **$11,440** | $27,799 | $21,440 | 11 | 21 | 60% | 8.0% | -24% | 0.46 |
| [Bollinger band bounce](results/trades/bollinger.csv) | $10,000 | **$10,549** | $27,799 | $20,549 | 46 | 92 | 85% | 7.5% | -29% | 0.42 |
| [Sell in May](results/trades/halloween.csv) | $10,000 | **$10,256** | $27,799 | $20,256 | 11 | 21 | 70% | 7.3% | -34% | 0.38 |
| [Internal bar strength](results/trades/ibs.csv) | $10,000 | **$9,795** | $27,799 | $19,795 | 275 | 550 | 62% | 7.1% | -22% | 0.41 |
| [RSI(2) on stocks](results/trades/stock_rsi2.csv) | $10,000 | **$8,874** | $27,799 | $18,874 | 1,953 | 3,906 | 64% | 6.6% | -12% | 0.49 |
| [MACD crossover](results/trades/macd.csv) | $10,000 | **$8,728** | $27,799 | $18,728 | 110 | 219 | 45% | 6.5% | -15% | 0.42 |
| [Double 7s](results/trades/double7.csv) | $10,000 | **$8,234** | $27,799 | $18,234 | 98 | 196 | 76% | 6.2% | -12% | 0.40 |
| [Faber five-asset GTAA](results/trades/gtaa5.csv) | $10,000 | **$8,093** | $27,799 | $18,093 | 52 | 390 | 42% | 6.1% | -7% | 0.54 |
| [RSI(2) dip buying](results/trades/rsi2.csv) | $10,000 | **$5,722** | $27,799 | $15,722 | 88 | 176 | 68% | 4.6% | -10% | 0.35 |
| [Turn of the month](results/trades/turn_of_month.csv) | $10,000 | **$5,603** | $27,799 | $15,603 | 120 | 240 | 58% | 4.6% | -9% | 0.30 |

## Didn't work: lost money

| Strategy | Capital in | Profit | SPY hold profit | Final value | Trades | Orders | Win rate | Per year | Worst drop | Sharpe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [Overnight only](results/trades/overnight.csv) | $10,000 | **-$7,657** | $27,799 | $2,343 | 2,507 | 5,013 | 48% | -13.6% | -77% | -1.40 |

A trade is one position from first buy to full sale. Orders count every buy and sell, including rebalancing. Positions still open on the last day are counted at that day's price. Click a strategy for its full trade list. Sharpe is return per unit of risk (higher is better).

## Could the winners be luck?

| Strategy | Edge t-stat | Earlier period | Average invested |
|---|---:|---:|---:|
| Stock momentum 12-1 | 0.5 | not tested | 100% |
| Volatility managed | 0.5 | Worked | 126% |
| 2x leverage above 200-day | 0.5 | Worked | 83% |
| Sector momentum | 0.2 | Worked | 100% |

A t-stat under about 2 means the monthly edge over SPY could easily be chance, and with 22 strategies tested, some should come out ahead by accident. Beat SPY in both periods: Volatility managed, 2x leverage above 200-day, Sector momentum.

Do they still beat buy and hold with slightly different settings, or from a different start year?

| Strategy | Nearby settings that also won | Later start years that also won |
|---|---|---|
| Volatility managed | 1 of 3 (cap=2.0) | 5 of 6 (2018, 2020, 2021, 2022, 2023) |
| 2x leverage above 200-day | 2 of 3 (days=100, days=150) | 2 of 6 (2020, 2021) |
| Sector momentum | 1 of 4 (n=2) | 5 of 6 (2018, 2019, 2020, 2021, 2022) |
| Stock momentum 12-1 | 4 of 4 (months=6, months=9, n=5, n=15) | 5 of 6 (2018, 2020, 2021, 2022, 2023) |

Two of these rules can borrow or use a 2x fund, so extra risk explains part of any win. Simply holding the 2x fund SSO made $57,797.

## Smoother ride than SPY, but less profit

None had a better Sharpe ratio than SPY.

## Earlier period (up to the end of 2016)

Weaker evidence, because many of these rules were published using some of these years. Start dates differ because some funds are newer. Dow stock rules are left out: the end-2016 list would be hindsight.

| Strategy | From | Profit | SPY hold profit | Trades | Worst drop | Verdict |
|---|---:|---:|---:|---:|---:|---:|
| Internal bar strength | 1994-01-03 | $87,016 | $63,398 | 692 | -27% | Worked |
| 12-month trend | 1994-01-03 | $79,763 | $63,398 | 9 | -19% | Worked |
| Golden cross 50/200 | 1994-01-03 | $78,888 | $63,398 | 12 | -20% | Worked |
| Faber 10-month average | 1994-01-03 | $78,341 | $63,398 | 14 | -20% | Worked |
| Volatility managed | 1995-01-03 | $70,181 | $62,882 | 1 | -44% | Worked |
| Double 7s | 1994-01-03 | $57,571 | $63,398 | 233 | -16% | Made money, lost to buy and hold |
| Sell in May | 1994-01-03 | $51,898 | $63,398 | 24 | -36% | Made money, lost to buy and hold |
| 200-day moving average | 1994-01-03 | $41,783 | $63,398 | 83 | -24% | Made money, lost to buy and hold |
| RSI(2) dip buying | 1994-01-03 | $35,533 | $63,398 | 178 | -15% | Made money, lost to buy and hold |
| Bollinger band bounce | 1994-01-03 | $28,053 | $63,398 | 104 | -36% | Made money, lost to buy and hold |
| Dual momentum (GEM) | 2004-11-01 | $17,442 | $15,302 | 18 | -23% | Worked |
| Turn of the month | 1994-01-03 | $17,317 | $63,398 | 277 | -18% | Made money, lost to buy and hold |
| MACD crossover | 1994-01-03 | $14,065 | $63,398 | 240 | -25% | Made money, lost to buy and hold |
| 2x leverage above 200-day | 2006-07-03 | $13,175 | $11,804 | 34 | -43% | Worked |
| Sector momentum | 2000-01-03 | $12,217 | $10,711 | 148 | -46% | Worked |
| Faber five-asset GTAA | 2007-01-03 | $4,122 | $9,340 | 46 | -15% | Made money, lost to buy and hold |
| Overnight only | 1994-01-03 | -$9,755 | $63,398 | 5,792 | -98% | Lost money |

## Profit at different trading costs

Cost is per side, in basis points (5 = 0.05%).

| Strategy | 0 bps | 2 bps | 5 bps | 10 bps | 20 bps |
|---|---:|---:|---:|---:|---:|
| *Buy and hold SPY* | $27,818 | $27,810 | $27,799 | $27,780 | $27,742 |
| Stock momentum 12-1 | $33,329 | $32,928 | $32,334 | $31,360 | $29,477 |
| Volatility managed | $32,066 | $31,851 | $31,532 | $31,005 | $29,972 |
| 2x leverage above 200-day | $31,953 | $31,503 | $30,836 | $29,748 | $27,659 |
| Sector momentum | $30,621 | $30,221 | $29,633 | $28,673 | $26,826 |
| Dogs of the Dow | $23,477 | $23,438 | $23,380 | $23,280 | $23,084 |
| 12-month trend | $17,622 | $17,584 | $17,526 | $17,430 | $17,238 |
| Low volatility stocks | $17,487 | $17,362 | $17,170 | $16,858 | $16,255 |
| 55/20 breakout (Turtle) | $18,289 | $17,708 | $16,859 | $15,502 | $12,988 |
| 200-day moving average | $16,745 | $16,458 | $16,033 | $15,339 | $14,007 |
| Golden cross 50/200 | $15,996 | $15,949 | $15,879 | $15,763 | $15,532 |
| Dual momentum (GEM) | $12,561 | $12,377 | $12,104 | $11,655 | $10,785 |
| Faber 10-month average | $11,667 | $11,576 | $11,440 | $11,216 | $10,776 |
| Bollinger band bounce | $11,516 | $11,124 | $10,549 | $9,625 | $7,900 |
| Sell in May | $10,470 | $10,384 | $10,256 | $10,045 | $9,628 |
| Internal bar strength | $16,061 | $13,346 | $9,795 | $5,036 | -$1,325 |
| RSI(2) on stocks | $12,941 | $11,218 | $8,874 | $5,526 | $503 |
| MACD crossover | $10,896 | $10,000 | $8,728 | $6,786 | $3,484 |
| Double 7s | $10,111 | $9,338 | $8,234 | $6,531 | $3,589 |
| Faber five-asset GTAA | $8,288 | $8,210 | $8,093 | $7,900 | $7,519 |
| RSI(2) dip buying | $7,169 | $6,575 | $5,722 | $4,398 | $2,074 |
| Turn of the month | $7,592 | $6,768 | $5,603 | $3,839 | $886 |
| Overnight only | $18,732 | $542 | -$7,657 | -$9,809 | -$9,999 |

## The rules

| Strategy | Rule | Traded | Source |
|---|---|---|---|
| Stock momentum 12-1 | Each month own the 10 Dow stocks with the best return over the past year, skipping the latest month. | 30 Dow stocks (end-2016 list) | Jegadeesh & Titman (1993) |
| Volatility managed | Each month scale SPY by its long-run variance over last month's variance, borrowing up to 1.5x (the cap is our choice). | S&P 500 (SPY) | [link](https://alphaarchitect.com/does-portfolio-timing-based-on-volatility-signals-outperform-buy-and-hold/) |
| 2x leverage above 200-day | Own the 2x S&P fund (SSO) while SPY is above its 200-day average, else cash. | 2x S&P 500 (SSO) | [link](https://www.cxoadvisory.com/volatility-effects/leveraging-the-u-s-stock-market-based-on-sma-rules/) |
| Sector momentum | Each month own the 3 of 9 sector funds with the best 12-month return. | 9 sector SPDR funds | [link](https://quantpedia.com/strategies/sector-momentum-rotational-system) |
| Dogs of the Dow | Each New Year buy the 10 Dow stocks with the highest dividend yield. | 30 Dow stocks (end-2016 list) | Michael O'Higgins, Beating the Dow (1991) |
| 12-month trend | Check at month end: own SPY if its 12-month return beat T-bills, else cash. | S&P 500 (SPY) | Moskowitz, Ooi & Pedersen (2012), Time Series Momentum |
| Low volatility stocks | Each month own the 10 Dow stocks with the calmest past year. | 30 Dow stocks (end-2016 list) | Low-volatility anomaly, e.g. Baker, Bradley & Wurgler (2011) |
| 55/20 breakout (Turtle) | Buy Dow stocks at a 55-day high, sell at a 20-day low, up to 10 positions of 10%. | 30 Dow stocks (end-2016 list) | Richard Donchian / Turtle Traders channel rule, long side only |
| 200-day moving average | Own SPY while it is above its 200-day average, otherwise cash. | S&P 500 (SPY) | [link](https://www.cxoadvisory.com/volatility-effects/leveraging-the-u-s-stock-market-based-on-sma-rules/) |
| Golden cross 50/200 | Own SPY while its 50-day average is above its 200-day average. | S&P 500 (SPY) | Common chart rule, no single author |
| Dual momentum (GEM) | Each month own the 12-month winner of SPY and foreign stocks (EFA), or bonds (AGG) if SPY trails T-bills. | SPY, EFA, AGG | [link](https://files.advisorperspectives.com/articles/2019/05/06/global-equity-momentum-a-craftsmans-perspective) |
| Faber 10-month average | Check at month end: own SPY if above its 10-month average, else cash. | S&P 500 (SPY) | [link](https://alphaarchitect.com/are-uber-simple-asset-allocation-systems-robust/) |
| Bollinger band bounce | Buy SPY below the lower band (20 days, 2 deviations). Sell above the 20-day average. | S&P 500 (SPY) | John Bollinger's standard settings |
| Sell in May | Own SPY from the end of October to the end of April, otherwise cash. | S&P 500 (SPY) | [link](https://pure.eur.nl/en/publications/the-halloween-indicator-sell-in-may-and-go-away-another-puzzle/) |
| Internal bar strength | Buy SPY when it closes in the bottom 20% of the day's range. Sell when it closes in the top 20%. | S&P 500 (SPY) | [link](https://arxiv.org/html/2306.12434v1) |
| RSI(2) on stocks | The RSI(2) dip rule on Dow stocks, up to 10 positions of 10%. | 30 Dow stocks (end-2016 list) | [link](https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2) |
| MACD crossover | Own SPY while MACD (12, 26) is above its 9-day signal line. | S&P 500 (SPY) | Gerald Appel's standard settings |
| Double 7s | Above the 200-day average, buy SPY at a 7-day low close. Sell at a 7-day high close. | S&P 500 (SPY) | [link](https://strategyquant.com/blog/larry-connors-double-7-strategy-tested-on-spy-and-8-other-markets/) |
| Faber five-asset GTAA | 20% each in US stocks, foreign stocks, bonds, real estate and commodities, each only while above its 10-month average. | SPY, EFA, IEF, VNQ, DBC | [link](https://alphaarchitect.com/are-uber-simple-asset-allocation-systems-robust/) |
| RSI(2) dip buying | Above the 200-day average, buy SPY when 2-day RSI is under 10. Sell above the 5-day average. | S&P 500 (SPY) | [link](https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2) |
| Turn of the month | Own SPY only for the last trading day of each month and the first three of the next. | S&P 500 (SPY) | [link](https://quantpedia.com/Screener/Details/41) |
| Overnight only | Buy SPY at every close and sell at the next open. | S&P 500 (SPY) | [link](https://alphaarchitect.com/2020/06/16/trading-costs-wipe-out-the-overnight-return-anomaly/) |

## Assumptions and weak spots

- $10,000 starting cash, no deposits, fractional shares, profits reinvested.
- 5 basis points per side for spread and slippage, no commission. Taxes are ignored, which flatters frequent traders.
- Signals use the closing price and trade at the next open. Calendar rules trade at the close.
- Idle cash earns the 3-month T-bill rate. Borrowing costs T-bills plus 1%.
- Prices are Yahoo Finance daily bars, adjusted for dividends and splits. They have not been checked against a second source.
- Dow strategies use the 30 members at the end of 2016, so later winners are not hand-picked. The list is not updated after that.
- One ten-year window dominated by a rising US market favours whatever stays invested. It says little about a long bear market.
- Past results do not predict future ones. This is research, not financial advice.
