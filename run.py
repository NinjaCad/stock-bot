"""Run every strategy and rebuild RESULTS.md, results/ and the chart.

    python3 run.py             use cached prices
    python3 run.py --refresh   download the latest prices first
"""
import argparse

from stockbot import config, data, report


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--refresh", action="store_true", help="download the latest prices first")
    p.add_argument("--capital", type=float, default=config.CAPITAL, help="starting cash (default %(default)s)")
    p.add_argument("--cost-bps", type=float, default=config.COST_BPS, help="cost per side in basis points (default %(default)s)")
    p.add_argument("--start", help="judge every strategy from this date instead (YYYY-MM-DD)")
    p.add_argument("--end", help="last day to simulate (YYYY-MM-DD)")
    a = p.parse_args()
    funds = data.load(a.refresh)
    markets = {"funds": funds, "sp500": data.load_sp500(funds, a.refresh)}
    report.build(markets, a.capital, a.cost_bps, a.start, a.end, a.refresh)


if __name__ == "__main__":
    main()
