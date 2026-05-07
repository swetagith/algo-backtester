"""
AI-Powered Strategy Parameter Optimization
Uses Bayesian Optimization to find optimal trading strategy parameters
"""

import numpy as np
import pandas as pd
from skopt import gp_minimize
from skopt.space import Integer, Real
from skopt.utils import use_named_args
import logging

from data_fetcher import fetch_stock_data
from indicators import add_all_indicators
from strategies import STRATEGIES
from backtester import run_backtest
from metrics import calculate_metrics

logger = logging.getLogger(__name__)

class StrategyOptimizer:
    """
    AI-powered optimization of trading strategy parameters using Bayesian optimization.
    Finds the best parameters to maximize Sharpe ratio or minimize drawdown.
    """

    def __init__(self, ticker, start_date, end_date, initial_capital=100000,
                 position_size=1.0, commission_pct=0.001, slippage_pct=0.001):
        self.ticker = ticker
        self.start_date = start_date
        self.end_date = end_date
        self.initial_capital = initial_capital
        self.position_size = position_size
        self.commission_pct = commission_pct
        self.slippage_pct = slippage_pct

        # Load and prepare data
        self.data = self._prepare_data()

    def _prepare_data(self):
        """Load and prepare stock data with indicators"""
        try:
            data = fetch_stock_data(self.ticker, self.start_date, self.end_date)
            data = add_all_indicators(data)
            return data
        except Exception as e:
            logger.error(f"Failed to prepare data: {e}")
            raise

    def optimize_ma_crossover(self, n_calls=50, optimization_target='sharpe_ratio'):
        """
        Optimize MA Crossover strategy parameters
        Parameters: fast_period (10-50), slow_period (50-200)
        """
        logger.info("Starting MA Crossover optimization...")

        # Define search space
        space = [
            Integer(10, 50, name='fast_period'),
            Integer(50, 200, name='slow_period')
        ]

        @use_named_args(space)
        def objective(**params):
            try:
                # Ensure fast < slow
                if params['fast_period'] >= params['slow_period']:
                    return 999  # High penalty

                strategy_params = {
                    'fast_period': params['fast_period'],
                    'slow_period': params['slow_period']
                }

                # Run backtest
                result = run_backtest(
                    data=self.data,
                    strategy_name='MA Crossover 50/200',
                    strategy_params=strategy_params,
                    initial_capital=self.initial_capital,
                    position_size=self.position_size,
                    commission_pct=self.commission_pct,
                    slippage_pct=self.slippage_pct
                )

                metrics = calculate_metrics(result['portfolio_values'], result['trade_log'])

                # Optimization target (negative because we minimize)
                if optimization_target == 'sharpe_ratio':
                    return -metrics.get('sharpe_ratio', -999)
                elif optimization_target == 'total_return':
                    return -metrics.get('total_return_pct', -999)
                elif optimization_target == 'max_drawdown':
                    return metrics.get('max_drawdown_pct', 999)  # Minimize drawdown
                else:
                    return -metrics.get('sharpe_ratio', -999)

            except Exception as e:
                logger.warning(f"Optimization iteration failed: {e}")
                return 999

        # Run optimization
        res = gp_minimize(
            objective,
            space,
            n_calls=n_calls,
            random_state=42,
            verbose=True
        )

        # Get best parameters and run final backtest
        best_params = {
            'fast_period': res.x[0],
            'slow_period': res.x[1]
        }

        final_result = run_backtest(
            data=self.data,
            strategy_name='MA Crossover 50/200',
            strategy_params=best_params,
            initial_capital=self.initial_capital,
            position_size=self.position_size,
            commission_pct=self.commission_pct,
            slippage_pct=self.slippage_pct
        )

        final_metrics = calculate_metrics(final_result['portfolio_values'], final_result['trade_log'])

        return {
            'strategy': 'MA Crossover (Optimized)',
            'best_params': best_params,
            'optimization_target': optimization_target,
            'final_metrics': final_metrics,
            'backtest_result': final_result,
            'optimization_history': {
                'function_values': res.func_vals,
                'x_iters': res.x_iters
            }
        }

    def optimize_rsi_strategy(self, n_calls=50, optimization_target='sharpe_ratio'):
        """
        Optimize RSI strategy parameters
        Parameters: oversold_level (10-40), overbought_level (60-90)
        """
        logger.info("Starting RSI strategy optimization...")

        space = [
            Integer(10, 40, name='oversold_level'),
            Integer(60, 90, name='overbought_level')
        ]

        @use_named_args(space)
        def objective(**params):
            try:
                # Ensure oversold < overbought
                if params['oversold_level'] >= params['overbought_level']:
                    return 999

                strategy_params = {
                    'oversold_level': params['oversold_level'],
                    'overbought_level': params['overbought_level']
                }

                result = run_backtest(
                    data=self.data,
                    strategy_name='RSI (30/70)',
                    strategy_params=strategy_params,
                    initial_capital=self.initial_capital,
                    position_size=self.position_size,
                    commission_pct=self.commission_pct,
                    slippage_pct=self.slippage_pct
                )

                metrics = calculate_metrics(result['portfolio_values'], result['trade_log'])

                if optimization_target == 'sharpe_ratio':
                    return -metrics.get('sharpe_ratio', -999)
                elif optimization_target == 'total_return':
                    return -metrics.get('total_return_pct', -999)
                elif optimization_target == 'max_drawdown':
                    return metrics.get('max_drawdown_pct', 999)
                else:
                    return -metrics.get('sharpe_ratio', -999)

            except Exception as e:
                logger.warning(f"Optimization iteration failed: {e}")
                return 999

        res = gp_minimize(objective, space, n_calls=n_calls, random_state=42, verbose=True)

        best_params = {
            'oversold_level': res.x[0],
            'overbought_level': res.x[1]
        }

        final_result = run_backtest(
            data=self.data,
            strategy_name='RSI (30/70)',
            strategy_params=best_params,
            initial_capital=self.initial_capital,
            position_size=self.position_size,
            commission_pct=self.commission_pct,
            slippage_pct=self.slippage_pct
        )

        final_metrics = calculate_metrics(final_result['portfolio_values'], final_result['trade_log'])

        return {
            'strategy': 'RSI (Optimized)',
            'best_params': best_params,
            'optimization_target': optimization_target,
            'final_metrics': final_metrics,
            'backtest_result': final_result,
            'optimization_history': {
                'function_values': res.func_vals,
                'x_iters': res.x_iters
            }
        }

    def optimize_bollinger_bands(self, n_calls=50, optimization_target='sharpe_ratio'):
        """
        Optimize Bollinger Bands strategy parameters
        Parameters: period (10-50), std_dev (1.5-3.0)
        """
        logger.info("Starting Bollinger Bands optimization...")

        space = [
            Integer(10, 50, name='period'),
            Real(1.5, 3.0, name='std_dev')
        ]

        @use_named_args(space)
        def objective(**params):
            try:
                strategy_params = {
                    'period': params['period'],
                    'std_dev': round(params['std_dev'], 1)
                }

                result = run_backtest(
                    data=self.data,
                    strategy_name='Bollinger Bands',
                    strategy_params=strategy_params,
                    initial_capital=self.initial_capital,
                    position_size=self.position_size,
                    commission_pct=self.commission_pct,
                    slippage_pct=self.slippage_pct
                )

                metrics = calculate_metrics(result['portfolio_values'], result['trade_log'])

                if optimization_target == 'sharpe_ratio':
                    return -metrics.get('sharpe_ratio', -999)
                elif optimization_target == 'total_return':
                    return -metrics.get('total_return_pct', -999)
                elif optimization_target == 'max_drawdown':
                    return metrics.get('max_drawdown_pct', 999)
                else:
                    return -metrics.get('sharpe_ratio', -999)

            except Exception as e:
                logger.warning(f"Optimization iteration failed: {e}")
                return 999

        res = gp_minimize(objective, space, n_calls=n_calls, random_state=42, verbose=True)

        best_params = {
            'period': res.x[0],
            'std_dev': round(res.x[1], 1)
        }

        final_result = run_backtest(
            data=self.data,
            strategy_name='Bollinger Bands',
            strategy_params=best_params,
            initial_capital=self.initial_capital,
            position_size=self.position_size,
            commission_pct=self.commission_pct,
            slippage_pct=self.slippage_pct
        )

        final_metrics = calculate_metrics(final_result['portfolio_values'], final_result['trade_log'])

        return {
            'strategy': 'Bollinger Bands (Optimized)',
            'best_params': best_params,
            'optimization_target': optimization_target,
            'final_metrics': final_metrics,
            'backtest_result': final_result,
            'optimization_history': {
                'function_values': res.func_vals,
                'x_iters': res.x_iters
            }
        }

def optimize_strategy(strategy_name, ticker, start_date, end_date,
                     n_calls=50, optimization_target='sharpe_ratio', **kwargs):
    """
    Main function to optimize any supported strategy
    """
    optimizer = StrategyOptimizer(ticker, start_date, end_date, **kwargs)

    if 'MA Crossover' in strategy_name:
        return optimizer.optimize_ma_crossover(n_calls, optimization_target)
    elif 'RSI' in strategy_name:
        return optimizer.optimize_rsi_strategy(n_calls, optimization_target)
    elif 'Bollinger' in strategy_name:
        return optimizer.optimize_bollinger_bands(n_calls, optimization_target)
    else:
        raise ValueError(f"Optimization not supported for strategy: {strategy_name}")