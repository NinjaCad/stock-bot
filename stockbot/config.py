"""Every assumption you might want to change lives here."""

CAPITAL = 10_000.0        # starting cash for every strategy, in dollars
COST_BPS = 5.0            # cost per side in basis points (spread + slippage); 5 = 0.05%
BORROW_SPREAD = 0.01      # yearly rate paid above T-bills when a strategy borrows

MONTHLY = 100.0           # example monthly deposit, in dollars
# US federal tax guess: single, taxable income of about $50,400 to $105,700 in 2026, regular taxable account.
TAX_ORDINARY = 0.22       # interest, bond fund payouts, and gains on things held a year or less
TAX_LONG = 0.15           # gains on things held over a year, and most stock dividends

# Rules published before 2017 are judged only on what happened afterwards.
HOLDOUT_START = "2017-01-01"
EARLY_START = "1994-01-03"   # SPY began in 1993; leaves room for indicators to warm up

MARKET = "SPY"
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
GTAA = ["SPY", "EFA", "IEF", "VNQ", "DBC"]

# The Dow 30 as it stood at the end of 2016, NOT today's members. Picking today's
# list would sneak in hindsight (survivorship bias). RTX was UTX back then.
DOW_2016 = [
    "AAPL", "AXP", "BA", "CAT", "CSCO", "CVX", "DD", "DIS", "GE", "GS",
    "HD", "IBM", "INTC", "JNJ", "JPM", "KO", "MCD", "MMM", "MRK", "MSFT",
    "NKE", "PFE", "PG", "RTX", "TRV", "UNH", "V", "VZ", "WMT", "XOM",
]

OTHER = ["SSO", "AGG", "TLT", "GLD", "SCZ", "UPRO", "TMF", "EEM", "LQD", "SHY", "^VIX"]

TICKERS = sorted({MARKET, *OTHER, *SECTORS, *GTAA, *DOW_2016})
TBILL = "^IRX"
