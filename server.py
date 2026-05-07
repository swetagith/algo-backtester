"""
server.py
---------
FastAPI backend server for the Algorithmic Trading Backtester.

Provides REST API endpoints for:
- Stock data fetching
- Backtest execution
- Monte Carlo simulations
- Strategy management
- Performance metrics

Run with: uvicorn server:app --reload --port 8000
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
import pandas as pd
import numpy as np
from datetime import datetime, date
import logging

# Core backtester modules
from data_fetcher import fetch_stock_data, get_data_summary
from indicators import add_all_indicators
from strategies import STRATEGIES
from backtester import run_backtest, buy_and_hold_benchmark
from metrics import calculate_metrics, get_drawdown_series
from monte_carlo import run_monte_carlo
from strategy_optimizer import optimize_strategy

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

#request/response models
class BacktestRequest(BaseModel):
    """Request model for backtest execution."""
    ticker: str = Field(..., description="Stock ticker symbol (e.g. 'AAPL', 'INFY.NS')")
    strategy: str = Field(..., description="Strategy name")
    start_date: str = Field(..., description="Start date (YYYY-MM-DD)")
    end_date: str = Field(..., description="End date (YYYY-MM-DD)")
    initial_capital: float = Field(100_000, description="Initial investment capital")
    position_size: float = Field(1.0, description="Position size (0.0-1.0)")
    commission_pct: float = Field(0.001, description="Commission percentage")
    slippage_pct: float = Field(0.001, description="Slippage percentage")
    strategy_params: Optional[Dict[str, Any]] = Field(None, description="Strategy-specific parameters")


class MonteCarloRequest(BaseModel):
    """Request model for Monte Carlo simulation."""
    ticker: str = Field(..., description="Stock ticker symbol")
    strategy: str = Field(..., description="Strategy name")
    start_date: str = Field(..., description="Start date (YYYY-MM-DD)")
    end_date: str = Field(..., description="End date (YYYY-MM-DD)")
    initial_capital: float = Field(100_000, description="Initial capital")
    n_simulations: int = Field(500, description="Number of simulations")
    n_days: int = Field(252, description="Number of future days to project")
    position_size: float = Field(1.0, description="Position size (0.0-1.0)")


class BacktestResponse(BaseModel):
    """Response model for backtest results."""
    ticker: str
    strategy: str
    initial_capital: float
    final_value: float
    total_return_pct: float
    cagr_pct: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown_pct: float
    win_rate_pct: float
    total_trades: int
    num_winning_trades: int
    num_losing_trades: int
    metrics: Dict[str, float]
    trade_log: List[Dict[str, Any]] = []


class StrategyInfo(BaseModel):
    """Information about an available strategy."""
    name: str
    description: str
    parameters: Dict[str, Any]


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    timestamp: str


class OptimizationRequest(BaseModel):
    """Request model for strategy parameter optimization."""
    ticker: str = Field(..., description="Stock ticker symbol")
    strategy: str = Field(..., description="Strategy name to optimize")
    start_date: str = Field(..., description="Start date (YYYY-MM-DD)")
    end_date: str = Field(..., description="End date (YYYY-MM-DD)")
    initial_capital: float = Field(100_000, description="Initial capital")
    position_size: float = Field(1.0, description="Position size (0.0-1.0)")
    commission_pct: float = Field(0.001, description="Commission percentage")
    slippage_pct: float = Field(0.001, description="Slippage percentage")
    n_calls: int = Field(50, description="Number of optimization iterations")
    optimization_target: str = Field("sharpe_ratio", description="Target to optimize: sharpe_ratio, total_return, max_drawdown")


class OptimizationResponse(BaseModel):
    """Response model for optimization results."""
    strategy: str
    best_params: Dict[str, Any]
    optimization_target: str
    final_metrics: Dict[str, float]
    backtest_result: Dict[str, Any]
    optimization_history: Dict[str, Any]


#FAST API setup
app = FastAPI(
    title="AlgoTrader Pro API",
    description="REST API for algorithmic trading backtesting",
    version="1.0.0",
)

# Enable CORS for Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

#API endpoints

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat()
    )


@app.get("/strategies", response_model=List[StrategyInfo])
async def list_strategies():
    """Get list of available strategies with parameters."""
    strategies_info = []
    
    for strategy_name, strategy_func in STRATEGIES.items():
        # Extract strategy info from function parameters
        import inspect
        sig = inspect.signature(strategy_func)
        
        params = {}
        for param_name, param in sig.parameters.items():
            if param_name != "df":  # Skip dataframe parameter
                if param.default != inspect.Parameter.empty:
                    params[param_name] = {
                        "default": param.default,
                        "type": str(param.annotation).split("'")[1] if "'" in str(param.annotation) else "any"
                    }
        
        strategies_info.append(StrategyInfo(
            name=strategy_name,
            description=strategy_func.__doc__ or f"{strategy_name} strategy",
            parameters=params
        ))
    
    return strategies_info


@app.post("/backtest", response_model=BacktestResponse)
async def run_backtest_endpoint(request: BacktestRequest):
    """
    Run a backtest for a given strategy and stock.
    
    Steps:
    1. Fetch historical data
    2. Add technical indicators
    3. Apply strategy signals
    4. Run backtest simulation
    5. Calculate performance metrics
    6. Return results
    """
    try:
        logger.info(f"Starting backtest: {request.ticker} with {request.strategy}")
        
        # Fetch data
        df = fetch_stock_data(
            ticker=request.ticker,
            start_date=request.start_date,
            end_date=request.end_date
        )
        
        if df is None or len(df) == 0:
            raise HTTPException(
                status_code=400,
                detail=f"No data fetched for {request.ticker}"
            )
        
        # Add indicators
        df = add_all_indicators(df)
        
        # Apply strategy
        if request.strategy not in STRATEGIES:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown strategy: {request.strategy}. Available: {list(STRATEGIES.keys())}"
            )
        
        strategy_func = STRATEGIES[request.strategy]
        strategy_params = request.strategy_params or {}
        df = strategy_func(df, **strategy_params)
        
        # Run backtest
        result = run_backtest(
            df=df,
            initial_capital=request.initial_capital,
            commission_pct=request.commission_pct,
            slippage_pct=request.slippage_pct,
            position_size=request.position_size,
        )
        
        # Calculate metrics
        metrics = calculate_metrics(
            portfolio_values=result.portfolio_values,
            trades=result.trades,
            initial_capital=request.initial_capital,
        )
        
        # Prepare trade log
        trade_log = result.trade_log.to_dict(orient="records") if not result.trade_log.empty else []
        
        # Build response
        response = BacktestResponse(
            ticker=request.ticker,
            strategy=request.strategy,
            initial_capital=request.initial_capital,
            final_value=result.final_value,
            total_return_pct=metrics.get("total_return_pct", 0),
            cagr_pct=metrics.get("cagr_pct", 0),
            sharpe_ratio=metrics.get("sharpe_ratio", 0),
            sortino_ratio=metrics.get("sortino_ratio", 0),
            max_drawdown_pct=metrics.get("max_drawdown_pct", 0),
            win_rate_pct=metrics.get("win_rate_pct", 0),
            total_trades=len(result.trades),
            num_winning_trades=sum(1 for t in result.trades if t.pnl > 0),
            num_losing_trades=sum(1 for t in result.trades if t.pnl < 0),
            metrics=metrics,
            trade_log=trade_log
        )
        
        logger.info(f"Backtest completed successfully for {request.ticker}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Backtest error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/monte-carlo")
async def run_monte_carlo_endpoint(request: MonteCarloRequest):
    """
    Run Monte Carlo simulation on a backtest result.
    
    Returns a distribution of possible future portfolio values.
    """
    try:
        logger.info(f"Starting Monte Carlo: {request.ticker} with {request.strategy}")
        
        # First, run the backtest
        backtest_request = BacktestRequest(
            ticker=request.ticker,
            strategy=request.strategy,
            start_date=request.start_date,
            end_date=request.end_date,
            initial_capital=request.initial_capital,
            position_size=request.position_size,
        )
        
        # Fetch and prepare data
        df = fetch_stock_data(
            ticker=request.ticker,
            start_date=request.start_date,
            end_date=request.end_date
        )
        
        if df is None or len(df) == 0:
            raise HTTPException(status_code=400, detail=f"No data for {request.ticker}")
        
        df = add_all_indicators(df)
        strategy_func = STRATEGIES[request.strategy]
        df = strategy_func(df)
        
        # Run backtest
        result = run_backtest(
            df=df,
            initial_capital=request.initial_capital,
            position_size=request.position_size,
        )
        
        # Run Monte Carlo
        mc_results = run_monte_carlo(
            portfolio_values=result.portfolio_values,
            n_simulations=request.n_simulations,
            n_days=request.n_days,
        )
        
        # Convert numpy arrays to lists for JSON serialization
        mc_results["simulations"] = mc_results["simulations"].tolist()
        mc_results["final_values"] = mc_results["final_values"].tolist()
        
        logger.info(f"Monte Carlo completed for {request.ticker}")
        return mc_results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Monte Carlo error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/data-summary")
async def get_data_summary_endpoint(ticker: str):
    """Get summary of cached data for a ticker."""
    try:
        summary = get_data_summary(ticker)
        if summary is None:
            raise HTTPException(
                status_code=404,
                detail=f"No cached data for {ticker}"
            )
        return summary
    except Exception as e:
        logger.error(f"Error getting data summary: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/fetch-data")
async def fetch_data_endpoint(
    ticker: str,
    start_date: str,
    end_date: str,
):
    """Fetch and cache stock data for a date range."""
    try:
        logger.info(f"Fetching data for {ticker}")
        df = fetch_stock_data(ticker, start_date, end_date)
        
        if df is None or len(df) == 0:
            raise HTTPException(status_code=400, detail=f"No data fetched for {ticker}")
        
        return {
            "ticker": ticker,
            "rows": len(df),
            "start_date": df.index[0].strftime("%Y-%m-%d"),
            "end_date": df.index[-1].strftime("%Y-%m-%d"),
            "status": "success"
        }
    except Exception as e:
        logger.error(f"Error fetching data: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/compare")
async def compare_strategies(
    ticker: str,
    start_date: str,
    end_date: str,
    initial_capital: float = 100_000,
):
    """
    Run multiple strategies on same data and compare results.
    """
    try:
        logger.info(f"Comparing all strategies for {ticker}")
        
        # Fetch and prepare data
        df = fetch_stock_data(ticker, start_date, end_date)
        if df is None or len(df) == 0:
            raise HTTPException(status_code=400, detail=f"No data for {ticker}")
        
        df = add_all_indicators(df)
        
        results = []
        for strategy_name, strategy_func in STRATEGIES.items():
            try:
                df_with_signals = strategy_func(df.copy())
                backtest_result = run_backtest(df_with_signals, initial_capital)
                metrics = calculate_metrics(
                    backtest_result.portfolio_values,
                    backtest_result.trades,
                    initial_capital,
                )
                
                results.append({
                    "strategy": strategy_name,
                    "final_value": backtest_result.final_value,
                    "total_return_pct": metrics.get("total_return_pct", 0),
                    "sharpe_ratio": metrics.get("sharpe_ratio", 0),
                    "max_drawdown_pct": metrics.get("max_drawdown_pct", 0),
                    "total_trades": len(backtest_result.trades),
                })
            except Exception as e:
                logger.warning(f"Error with strategy {strategy_name}: {str(e)}")
                continue
        
        return {"ticker": ticker, "results": results}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Compare error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/optimize", response_model=OptimizationResponse)
async def optimize_strategy_endpoint(request: OptimizationRequest, background_tasks: BackgroundTasks):
    """
    AI-powered optimization of trading strategy parameters using Bayesian optimization.
    
    Uses machine learning to find optimal parameters that maximize Sharpe ratio
    or minimize drawdown for the given strategy and stock.
    
    Supported strategies: MA Crossover, RSI, Bollinger Bands
    """
    try:
        logger.info(f"Starting AI optimization: {request.strategy} for {request.ticker}")
        
        # Validate strategy
        supported_strategies = ['MA Crossover 50/200', 'RSI (30/70)', 'Bollinger Bands']
        if not any(supported in request.strategy for supported in supported_strategies):
            raise HTTPException(
                status_code=400,
                detail=f"Optimization not supported for '{request.strategy}'. Supported: {supported_strategies}"
            )
        
        # Validate optimization target
        valid_targets = ['sharpe_ratio', 'total_return', 'max_drawdown']
        if request.optimization_target not in valid_targets:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid optimization target '{request.optimization_target}'. Valid: {valid_targets}"
            )
        
        # Run optimization (this may take time, hence background_tasks if needed)
        result = optimize_strategy(
            strategy_name=request.strategy,
            ticker=request.ticker,
            start_date=request.start_date,
            end_date=request.end_date,
            n_calls=request.n_calls,
            optimization_target=request.optimization_target,
            initial_capital=request.initial_capital,
            position_size=request.position_size,
            commission_pct=request.commission_pct,
            slippage_pct=request.slippage_pct
        )
        
        logger.info(f"Optimization completed for {request.strategy}")
        return OptimizationResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Optimization error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
