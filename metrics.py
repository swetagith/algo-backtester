
import pandas as pd
import numpy as np
from typing import List
from backtester import Trade


#calculations of all perfomance metrics
def calculate_metrics(
    portfolio_values: pd.Series,
    trades:           List[Trade],
    initial_capital:  float,
    risk_free_rate:   float = 0.05,    # 5% annual risk-free rate (e.g., Indian T-bill rate)
) -> dict:
    """calculates a comprehensive set of performance metrics based on the portfpolio values and completed trades."""
    if len(portfolio_values) < 2:
        return {"error": "Not enough data to calculate metrics"}

    final_value   = float(portfolio_values.iloc[-1])
    total_days    = len(portfolio_values)
    total_years   = total_days / 252.0    # 252 trading days per year

    # ── 1. TOTAL RETURN ──────────────────────────────────────────────────────
    total_return_pct = ((final_value - initial_capital) / initial_capital) * 100

    # ── 2. CAGR (Compound Annual Growth Rate) ────────────────────────────────
    # Formula: (Final / Initial) ^ (1 / years) - 1
    if total_years > 0:
        cagr = ((final_value / initial_capital) ** (1 / total_years) - 1) * 100
    else:
        cagr = 0.0

    # ── 3. DAILY RETURNS ─────────────────────────────────────────────────────
    daily_returns = portfolio_values.pct_change().dropna()

    # ── 4. ANNUALIZED VOLATILITY ─────────────────────────────────────────────
    # Standard deviation of daily returns × sqrt(252)
    volatility = float(daily_returns.std() * np.sqrt(252) * 100)

    # ── 5. SHARPE RATIO ──────────────────────────────────────────────────────
    # Measures return per unit of TOTAL risk (both up and down moves penalized)
    # Formula: (Annualized Return - Risk Free Rate) / Annualized Volatility
    # > 1.0 = Good, > 2.0 = Very Good, > 3.0 = Excellent
    daily_rf_rate  = risk_free_rate / 252
    excess_returns = daily_returns - daily_rf_rate

    if daily_returns.std() > 0:
        sharpe_ratio = float((excess_returns.mean() / daily_returns.std()) * np.sqrt(252))
    else:
        sharpe_ratio = 0.0

    # ── 6. SORTINO RATIO ─────────────────────────────────────────────────────
    # Like Sharpe but only penalizes DOWNSIDE volatility (more fair)
    # Formula: (Return - Risk Free Rate) / Downside Deviation
    downside_returns = daily_returns[daily_returns < daily_rf_rate]

    if len(downside_returns) > 0 and downside_returns.std() > 0:
        sortino_ratio = float((excess_returns.mean() / downside_returns.std()) * np.sqrt(252))
    else:
        sortino_ratio = 0.0

    # ── 7. MAXIMUM DRAWDOWN ───────────────────────────────────────────────────
    # The worst peak-to-trough decline during the test period
    # Most important RISK metric — tells you the worst possible loss you faced
    rolling_max  = portfolio_values.cummax()
    drawdown     = (portfolio_values - rolling_max) / rolling_max
    max_drawdown = float(drawdown.min() * 100)   # as percentage

    # ── 8. CALMAR RATIO ───────────────────────────────────────────────────────
    # CAGR / Max Drawdown — reward per unit of worst-case risk
    if max_drawdown != 0:
        calmar_ratio = abs(cagr / max_drawdown)
    else:
        calmar_ratio = 0.0

    # ── 9. TRADE-LEVEL METRICS ────────────────────────────────────────────────
    if trades:
        pnls           = [t.pnl for t in trades]
        pnl_pcts       = [t.pnl_pct for t in trades]
        winning_trades = [t for t in trades if t.pnl > 0]
        losing_trades  = [t for t in trades if t.pnl <= 0]

        win_rate       = (len(winning_trades) / len(trades)) * 100

        avg_win        = np.mean([t.pnl for t in winning_trades]) if winning_trades else 0
        avg_loss       = np.mean([t.pnl for t in losing_trades])  if losing_trades  else 0

        total_gains    = sum(t.pnl for t in winning_trades) if winning_trades else 0
        total_losses   = abs(sum(t.pnl for t in losing_trades)) if losing_trades else 1

        profit_factor  = total_gains / total_losses if total_losses > 0 else float("inf")

        avg_trade_pct  = np.mean(pnl_pcts) if pnl_pcts else 0
        best_trade_pct = max(pnl_pcts)     if pnl_pcts else 0
        worst_trade_pct= min(pnl_pcts)     if pnl_pcts else 0
    else:
        win_rate = avg_win = avg_loss = profit_factor = 0
        avg_trade_pct = best_trade_pct = worst_trade_pct = 0

    # ── Compile all metrics ───────────────────────────────────────────────────
    return {
        # Returns
        "Total Return (%)":       round(total_return_pct, 2),
        "CAGR (%)":               round(cagr, 2),
        "Final Portfolio Value":  round(final_value, 2),

        # Risk
        "Annualized Volatility (%)": round(volatility, 2),
        "Max Drawdown (%)":          round(max_drawdown, 2),

        # Risk-Adjusted Returns
        "Sharpe Ratio":   round(sharpe_ratio, 3),
        "Sortino Ratio":  round(sortino_ratio, 3),
        "Calmar Ratio":   round(calmar_ratio, 3),

        # Trade Stats
        "Total Trades":    len(trades),
        "Win Rate (%)":    round(win_rate, 2),
        "Profit Factor":   round(profit_factor, 3),
        "Avg Win ($)":     round(avg_win, 2),
        "Avg Loss ($)":    round(avg_loss, 2),
        "Avg Trade (%)":   round(avg_trade_pct, 2),
        "Best Trade (%)":  round(best_trade_pct, 2),
        "Worst Trade (%)": round(worst_trade_pct, 2),
    }


#drawdown series for visualisation
def get_drawdown_series(portfolio_values: pd.Series) -> pd.Series:
    """Returns the drawdown at each point in time (for chart visualization)."""
    rolling_max = portfolio_values.cummax()
    drawdown    = (portfolio_values - rolling_max) / rolling_max * 100
    return drawdown


#quick test
if __name__ == "__main__":
    from data_fetcher import fetch_stock_data
    from strategies   import strategy_ma_crossover
    from backtester   import run_backtest

    df     = fetch_stock_data("AAPL", "2018-01-01", "2023-12-31")
    df     = strategy_ma_crossover(df)
    result = run_backtest(df, initial_capital=100_000)

    metrics = calculate_metrics(result.portfolio_values, result.trades, result.initial_capital)

    print("\n=== PERFORMANCE METRICS ===")
    for key, val in metrics.items():
        print(f"  {key:<35} {val}")