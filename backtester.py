"""file:backtester.py main backtesting engine trade and reult data classes"""
import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from typing import List


#data classes to hold trade and backtests results
@dataclass
class Trade:
    """represents a single completed trade(buy+sell pair)"""
    entry_date:  str
    exit_date:   str
    entry_price: float
    exit_price:  float
    shares:      int
    pnl:         float          # Profit or Loss in dollars
    pnl_pct:     float          # Profit or Loss as percentage
    trade_type:  str = "LONG"   # For now, only LONG trades (buy first, sell later)


@dataclass
class BacktestResult:
    """Holds everything produced by a single backtest run."""
    portfolio_values:  pd.Series        # Daily portfolio value
    trades:            List[Trade]       # All completed trades
    trade_log:         pd.DataFrame      # Detailed log of every BUY/SELL action
    metrics:           dict              # Performance metrics (filled by metrics.py)
    initial_capital:   float
    final_value:       float
    df:                pd.DataFrame      # Original DataFrame with signals


#main backtesting engine
def run_backtest(
    df:               pd.DataFrame,
    initial_capital:  float = 100_000.0,
    commission_pct:   float = 0.001,        # 0.1% commission per trade (e.g., Zerodha)
    slippage_pct:     float = 0.001,        # 0.1% slippage per trade
    position_size:    float = 1.0,          # % of capital to invest per trade (1.0 = 100%)
) -> BacktestResult:
    """simulates trading based on 'signal column in df and returns detailed results."""
    df = df.copy()

    # ── State variables ─────────────────────────────────────────────────────
    cash            = initial_capital
    shares_held     = 0
    in_position     = False
    entry_price     = 0.0
    entry_date      = None

    # ── Tracking lists ──────────────────────────────────────────────────────
    portfolio_values = []
    trade_log_rows   = []
    completed_trades = []

    # ── Main simulation loop ─────────────────────────────────────────────────
    for date, row in df.iterrows():
        price  = float(row["Close"])
        signal = int(row.get("Signal", 0))

        # ── BUY Logic ────────────────────────────────────────────────────────
        if signal == 1 and not in_position:
            # Apply slippage: we always pay a bit MORE than market price
            exec_price    = price * (1 + slippage_pct)

            # How much capital to deploy?
            capital_to_use = cash * position_size

            # How many whole shares can we buy?
            shares_to_buy  = int(capital_to_use / exec_price)

            if shares_to_buy > 0:
                cost       = shares_to_buy * exec_price
                commission = cost * commission_pct

                # Update state
                cash        -= (cost + commission)
                shares_held  = shares_to_buy
                in_position  = True
                entry_price  = exec_price
                entry_date   = date

                trade_log_rows.append({
                    "Date":       date,
                    "Action":     "BUY",
                    "Price":      round(exec_price, 2),
                    "Shares":     shares_to_buy,
                    "Cost":       round(cost, 2),
                    "Commission": round(commission, 2),
                    "Cash_After": round(cash, 2),
                })

        # ── SELL Logic ───────────────────────────────────────────────────────
        elif signal == -1 and in_position:
            # Apply slippage: we always receive a bit LESS than market price
            exec_price  = price * (1 - slippage_pct)

            proceeds    = shares_held * exec_price
            commission  = proceeds * commission_pct

            cash       += (proceeds - commission)

            # Calculate P&L for this trade
            pnl         = proceeds - commission - (shares_held * entry_price)
            pnl_pct     = (pnl / (shares_held * entry_price)) * 100

            # Record completed trade
            completed_trades.append(Trade(
                entry_date  = entry_date[:10] if isinstance(entry_date, str) else str(entry_date.date()),
                exit_date   = date[:10] if isinstance(date, str) else str(date.date()),
                entry_price = round(entry_price, 2),
                exit_price  = round(exec_price, 2),
                shares      = shares_held,
                pnl         = round(pnl, 2),
                pnl_pct     = round(pnl_pct, 2),
            ))
            

            trade_log_rows.append({
                "Date":       date,
                "Action":     "SELL",
                "Price":      round(exec_price, 2),
                "Shares":     shares_held,
                "Cost":       round(proceeds, 2),
                "Commission": round(commission, 2),
                "Cash_After": round(cash, 2),
            })

            # Reset position state
            shares_held = 0
            in_position = False
            entry_price = 0.0
            entry_date  = None

        # ── Record today's portfolio value ────────────────────────────────────
        portfolio_value = cash + (shares_held * price)
        portfolio_values.append({"Date": date, "Portfolio_Value": portfolio_value})

    # ── Build result objects ─────────────────────────────────────────────────
    portfolio_series = pd.DataFrame(portfolio_values).set_index("Date")["Portfolio_Value"]
    trade_log_df     = pd.DataFrame(trade_log_rows) if trade_log_rows else pd.DataFrame()

    final_value = float(portfolio_series.iloc[-1])

    return BacktestResult(
        portfolio_values = portfolio_series,
        trades           = completed_trades,
        trade_log        = trade_log_df,
        metrics          = {},             # will be filled by metrics.py
        initial_capital  = initial_capital,
        final_value      = final_value,
        df               = df,
    )


#buy and hold benchmark
def buy_and_hold_benchmark(df: pd.DataFrame, initial_capital: float = 100_000.0) -> pd.Series:
    """calculates the value of a buy-and-hold strategy over the same period."""
    start_price    = float(df["Close"].iloc[0])
    shares_bought  = initial_capital / start_price
    bh_values      = df["Close"] * shares_bought
    bh_values.name = "BuyHold_Value"
    return bh_values


#quick test run
if __name__ == "__main__":
    from data_fetcher import fetch_stock_data
    from strategies   import strategy_ma_crossover

    df     = fetch_stock_data("AAPL", "2018-01-01", "2023-12-31")
    df     = strategy_ma_crossover(df)
    result = run_backtest(df, initial_capital=100_000)

    print(f"\nInitial Capital : ${result.initial_capital:,.2f}")
    print(f"Final Value     : ${result.final_value:,.2f}")
    print(f"Total Trades    : {len(result.trades)}")
    print(f"\nFirst 5 rows of trade log:")
    print(result.trade_log.head())