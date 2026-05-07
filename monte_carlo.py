"""Monte Carlo simulations """
import numpy as np
import pandas as pd


def run_monte_carlo(
    portfolio_values: pd.Series,
    n_simulations:   int = 500,
    n_days:          int = 252,       # 1 year of trading days
) -> dict:
    """simulates future portfilio paths based on historical returns and returns summary stats."""
    # Calculate historical daily returns
    daily_returns = portfolio_values.pct_change().dropna()

    mean_ret   = float(daily_returns.mean())
    std_ret    = float(daily_returns.std())
    last_value = float(portfolio_values.iloc[-1])

    # Seed for reproducibility
    np.random.seed(42)

    # Run simulations
    simulations = np.zeros((n_days, n_simulations))

    for i in range(n_simulations):
        daily_rand = np.random.normal(mean_ret, std_ret, n_days)
        path = [last_value]
        for d in daily_rand:
            path.append(path[-1] * (1 + d))
        simulations[:, i] = path[1:]

    final_values = simulations[-1, :]

    return {
        "simulations":    simulations,
        "final_values":   final_values,

        # Percentile outcomes
        "percentile_5":   float(np.percentile(final_values, 5)),
        "percentile_25":  float(np.percentile(final_values, 25)),
        "percentile_50":  float(np.percentile(final_values, 50)),
        "percentile_75":  float(np.percentile(final_values, 75)),
        "percentile_95":  float(np.percentile(final_values, 95)),

        # Summary stats
        "mean":           float(np.mean(final_values)),
        "std":            float(np.std(final_values)),
        "prob_profit":    float(np.mean(final_values > last_value) * 100),
        "prob_loss_20":   float(np.mean(final_values < last_value * 0.8) * 100),

        # Meta
        "last_value":     last_value,
        "n_simulations":  n_simulations,
        "n_days":         n_days,
        "mean_daily_ret": mean_ret,
        "std_daily_ret":  std_ret,
    }