import streamlit as st
import requests
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime
import logging

# Configuration
API_BASE_URL = "http://localhost:8000"
API_TIMEOUT = 300  # 5 minutes

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Check if server is running
@st.cache_resource
def check_server_health():
    """Check if the backend server is running."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        return response.status_code == 200
    except Exception as e:
        logger.error(f"Server health check failed: {e}")
        return False

# API  client functions
def get_strategies():
    """Fetch available strategies from server."""
    try:
        response = requests.get(f"{API_BASE_URL}/strategies", timeout=30)
        response.raise_for_status()
        strategies = response.json()
        return {s["name"]: s for s in strategies}
    except Exception as e:
        st.error(f"Failed to fetch strategies: {e}")
        return {}

def run_backtest_api(ticker, strategy, start_date, end_date, initial_capital, 
                     position_size, commission_pct, slippage_pct, strategy_params=None):
    """Call the backtest endpoint on the server."""
    try:
        payload = {
            "ticker": ticker,
            "strategy": strategy,
            "start_date": start_date,
            "end_date": end_date,
            "initial_capital": initial_capital,
            "position_size": position_size,
            "commission_pct": commission_pct,
            "slippage_pct": slippage_pct,
            "strategy_params": strategy_params or {}
        }
        
        response = requests.post(
            f"{API_BASE_URL}/backtest",
            json=payload,
            timeout=API_TIMEOUT
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.Timeout:
        st.error("Request timed out. The backtest may be taking too long.")
        return None
    except Exception as e:
        st.error(f"Backtest failed: {e}")
        return None


def run_monte_carlo_api(ticker, strategy, start_date, end_date, initial_capital,
                        n_simulations, n_days, position_size):
    """Call the Monte Carlo endpoint on the server."""
    try:
        payload = {
            "ticker": ticker,
            "strategy": strategy,
            "start_date": start_date,
            "end_date": end_date,
            "initial_capital": initial_capital,
            "n_simulations": n_simulations,
            "n_days": n_days,
            "position_size": position_size
        }
        
        response = requests.post(
            f"{API_BASE_URL}/monte-carlo",
            json=payload,
            timeout=API_TIMEOUT
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Monte Carlo failed: {e}")
        return None


def compare_strategies_api(ticker, start_date, end_date, initial_capital):
    """Compare all strategies on the same stock."""
    try:
        payload = {
            "ticker": ticker,
            "start_date": start_date,
            "end_date": end_date,
            "initial_capital": initial_capital
        }
        
        response = requests.post(
            f"{API_BASE_URL}/compare",
            json=payload,
            timeout=API_TIMEOUT
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Compare failed: {e}")
        return None

#UI
st.set_page_config(
    page_title="AlgoTrader Pro - Client",
    layout="wide",
    initial_sidebar_state="expanded",
)

_theme = st.get_option("theme.base") or "dark"
_is_dark = _theme != "light"

PLOTLY_LAYOUT = dict(
    template="plotly_dark" if _is_dark else "plotly_white",
    paper_bgcolor="#080C14" if _is_dark else "#FFFFFF",
    plot_bgcolor="#0D1117" if _is_dark else "#F8FAFC",
    font=dict(family="Inter", color="#6B7280" if _is_dark else "#374151"),
    margin=dict(l=0, r=0, t=30, b=0),
    legend=dict(orientation="h", y=1.08, font=dict(size=11)),
)

st.markdown("""
<style>
.metric-card {
    background: linear-gradient(145deg, #0D1117 0%, #131A26 100%);
    padding: 1.2rem;
    border-radius: 10px;
    border: 1px solid #1C2333;
    margin: 0.5rem 0;
}
.page-title {
    font-size: 2rem;
    font-weight: bold;
    margin-bottom: 1rem;
}
.page-subtitle {
    font-size: 0.9rem;
    color: #6B7280;
    margin-bottom: 1.5rem;
}
.info-banner {
    background: #1e40af;
    padding: 1rem;
    border-radius: 8px;
    margin: 1rem 0;
    color: white;
}
.error-banner {
    background: #7f1d1d;
    padding: 1rem;
    border-radius: 8px;
    margin: 1rem 0;
    color: white;
}
</style>
""", unsafe_allow_html=True)

#sidebar
with st.sidebar:
    st.markdown("# 📈 AlgoTrader Pro")
    st.caption("Client-Server Edition")
    st.divider()
    
    # Server status
    if check_server_health():
        st.success("✅ Server Connected")
    else:
        st.error("❌ Server Offline", icon="⚠️")
        st.info("Make sure to run: `uvicorn server:app --port 8000`")
    
    st.divider()
    
    # Navigation
    page = st.radio(
        "Navigation",
        ["Dashboard", "Compare Strategies", "Monte Carlo", "AI Optimization", "About"],
        label_visibility="collapsed",
    )
    
    st.divider()
    st.markdown("### ⚙️ Configuration")
    
    currency = st.selectbox("Currency", ["$ USD", "₹ INR"])
    sym = "₹" if currency == "₹ INR" else "$"
    usd_to_inr = 83.5
    
    def fmt(value):
        if sym == "₹":
            return f"₹{value * usd_to_inr:,.0f}"
        return f"${value:,.0f}"
    
    # Fetch strategies
    strategies = get_strategies()
    if not strategies:
        st.error("Could not fetch strategies. Is the server running?")
        st.stop()
    
    strategy_name = st.selectbox("Strategy", list(strategies.keys()))
    
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start Date", value=pd.to_datetime("2020-01-01"))
    with col2:
        end_date = st.date_input("End Date", value=pd.to_datetime("2024-12-31"))
    
    initial_capital = st.number_input(
        f"Initial Capital ({sym})",
        min_value=1000,
        max_value=10_000_000,
        value=100_000,
        step=10_000
    )
    capital_usd = initial_capital / usd_to_inr if sym == "₹" else initial_capital
    
    with st.expander("Advanced Options"):
        position_size = st.slider("Position Size %", 10, 100, 100, 10) / 100
        commission_pct = st.slider("Commission %", 0.0, 1.0, 0.1, 0.05) / 100
        slippage_pct = st.slider("Slippage %", 0.0, 1.0, 0.1, 0.05) / 100
    
    if sym == "₹":
        st.caption(f"💱 1 USD = ₹{usd_to_inr}")


#Dashboard
if page == "Dashboard":
    st.markdown("<div class='page-title'>📊 Dashboard</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-subtitle'>Backtest a trading strategy on historical data</div>", 
                unsafe_allow_html=True)
    
    col_ticker, col_button = st.columns([3, 1], gap="small")
    
    with col_ticker:
        ticker = st.text_input(
            "Stock Ticker",
            value="AAPL",
            help="US: AAPL, MSFT, GOOGL | India: RELIANCE.NS, INFY.NS, TCS.NS"
        ).upper().strip()
    
    with col_button:
        st.markdown("<br>", unsafe_allow_html=True)
        run_backtest = st.button("🚀 Run Backtest", use_container_width=True)
    
    if run_backtest:
        with st.spinner(f"🔄 Running backtest for {ticker}..."):
            result = run_backtest_api(
                ticker=ticker,
                strategy=strategy_name,
                start_date=str(start_date),
                end_date=str(end_date),
                initial_capital=capital_usd,
                position_size=position_size,
                commission_pct=commission_pct,
                slippage_pct=slippage_pct,
            )
        
        if result:
            st.markdown("---")
            st.markdown("### 📊 Performance Metrics")
            
            # Metrics grid
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric(
                    "Total Return",
                    f"{result['total_return_pct']:+.2f}%",
                    f"${result['final_value'] - result['initial_capital']:+,.0f}"
                )
            
            with col2:
                st.metric(
                    "CAGR",
                    f"{result['cagr_pct']:+.2f}%",
                    "Annualized growth"
                )
            
            with col3:
                st.metric(
                    "Sharpe Ratio",
                    f"{result['sharpe_ratio']:.2f}",
                    ">1.0 is good" if result['sharpe_ratio'] >= 1 else "<1.0 is risky"
                )
            
            col4, col5, col6 = st.columns(3)
            
            with col4:
                st.metric(
                    "Max Drawdown",
                    f"{result['max_drawdown_pct']:.2f}%",
                    "Worst peak-to-trough"
                )
            
            with col5:
                st.metric(
                    "Win Rate",
                    f"{result['win_rate_pct']:.1f}%",
                    f"{result['total_trades']} total trades"
                )
            
            with col6:
                st.metric(
                    "Final Value",
                    fmt(result['final_value']),
                    f"Started: {fmt(result['initial_capital'])}"
                )
            
            st.markdown("---")
            st.markdown("### 📋 Trade Log")
            
            if result['trade_log']:
                trades_df = pd.DataFrame(result['trade_log'])
                st.dataframe(trades_df, use_container_width=True, hide_index=True)
            else:
                st.info("No trades executed in this period")
            
            st.markdown("---")
            st.markdown("### 📈 Additional Metrics")
            
            metrics_df = pd.DataFrame([
                {"Metric": "Sortino Ratio", "Value": f"{result['sortino_ratio']:.2f}"},
                {"Metric": "Winning Trades", "Value": result['num_winning_trades']},
                {"Metric": "Losing Trades", "Value": result['num_losing_trades']},
            ])
            
            st.dataframe(metrics_df, use_container_width=True, hide_index=True)


#compare strategies
elif page == "Compare Strategies":
    st.markdown("<div class='page-title'>🔄 Strategy Comparison</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-subtitle'>Compare all strategies on the same stock</div>", 
                unsafe_allow_html=True)
    
    col_ticker, col_button = st.columns([3, 1], gap="small")
    
    with col_ticker:
        ticker = st.text_input("Stock Ticker", value="AAPL").upper().strip()
    
    with col_button:
        st.markdown("<br>", unsafe_allow_html=True)
        run_compare = st.button("📊 Compare All Strategies", use_container_width=True)
    
    if run_compare:
        with st.spinner(f"🔄 Comparing strategies for {ticker}..."):
            result = compare_strategies_api(
                ticker=ticker,
                start_date=str(start_date),
                end_date=str(end_date),
                initial_capital=capital_usd
            )
        
        if result and result['results']:
            st.markdown("---")
            
            # Convert to DataFrame
            df = pd.DataFrame(result['results'])
            
            st.markdown("### Strategy Rankings")
            st.dataframe(
                df.sort_values("sharpe_ratio", ascending=False),
                use_container_width=True,
                hide_index=True
            )
            
            # Charts
            col1, col2 = st.columns(2)
            
            with col1:
                fig = go.Figure()
                fig.add_trace(go.Bar(x=df['strategy'], y=df['total_return_pct'], name='Return %'))
                fig.update_layout(**PLOTLY_LAYOUT, title="Total Return by Strategy", height=400)
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                fig = go.Figure()
                fig.add_trace(go.Bar(x=df['strategy'], y=df['sharpe_ratio'], name='Sharpe Ratio'))
                fig.update_layout(**PLOTLY_LAYOUT, title="Sharpe Ratio by Strategy", height=400)
                st.plotly_chart(fig, use_container_width=True)

#Monte Carlo Simulations
elif page == "Monte Carlo":
    st.markdown("<div class='page-title'>🎲 Monte Carlo Simulation</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-subtitle'>Project possible future outcomes</div>", 
                unsafe_allow_html=True)
    
    col_ticker, col_sims = st.columns(2)
    
    with col_ticker:
        ticker = st.text_input("Stock Ticker", value="AAPL").upper().strip()
    
    with col_sims:
        n_simulations = st.number_input("Simulations", 100, 10000, 500, 100)
    
    col_days, col_button = st.columns([2, 1], gap="small")
    
    with col_days:
        n_days = st.number_input("Future Days", 30, 500, 252)
    
    with col_button:
        st.markdown("<br>", unsafe_allow_html=True)
        run_mc = st.button("🔮 Run Simulation", use_container_width=True)
    
    if run_mc:
        with st.spinner("🔄 Running Monte Carlo simulation..."):
            result = run_monte_carlo_api(
                ticker=ticker,
                strategy=strategy_name,
                start_date=str(start_date),
                end_date=str(end_date),
                initial_capital=capital_usd,
                n_simulations=n_simulations,
                n_days=n_days,
                position_size=position_size,
            )
        
        if result:
            st.markdown("---")
            st.markdown("### Monte Carlo Results")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric(
                    "Current Value",
                    fmt(result['last_value']),
                    "Last backtest value"
                )
            
            with col2:
                st.metric(
                    "Expected Final",
                    fmt(result['mean']),
                    f"Mean of {n_simulations} paths"
                )
            
            with col3:
                st.metric(
                    "Probability of Profit",
                    f"{result['prob_profit']:.1f}%",
                    "Chance of gains"
                )
            
            st.markdown("---")
            st.markdown("### Percentile Outcomes")
            
            percentiles_df = pd.DataFrame([
                {"Percentile": "5th (Worst Case)", "Value": fmt(result['percentile_5'])},
                {"Percentile": "25th", "Value": fmt(result['percentile_25'])},
                {"Percentile": "50th (Median)", "Value": fmt(result['percentile_50'])},
                {"Percentile": "75th", "Value": fmt(result['percentile_75'])},
                {"Percentile": "95th (Best Case)", "Value": fmt(result['percentile_95'])},
            ])
            
            st.dataframe(percentiles_df, use_container_width=True, hide_index=True)
            
            st.info(f"📊 {n_simulations} random paths simulated over {n_days} trading days")


#AI optimization
elif page == "AI Optimization":
    st.markdown("<div class='page-title'>🤖 AI Strategy Optimization</div>", unsafe_allow_html=True)
    
    st.markdown("""
    ### 🚀 Unique Feature: AI-Powered Parameter Optimization
    
    Use **Bayesian Optimization** (a machine learning technique) to automatically find the 
    **best parameters** for your trading strategies. This feature is **not available** in 
    typical backtesting platforms!
    
    **What it does:**
    - Tests hundreds of parameter combinations
    - Learns which parameters work best
    - Maximizes Sharpe ratio or minimizes drawdown
    - Provides optimal strategy settings
    
    **Supported Strategies:**
    - MA Crossover (optimizes fast/slow periods)
    - RSI (optimizes overbought/oversold levels)
    - Bollinger Bands (optimizes period & standard deviation)
    """)
    
    # Optimization controls
    col1, col2 = st.columns(2)
    with col1:
        opt_strategy = st.selectbox(
            "Strategy to Optimize",
            ["MA Crossover 50/200", "RSI (30/70)", "Bollinger Bands"],
            key="opt_strategy"
        )
    
    with col2:
        opt_target = st.selectbox(
            "Optimization Target",
            ["sharpe_ratio", "total_return", "max_drawdown"],
            format_func=lambda x: {
                "sharpe_ratio": "Maximize Sharpe Ratio",
                "total_return": "Maximize Total Return", 
                "max_drawdown": "Minimize Max Drawdown"
            }[x],
            key="opt_target"
        )
    
    n_iterations = st.slider("Optimization Iterations", 20, 100, 50, 
                           help="More iterations = better results but longer time")
    
    if st.button("🚀 Start AI Optimization", type="primary", use_container_width=True):
        with st.spinner("🤖 AI is optimizing parameters... This may take a few minutes"):
            try:
                # Prepare request
                opt_request = {
                    "ticker": st.session_state.get("ticker", "AAPL"),
                    "strategy": opt_strategy,
                    "start_date": start_date.strftime("%Y-%m-%d"),
                    "end_date": end_date.strftime("%Y-%m-%d"),
                    "initial_capital": initial_capital,
                    "position_size": st.session_state.get("position_size", 1.0),
                    "commission_pct": st.session_state.get("commission_pct", 0.001),
                    "slippage_pct": st.session_state.get("slippage_pct", 0.001),
                    "n_calls": n_iterations,
                    "optimization_target": opt_target
                }
                
                # Make API call
                response = requests.post(
                    f"{API_BASE_URL}/optimize",
                    json=opt_request,
                    timeout=API_TIMEOUT
                )
                
                if response.status_code == 200:
                    result = response.json()
                    
                    st.success("✅ Optimization Complete!")
                    
                    # Display results
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Best Sharpe Ratio", f"{result['final_metrics'].get('sharpe_ratio', 0):.2f}")
                    with col2:
                        st.metric("Total Return", f"{result['final_metrics'].get('total_return_pct', 0):.1f}%")
                    with col3:
                        st.metric("Max Drawdown", f"{result['final_metrics'].get('max_drawdown_pct', 0):.1f}%")
                    
                    st.subheader("🎯 Optimal Parameters Found")
                    params_df = pd.DataFrame([
                        {"Parameter": k, "Optimal Value": v} 
                        for k, v in result['best_params'].items()
                    ])
                    st.dataframe(params_df, use_container_width=True, hide_index=True)
                    
                    st.subheader("📊 Optimization Progress")
                    history = result['optimization_history']
                    if 'function_values' in history:
                        # Convert to DataFrame for plotting
                        opt_progress = pd.DataFrame({
                            'Iteration': range(1, len(history['function_values']) + 1),
                            'Objective_Value': history['function_values']
                        })
                        
                        fig = go.Figure()
                        fig.add_trace(go.Scatter(
                            x=opt_progress['Iteration'],
                            y=opt_progress['Objective_Value'],
                            mode='lines+markers',
                            name='Optimization Progress',
                            line=dict(color='#2563EB', width=2)
                        ))
                        fig.update_layout(
                            title="AI Optimization Progress",
                            xaxis_title="Iteration",
                            yaxis_title="Objective Value",
                            height=300
                        )
                        st.plotly_chart(fig, use_container_width=True)
                    
                    st.info("💡 **Pro Tip**: Run the optimized parameters in the Dashboard to see detailed backtest results!")
                    
                else:
                    st.error(f"❌ Optimization failed: {response.text}")
                    
            except requests.exceptions.Timeout:
                st.error("⏰ Optimization timed out. Try fewer iterations or check server.")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                logger.error(f"Optimization error: {e}")


#About
elif page == "About":
    st.markdown("<div class='page-title'>ℹ️ About</div>", unsafe_allow_html=True)
    
    st.markdown("""
    ### AlgoTrader Pro - Client-Server Edition
    
    This is a **scalable version** of the algorithmic trading backtester with a 
    REST API backend and Streamlit frontend.
    
    #### Architecture
    - **Backend**: FastAPI server (`server.py`)
      - Handles backtesting logic
      - Manages data fetching
      - Runs Monte Carlo simulations
      - Can be deployed independently
    
    - **Frontend**: Streamlit client (`app_client.py`)
      - User interface for backtesting
      - Communicates with backend via REST API
      - Can run on different machine than backend
    
    #### Running the Application
    
    **Terminal 1 - Start the backend server:**
    ```bash
    uvicorn server:app --port 8000 --reload
    ```
    
    **Terminal 2 - Start the frontend:**
    ```bash
    streamlit run app_client.py --server.port 8501
    ```
    
    #### Advantages of This Architecture
    1. **Scalability**: Backend and frontend can be deployed separately
    2. **Reusability**: API can be used by other applications
    3. **Flexibility**: Easy to add new endpoints
    4. **Reliability**: Server and client can be restarted independently
    5. **Performance**: Can run resource-intensive backtests on a separate server
    
    #### API Endpoints Available
    - `GET /health` - Server health check
    - `GET /strategies` - List available strategies
    - `POST /backtest` - Run a backtest
    - `POST /monte-carlo` - Run Monte Carlo simulation
    - `POST /compare` - Compare all strategies
    - `GET /data-summary` - Get cached data info
    - `POST /fetch-data` - Fetch and cache stock data
    
    #### Supported Strategies
    - MA Crossover (50/200)
    - RSI (30/70)
    - MACD Crossover
    - Bollinger Bands
    """)
    
    st.divider()
    st.info(
        "💡 **Tip**: You can also use the API directly from Python, Postman, or any HTTP client!"
    )
