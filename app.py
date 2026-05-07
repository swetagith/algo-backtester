

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import io

from data_fetcher import fetch_stock_data, get_data_summary
from indicators   import add_all_indicators
from strategies   import STRATEGIES
from backtester   import run_backtest, buy_and_hold_benchmark
from metrics      import calculate_metrics, get_drawdown_series
from monte_carlo  import run_monte_carlo


st.set_page_config(
    page_title="AlgoTrader Pro",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

_theme   = st.get_option("theme.base") or "dark"
_is_dark = _theme != "light"

PLOTLY_LAYOUT = dict(
    template      = "plotly_dark"  if _is_dark else "plotly_white",
    paper_bgcolor = "#080C14"      if _is_dark else "#FFFFFF",
    plot_bgcolor  = "#0D1117"      if _is_dark else "#F8FAFC",
    font          = dict(family="Inter", color="#6B7280" if _is_dark else "#374151"),
    margin        = dict(l=0, r=0, t=30, b=0),
    legend        = dict(orientation="h", y=1.08, font=dict(size=11)),
)

if _is_dark:
    _css_vars = """
    :root {
        --bg-primary:    #080C14;
        --bg-secondary:  #0D1117;
        --bg-card:       #0D1117;
        --bg-card2:      #131A26;
        --border:        #1C2333;
        --border-hover:  #2D3F5C;
        --text-primary:  #F1F5F9;
        --text-secondary:#9CA3AF;
        --text-muted:    #4B5563;
        --text-label:    #6B7280;
        --nav-color:     #8B95A7;
    }"""
else:
    _css_vars = """
    :root {
        --bg-primary:    #F8FAFC;
        --bg-secondary:  #FFFFFF;
        --bg-card:       #FFFFFF;
        --bg-card2:      #F1F5F9;
        --border:        #E2E8F0;
        --border-hover:  #CBD5E1;
        --text-primary:  #0F172A;
        --text-secondary:#475569;
        --text-muted:    #94A3B8;
        --text-label:    #64748B;
        --nav-color:     #64748B;
    }"""

st.markdown(f"<style>{_css_vars}</style>", unsafe_allow_html=True)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;500;600;700;800&family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@300;400;500&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

section[data-testid="stSidebar"] { border-right: 1px solid var(--border); }
section[data-testid="stSidebar"] .stRadio label {
    font-family: 'Inter', sans-serif; font-size: 0.88rem;
    color: var(--nav-color); padding: 0.4rem 0; transition: color 0.2s;
}
section[data-testid="stSidebar"] .stRadio label:hover { color: var(--text-primary); }

.kpi-grid { display: grid; grid-template-columns: repeat(3,1fr); gap: 12px; margin-bottom: 24px; }
.kpi-card {
    background: linear-gradient(145deg, var(--bg-card) 0%, var(--bg-card2) 100%);
    border: 1px solid var(--border); border-radius: 10px;
    padding: 1.1rem 1.3rem; position: relative; overflow: hidden;
    transition: border-color 0.2s, transform 0.2s;
}
.kpi-card:hover { border-color: var(--border-hover); transform: translateY(-2px); }
.kpi-card::before { content:''; position:absolute; top:0; left:0; right:0; height:2px; }
.kpi-card.positive::before { background: linear-gradient(90deg, #10B981, #059669); }
.kpi-card.negative::before { background: linear-gradient(90deg, #EF4444, #DC2626); }
.kpi-card.neutral::before  { background: linear-gradient(90deg, #3B82F6, #2563EB); }
.kpi-label { font-size:0.68rem; font-weight:500; text-transform:uppercase; letter-spacing:0.12em; color:var(--text-muted); margin-bottom:6px; }
.kpi-value { font-family:'IBM Plex Mono',monospace; font-size:1.55rem; font-weight:600; line-height:1; }
.kpi-sub   { font-size:0.72rem; color:var(--text-muted); margin-top:4px; }
.positive .kpi-value { color: #10B981; }
.negative .kpi-value { color: #EF4444; }
.neutral  .kpi-value { color: #60A5FA; }

.sec-header {
    font-family:'Syne',sans-serif; font-size:0.75rem; font-weight:600;
    text-transform:uppercase; letter-spacing:0.15em; color:var(--text-label);
    margin:1.8rem 0 0.8rem; padding-bottom:6px; border-bottom:1px solid var(--border);
}

.stButton > button {
    background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
    color: white !important; border: none !important; border-radius: 8px !important;
    font-family:'Syne',sans-serif !important; font-weight:600 !important;
    font-size:0.9rem !important; padding:0.65rem 1.5rem !important;
    width:100% !important; letter-spacing:0.03em;
    transition: opacity 0.2s, transform 0.1s !important;
}
.stButton > button:hover { opacity:0.9 !important; transform:translateY(-1px) !important; }

.info-box {
    background: var(--bg-card); border: 1px solid var(--border);
    border-left: 3px solid #3B82F6; border-radius: 8px;
    padding: 1rem 1.25rem; margin: 0.75rem 0;
    font-size: 0.88rem; color: var(--text-secondary); line-height: 1.6;
}
.info-box strong { color: var(--text-primary); }
.info-box code { background:var(--bg-card2); color:#60A5FA; padding:1px 5px; border-radius:3px; font-family:'IBM Plex Mono',monospace; font-size:0.82rem; }

.faq-q { font-family:'Syne',sans-serif; font-size:0.95rem; font-weight:600; color:var(--text-primary); margin-top:1.2rem; }
.faq-a { font-size:0.88rem; color:var(--text-secondary); line-height:1.7; margin-top:4px; padding-left:1rem; border-left:2px solid var(--border); }

.page-title { font-family:'Syne',sans-serif; font-size:1.8rem; font-weight:800; color:var(--text-primary); letter-spacing:-0.02em; margin-bottom:4px; }
.page-sub { font-size:0.88rem; color:var(--text-muted); margin-bottom:1.5rem; }

.step-card { display:flex; gap:1rem; background:var(--bg-card); border:1px solid var(--border); border-radius:10px; padding:1.1rem 1.3rem; margin-bottom:10px; align-items:flex-start; }
.step-num { font-family:'IBM Plex Mono',monospace; font-size:1.1rem; font-weight:600; color:#3B82F6; min-width:28px; }
.step-content { flex:1; }
.step-title { font-weight:600; color:var(--text-primary); font-size:0.92rem; }
.step-desc  { color:var(--text-secondary); font-size:0.82rem; margin-top:3px; line-height:1.5; }
.step-desc code { background:var(--bg-card2); color:#60A5FA; padding:1px 5px; border-radius:3px; font-family:'IBM Plex Mono',monospace; font-size:0.8rem; }

.stock-card { background:var(--bg-card); border:1px solid var(--border); border-radius:10px; padding:1rem; }
.stock-card hr { border-color:var(--border); margin:8px 0; }

.currency-badge { display:inline-block; background:#1e3a5f; color:#60A5FA; font-family:'IBM Plex Mono',monospace; font-size:0.75rem; padding:2px 10px; border-radius:20px; margin-left:8px; vertical-align:middle; }
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════
def metric_card(label, value, sub="", positive=None):
    cls = "positive" if positive is True else ("negative" if positive is False else "neutral")
    return f"""
    <div class="kpi-card {cls}">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        {'<div class="kpi-sub">'+sub+'</div>' if sub else ''}
    </div>"""

def section(title):
    st.markdown(f'<div class="sec-header">{title}</div>', unsafe_allow_html=True)

def run_full_backtest(ticker, start, end, strategy_name, capital, commission, slippage, rf_rate):
    df      = fetch_stock_data(ticker, str(start), str(end))
    df      = add_all_indicators(df)
    df      = STRATEGIES[strategy_name](df)
    result  = run_backtest(df, initial_capital=capital, commission_pct=commission, slippage_pct=slippage)
    metrics = calculate_metrics(result.portfolio_values, result.trades, capital, rf_rate)
    result.metrics = metrics
    bh      = buy_and_hold_benchmark(df, capital)
    bh_met  = calculate_metrics(bh, [], capital, rf_rate)
    return df, result, metrics, bh, bh_met


# ═══════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("""
    <div style='padding:1rem 0 0.5rem;'>
        <span style='font-family:Syne,sans-serif;font-size:1.2rem;font-weight:800;color:var(--text-primary);'>
            📈 AlgoTrader Pro
        </span><br>
       
    </div>
    """, unsafe_allow_html=True)
    st.divider()

    page = st.radio(
        "Navigation",
        ["📊  Dashboard", "🔄  Compare Stocks", "🎲  Monte Carlo", "📖  How to Use", "❓  FAQ"],
        label_visibility="collapsed",
    )
    st.divider()

    st.markdown("<p style='font-size:0.72rem;color:var(--text-muted);font-weight:600;text-transform:uppercase;letter-spacing:0.1em;'>Backtest Config</p>", unsafe_allow_html=True)

    currency   = st.selectbox("💱 Currency", ["$ USD", "₹ INR"])
    sym        = "₹" if currency == "₹ INR" else "$"
    usd_to_inr = 83.5

    def fmt(value: float) -> str:
        if sym == "₹":
            return f"₹{value * usd_to_inr:,.0f}"
        return f"${value:,.0f}"

    def fmt_price(value: float) -> str:
        if sym == "₹":
            return f"₹{value * usd_to_inr:,.2f}"
        return f"${value:,.2f}"

    strategy_name = st.selectbox("Strategy", list(STRATEGIES.keys()))

    col1, col2 = st.columns(2)
    with col1: start_date = st.date_input("Start", value=pd.to_datetime("2020-01-01"))
    with col2: end_date   = st.date_input("End",   value=pd.to_datetime("2024-12-31"))

    initial_capital = st.number_input(f"Capital ({sym})", min_value=1000, max_value=10_000_000, value=100_000, step=10_000)
    capital_usd     = initial_capital / usd_to_inr if sym == "₹" else initial_capital

    with st.expander("⚙️ Advanced"):
        commission_pct = st.slider("Commission %", 0.0, 1.0, 0.1, 0.05) / 100
        slippage_pct   = st.slider("Slippage %",   0.0, 1.0, 0.1, 0.05) / 100
        risk_free_rate = st.slider("Risk-Free Rate %", 0.0, 10.0, 5.0, 0.5) / 100

    if sym == "₹":
        st.caption(f"💱 1 USD = ₹{usd_to_inr}")


# ═══════════════════════════════════════════════════════════
# PAGE 1: DASHBOARD
# ═══════════════════════════════════════════════════════════
if page == "📊  Dashboard":

    st.markdown(f"<div class='page-title'>Dashboard <span class='currency-badge'>{currency}</span></div>", unsafe_allow_html=True)
    st.markdown("<div class='page-sub'>Backtest a single strategy on any stock</div>", unsafe_allow_html=True)

    col_t, col_b = st.columns([3, 1])
    with col_t:
        ticker = st.text_input("Stock Ticker", value="AAPL", help="US: AAPL, MSFT | India: RELIANCE or RELIANCE.NS, TCS or TCS.NS").upper().strip()
    with col_b:
        st.markdown("<br>", unsafe_allow_html=True)
        run = st.button("🚀 Run Backtest")

    if run:
        with st.spinner(f"Fetching {ticker} and running backtest..."):
            try:
                df, result, metrics, bh, bh_met = run_full_backtest(
                    ticker, start_date, end_date, strategy_name,
                    capital_usd, commission_pct, slippage_pct, risk_free_rate
                )
            except Exception as e:
                st.error(f"❌ Error: {e}")
                st.stop()

        section("Performance Overview")
        cards_html  = "<div class='kpi-grid'>"
        cards_html += metric_card("Total Return",  f"{metrics['Total Return (%)']:+.2f}%", f"Started {fmt(capital_usd)}", metrics["Total Return (%)"] >= 0)
        cards_html += metric_card("CAGR",          f"{metrics['CAGR (%)']:+.2f}%",         "Compound annual", metrics["CAGR (%)"] >= 0)
        cards_html += metric_card("Sharpe Ratio",  f"{metrics['Sharpe Ratio']:.2f}",       ">1.0 is good", metrics["Sharpe Ratio"] >= 1)
        cards_html += metric_card("Max Drawdown",  f"{metrics['Max Drawdown (%)']:.2f}%",  "Worst peak-to-trough", False)
        cards_html += metric_card("Win Rate",      f"{metrics['Win Rate (%)']:.1f}%",      f"{metrics['Total Trades']} trades total", metrics["Win Rate (%)"] >= 50)
        cards_html += metric_card("Final Value",   fmt(result.final_value),                f"Profit Factor: {metrics['Profit Factor']:.2f}x", result.final_value >= capital_usd)
        cards_html += "</div>"
        st.markdown(cards_html, unsafe_allow_html=True)

        section("Price Chart with Buy / Sell Signals")
        buys  = df[df["Signal"] == 1]
        sells = df[df["Signal"] == -1]
        fig = go.Figure()
        fig.add_trace(go.Candlestick(x=df.index, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"],
            name=ticker, increasing_line_color="#10B981", decreasing_line_color="#EF4444"))
        for period, color in [(20,"#60A5FA"),(50,"#F59E0B"),(200,"#A78BFA")]:
            col_name = f"SMA_{period}"
            if col_name in df.columns:
                fig.add_trace(go.Scatter(x=df.index, y=df[col_name], name=f"SMA {period}", line=dict(color=color, width=1.2), opacity=0.7))
        fig.add_trace(go.Scatter(x=buys.index,  y=buys["Close"]  * 0.985, mode="markers", name="BUY",
            marker=dict(symbol="triangle-up",   size=12, color="#10B981", line=dict(color="#fff",width=1))))
        fig.add_trace(go.Scatter(x=sells.index, y=sells["Close"] * 1.015, mode="markers", name="SELL",
            marker=dict(symbol="triangle-down", size=12, color="#EF4444", line=dict(color="#fff",width=1))))
        fig.update_layout(**PLOTLY_LAYOUT, height=420, xaxis_rangeslider_visible=False)
        st.plotly_chart(fig, use_container_width=True)

        section("Portfolio Value vs Buy & Hold")
        pv_display = result.portfolio_values * (usd_to_inr if sym == "₹" else 1)
        bh_display = bh * (usd_to_inr if sym == "₹" else 1)
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=pv_display.index, y=pv_display.values, name="Strategy",
            line=dict(color="#3B82F6", width=2.5), fill="tozeroy", fillcolor="rgba(59,130,246,0.04)"))
        fig2.add_trace(go.Scatter(x=bh_display.index, y=bh_display.values, name="Buy & Hold",
            line=dict(color="#6B7280", width=2, dash="dot")))
        fig2.update_layout(**PLOTLY_LAYOUT, height=320, yaxis_title=f"Portfolio Value ({sym})")
        st.plotly_chart(fig2, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            section("Drawdown Curve")
            dd = get_drawdown_series(result.portfolio_values)
            fig3 = go.Figure()
            fig3.add_trace(go.Scatter(x=dd.index, y=dd.values, fill="tozeroy",
                fillcolor="rgba(239,68,68,0.1)", line=dict(color="#EF4444",width=1.5), name="Drawdown"))
            fig3.update_layout(**PLOTLY_LAYOUT, height=260, yaxis_title="Drawdown (%)")
            st.plotly_chart(fig3, use_container_width=True)
        with c2:
            if "RSI" in df.columns:
                section("RSI Indicator")
                fig4 = go.Figure()
                fig4.add_trace(go.Scatter(x=df.index, y=df["RSI"], line=dict(color="#A78BFA",width=1.5), name="RSI"))
                fig4.add_hline(y=70, line_dash="dot", line_color="#EF4444", opacity=0.5)
                fig4.add_hline(y=30, line_dash="dot", line_color="#10B981", opacity=0.5)
                fig4.add_hrect(y0=70, y1=100, fillcolor="rgba(239,68,68,0.04)", line_width=0)
                fig4.add_hrect(y0=0,  y1=30,  fillcolor="rgba(16,185,129,0.04)", line_width=0)
                fig4.update_layout(**PLOTLY_LAYOUT, height=260, yaxis=dict(range=[0,100]))
                st.plotly_chart(fig4, use_container_width=True)

        section("Full Metrics Comparison")
        keys = ["Total Return (%)", "CAGR (%)", "Annualized Volatility (%)",
                "Sharpe Ratio", "Sortino Ratio", "Max Drawdown (%)",
                "Calmar Ratio", "Total Trades", "Win Rate (%)", "Profit Factor"]
        comp_df = pd.DataFrame({
            "Metric":     keys,
            "Strategy":   [metrics.get(k, "—") for k in keys],
            "Buy & Hold": [bh_met.get(k, "—") for k in keys],
        }).set_index("Metric")
        st.dataframe(comp_df, use_container_width=True)

        if result.trades:
            section("Individual Trade Log")
            trade_rows = [{
                "Entry Date":      t.entry_date,
                "Exit Date":       t.exit_date,
                f"Entry ({sym})":  fmt_price(t.entry_price),
                f"Exit ({sym})":   fmt_price(t.exit_price),
                "Shares":          t.shares,
                f"P&L ({sym})":    fmt(t.pnl),
                "P&L (%)":         f"{t.pnl_pct:+.2f}%",
                "Result":          "✅ Win" if t.pnl > 0 else "❌ Loss",
            } for t in result.trades]
            trade_df = pd.DataFrame(trade_rows)
            st.dataframe(trade_df, use_container_width=True, height=280)

            section("Export Results")
            ecol1, ecol2, ecol3 = st.columns(3)
            with ecol1:
                st.download_button("📥 Trade Log (CSV)", trade_df.to_csv(index=False).encode("utf-8"), file_name=f"{ticker}_trades.csv", mime="text/csv")
            with ecol2:
                metrics_df = pd.DataFrame(metrics.items(), columns=["Metric","Value"])
                st.download_button("📥 Metrics (CSV)", metrics_df.to_csv(index=False).encode("utf-8"), file_name=f"{ticker}_metrics.csv", mime="text/csv")
            with ecol3:
                pv = result.portfolio_values.reset_index()
                pv.columns = ["Date", f"Portfolio_Value_{sym}"]
                if sym == "₹":
                    pv[f"Portfolio_Value_{sym}"] *= usd_to_inr
                st.download_button("📥 Portfolio Values (CSV)", pv.to_csv(index=False).encode("utf-8"), file_name=f"{ticker}_portfolio.csv", mime="text/csv")
        else:
            st.info("No completed trades in this period. Try a longer date range or different strategy.")

    else:
        st.markdown("""
        <div style='text-align:center;padding:4rem 2rem;'>
            <div style='font-size:4rem;'>📊</div>
            <h3 style='font-family:Syne,sans-serif;color:var(--text-label);font-size:1.2rem;font-weight:600;margin-top:1rem;'>
                Enter a ticker and hit Run Backtest
            </h3>
            <p style='font-size:0.85rem;color:var(--text-muted);margin-top:0.5rem;'>
                US stocks: AAPL · MSFT · TSLA · NVDA<br>
                Indian stocks: RELIANCE.NS · TCS.NS · INFY.NS
            </p>
        </div>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
# PAGE 2: COMPARE STOCKS
# ═══════════════════════════════════════════════════════════
elif page == "🔄  Compare Stocks":

    st.markdown(f"<div class='page-title'>Compare Stocks <span class='currency-badge'>{currency}</span></div>", unsafe_allow_html=True)
    st.markdown("<div class='page-sub'>Run the same strategy on up to 3 stocks and compare side by side</div>", unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    with c1: t1 = st.text_input("Stock 1", value="AAPL").upper().strip()
    with c2: t2 = st.text_input("Stock 2", value="MSFT").upper().strip()
    with c3: t3 = st.text_input("Stock 3 (optional)", value="").upper().strip()

    run_cmp = st.button("🔄 Run Comparison")

    if run_cmp:
        tickers     = [t for t in [t1, t2, t3] if t]
        results_map = {}
        COLORS      = ["#3B82F6", "#10B981", "#F59E0B"]

        for tk in tickers:
            with st.spinner(f"Running backtest for {tk}..."):
                try:
                    df, result, met, bh, _ = run_full_backtest(
                        tk, start_date, end_date, strategy_name,
                        capital_usd, commission_pct, slippage_pct, risk_free_rate
                    )
                    results_map[tk] = (df, result, met, bh)
                except Exception as e:
                    st.warning(f"⚠️ Skipped {tk}: {e}")

        if not results_map:
            st.error("No valid data. Check symbols and try again.")
            st.stop()

        section("Performance Summary")
        header_cols = st.columns(len(results_map))
        for col, (tk, (_, _, met, _)) in zip(header_cols, results_map.items()):
            ret_color = "#10B981" if met["Total Return (%)"] >= 0 else "#EF4444"
            col.markdown(f"""
            <div class='stock-card'>
                <div style='font-family:Syne,sans-serif;font-size:1.1rem;font-weight:700;color:var(--text-primary);'>{tk}</div>
                <hr>
                <div style='font-size:0.8rem;color:var(--text-muted);'>Total Return</div>
                <div style='font-family:IBM Plex Mono,monospace;font-size:1.3rem;font-weight:600;color:{ret_color};'>{met["Total Return (%)"]:+.2f}%</div>
                <div style='margin-top:8px;font-size:0.78rem;color:var(--text-muted);'>
                    CAGR: <span style='color:var(--text-primary);'>{met["CAGR (%)"]:.2f}%</span> &nbsp;
                    Sharpe: <span style='color:var(--text-primary);'>{met["Sharpe Ratio"]:.2f}</span><br>
                    Max DD: <span style='color:#EF4444;'>{met["Max Drawdown (%)"]:.2f}%</span> &nbsp;
                    Win Rate: <span style='color:var(--text-primary);'>{met["Win Rate (%)"]:.1f}%</span>
                </div>
            </div>""", unsafe_allow_html=True)

        section("Portfolio Value Comparison")
        fig_cmp = go.Figure()
        for i, (tk, (_, result, _, _)) in enumerate(results_map.items()):
            pv = result.portfolio_values * (usd_to_inr if sym == "₹" else 1)
            fig_cmp.add_trace(go.Scatter(x=pv.index, y=pv.values, name=tk, line=dict(color=COLORS[i], width=2.5)))
        fig_cmp.update_layout(**PLOTLY_LAYOUT, height=380, yaxis_title=f"Portfolio Value ({sym})")
        st.plotly_chart(fig_cmp, use_container_width=True)

        section("Drawdown Comparison")
        fig_dd = go.Figure()
        for i, (tk, (_, result, _, _)) in enumerate(results_map.items()):
            dd = get_drawdown_series(result.portfolio_values)
            fig_dd.add_trace(go.Scatter(x=dd.index, y=dd.values, name=tk, line=dict(color=COLORS[i], width=1.8)))
        fig_dd.update_layout(**PLOTLY_LAYOUT, height=280, yaxis_title="Drawdown (%)")
        st.plotly_chart(fig_dd, use_container_width=True)

        section("Detailed Metrics Table")
        cmp_keys = ["Total Return (%)", "CAGR (%)", "Sharpe Ratio", "Sortino Ratio",
                    "Max Drawdown (%)", "Win Rate (%)", "Profit Factor", "Total Trades"]
        cmp_data = {"Metric": cmp_keys}
        for tk, (_, _, met, _) in results_map.items():
            cmp_data[tk] = [met.get(k, "—") for k in cmp_keys]
        st.dataframe(pd.DataFrame(cmp_data).set_index("Metric"), use_container_width=True)

        section("Export")
        st.download_button("📥 Download Comparison (CSV)",
            pd.DataFrame(cmp_data).set_index("Metric").to_csv().encode("utf-8"),
            file_name="comparison_metrics.csv", mime="text/csv")


# ═══════════════════════════════════════════════════════════
# PAGE 3: MONTE CARLO
# ═══════════════════════════════════════════════════════════
elif page == "🎲  Monte Carlo":

    st.markdown(f"<div class='page-title'>Monte Carlo Simulation <span class='currency-badge'>{currency}</span></div>", unsafe_allow_html=True)
    st.markdown("<div class='page-sub'>Project future portfolio paths using randomized return simulations</div>", unsafe_allow_html=True)

    c1, c2, c3 = st.columns([2,1,1])
    with c1: mc_ticker    = st.text_input("Stock Ticker", value="AAPL").upper().strip()
    with c2: n_sims       = st.number_input("Simulations", min_value=100, max_value=1000, value=500, step=100)
    with c3: n_days_ahead = st.number_input("Days to Project", min_value=30, max_value=756, value=252, step=30)

    run_mc = st.button("🎲 Run Monte Carlo")

    if run_mc:
        with st.spinner("Running backtest + Monte Carlo simulations..."):
            try:
                _, result, metrics, _, _ = run_full_backtest(
                    mc_ticker, start_date, end_date, strategy_name,
                    capital_usd, commission_pct, slippage_pct, risk_free_rate
                )
                mc = run_monte_carlo(result.portfolio_values, int(n_sims), int(n_days_ahead))
            except Exception as e:
                st.error(f"❌ Error: {e}")
                st.stop()

        rate = usd_to_inr if sym == "₹" else 1

        section("Simulation Summary")
        cards_html  = "<div class='kpi-grid'>"
        cards_html += metric_card("Current Value",   fmt(mc['last_value']),    "End of backtest", None)
        cards_html += metric_card("Median Outcome",  fmt(mc['percentile_50']), "50th percentile", mc["percentile_50"] >= mc["last_value"])
        cards_html += metric_card("Best Case (95%)", fmt(mc['percentile_95']), "Top 5% of paths", True)
        cards_html += metric_card("Worst Case (5%)", fmt(mc['percentile_5']),  "Bottom 5% of paths", mc["percentile_5"] >= mc["last_value"])
        cards_html += metric_card("Prob. of Profit", f"{mc['prob_profit']:.1f}%",  "Paths above current", mc["prob_profit"] >= 50)
        cards_html += metric_card("Prob. -20% Loss", f"{mc['prob_loss_20']:.1f}%", "Paths losing >20%", False)
        cards_html += "</div>"
        st.markdown(cards_html, unsafe_allow_html=True)

        section("Simulated Portfolio Paths")
        fig_mc = go.Figure()
        x_axis = list(range(mc["n_days"]))
        show_n = min(150, mc["n_simulations"])
        for i in range(show_n):
            fig_mc.add_trace(go.Scatter(x=x_axis, y=mc["simulations"][:, i] * rate,
                mode="lines", line=dict(width=0.4, color="rgba(59,130,246,0.08)"),
                showlegend=False, hoverinfo="skip"))
        for pct_key, color, label in [
            ("percentile_95", "#10B981", "95th Percentile"),
            ("percentile_50", "#3B82F6", "Median"),
            ("percentile_5",  "#EF4444", "5th Percentile"),
        ]:
            fig_mc.add_hline(y=mc[pct_key]*rate, line_dash="dot", line_color=color,
                             annotation_text=f"{label}: {fmt(mc[pct_key])}", annotation_position="right", line_width=1.5)
        fig_mc.add_hline(y=mc["last_value"]*rate, line_dash="solid", line_color="#F59E0B",
                         annotation_text=f"Current: {fmt(mc['last_value'])}", annotation_position="right", line_width=1.5)
        fig_mc.update_layout(**PLOTLY_LAYOUT, height=420, xaxis_title="Trading Days Ahead", yaxis_title=f"Portfolio Value ({sym})")
        st.plotly_chart(fig_mc, use_container_width=True)

        section("Distribution of Final Portfolio Values")
        fig_hist = go.Figure()
        fig_hist.add_trace(go.Histogram(x=mc["final_values"]*rate, nbinsx=50, marker_color="#3B82F6", opacity=0.8, name="Final Values"))
        fig_hist.add_vline(x=mc["last_value"]*rate,    line_dash="solid", line_color="#F59E0B", annotation_text="Current",  line_width=1.5)
        fig_hist.add_vline(x=mc["percentile_50"]*rate, line_dash="dot",   line_color="#10B981", annotation_text="Median",   line_width=1.5)
        fig_hist.add_vline(x=mc["percentile_5"]*rate,  line_dash="dot",   line_color="#EF4444", annotation_text="5th %ile", line_width=1.5)
        fig_hist.update_layout(**PLOTLY_LAYOUT, height=280, xaxis_title=f"Final Portfolio Value ({sym})", yaxis_title="Frequency")
        st.plotly_chart(fig_hist, use_container_width=True)

        section("Interpretation")
        chg = ((mc['percentile_50']/mc['last_value'])-1)*100
        st.markdown(f"""
        <div class='info-box'>
            Based on <strong>{n_sims} simulations</strong> projecting <strong>{n_days_ahead} trading days</strong>
            forward using historical return statistics of <strong>{mc_ticker}</strong>:<br><br>
            • <strong>{mc['prob_profit']:.1f}% probability</strong> the portfolio grows from {fmt(mc['last_value'])}<br>
            • <strong>Median expected outcome</strong> is {fmt(mc['percentile_50'])} ({chg:+.1f}% from current)<br>
            • Best 5% of scenarios: portfolio reaches <strong>{fmt(mc['percentile_95'])}</strong><br>
            • Worst 5% of scenarios: portfolio falls to <strong>{fmt(mc['percentile_5'])}</strong><br>
            • <strong>{mc['prob_loss_20']:.1f}% chance</strong> of losing more than 20% of portfolio value
        </div>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
# PAGE 4: HOW TO USE
# ═══════════════════════════════════════════════════════════
elif page == "📖  How to Use":

    st.markdown("<div class='page-title'>How to Use</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-sub'>Step-by-step guide to running your first backtest</div>", unsafe_allow_html=True)

    steps = [
        ("01", "Choose a Page", "Use the left sidebar to navigate. Start with <b>Dashboard</b> for a single stock backtest, <b>Compare Stocks</b> to compare multiple, or <b>Monte Carlo</b> for future projections."),
        ("02", "Select Currency", "Choose <code>$ USD</code> or <code>₹ INR</code> from the Currency dropdown in the sidebar. All values including portfolio value, P&L, and trade prices will display in your chosen currency. Exchange rate: 1 USD = ₹83.5"),
        ("03", "Enter a Stock Ticker", "Type a valid stock symbol in the ticker field.<br>US stocks: <code>AAPL</code> <code>MSFT</code> <code>TSLA</code> <code>NVDA</code> <code>GOOGL</code><br>Indian stocks: <code>RELIANCE.NS</code> <code>TCS.NS</code> <code>INFY.NS</code> <code>TATAMOTORS.NS</code>"),
        ("04", "Set Date Range", "Pick a Start and End date in the sidebar. Minimum recommended range is <b>1 year</b>. For MA Crossover you need at least <b>200 days</b>. Use <b>2024-12-31</b> as a safe end date — avoid 2025."),
        ("05", "Select a Strategy", "<b>MA Crossover</b> — Golden/Death cross (trending markets)<br><b>RSI</b> — Mean reversion at overbought/oversold levels<br><b>MACD</b> — Momentum crossover signals<br><b>Bollinger Bands</b> — Price breakout at statistical bands"),
        ("06", "Set Initial Capital", "Enter starting capital in your selected currency. If INR is selected enter Rupees directly. This only affects P&L display, not strategy signals."),
        ("07", "Click Run Backtest", "Hit the blue button. The app downloads fresh data, applies the strategy, simulates all trades, and displays full results."),
        ("08", "Interpret the Results", "Check the <b>KPI cards</b> at the top for a quick summary. Scroll for the price chart, portfolio vs Buy & Hold, drawdown curve, metrics table, and trade log."),
        ("09", "Export Your Data", "Find <b>3 Download CSV buttons</b> at the bottom of Dashboard — trade log, metrics, and portfolio values in your selected currency."),
        ("10", "Compare Multiple Stocks", "Go to <b>Compare Stocks</b>, enter 2-3 tickers, and run. Same strategy applied to all stocks simultaneously."),
    ]

    for num, title, desc in steps:
        st.markdown(f"""
        <div class='step-card'>
            <div class='step-num'>{num}</div>
            <div class='step-content'>
                <div class='step-title'>{title}</div>
                <div class='step-desc'>{desc}</div>
            </div>
        </div>""", unsafe_allow_html=True)

    section("Understanding the Metrics")
    for name, desc in [
        ("Total Return %",   "How much money the strategy made/lost as a percentage of initial capital"),
        ("CAGR",             "Compound Annual Growth Rate — the year-on-year equivalent return"),
        ("Sharpe Ratio",     "Return per unit of risk. >1.0 = good, >2.0 = very good, >3.0 = excellent"),
        ("Sortino Ratio",    "Like Sharpe but only penalizes downside risk — more realistic"),
        ("Max Drawdown",     "The single worst peak-to-trough loss during the test period"),
        ("Win Rate %",       "Percentage of trades that were profitable"),
        ("Profit Factor",    "Total winning amount / total losing amount. >1.0 means profitable overall"),
        ("Calmar Ratio",     "CAGR divided by Max Drawdown — reward vs worst-case risk"),
    ]:
        st.markdown(f"<div class='info-box'><strong>{name}</strong><br>{desc}</div>", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
# PAGE 5: FAQ
# ═══════════════════════════════════════════════════════════
elif page == "❓  FAQ":

    st.markdown("<div class='page-title'>Frequently Asked Questions</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-sub'>Common questions about the backtester and trading concepts</div>", unsafe_allow_html=True)

    faqs = [
        ("🔧 Technical", [
            ("Why does it show 'No data found' for Indian stocks?",
             "Yahoo Finance occasionally rate-limits or blocks Indian .NS symbol downloads. Wait 5-10 minutes and try again, or use a VPN. The app automatically tries .NS and .BO formats."),
            ("Why do I get a 'Rate Limited' error?",
             "Yahoo Finance has request limits. Wait 10-15 minutes before trying again. The app caches data locally so the same ticker+date only downloads once."),
            ("Why doesn't the app work with 2025 dates?",
             "Yahoo Finance data for very recent dates is often incomplete. Always use an end date of 2024-12-31 or earlier for best results."),
            ("What does the data_cache folder do?",
             "Stores downloaded stock data as CSV files so the same stock isn't re-downloaded every run. If you get data errors, delete the data_cache folder and re-run."),
        ]),
        ("💱 Currency", [
            ("How does the INR conversion work?",
             "The app uses a fixed rate of 1 USD = ₹83.5. All portfolio values and trade prices are multiplied by this rate when INR is selected. Calculations are always done in USD internally."),
            ("Does currency selection affect strategy results?",
             "No — currency only affects how numbers are displayed. Sharpe Ratio, win rate, and all percentage metrics remain the same regardless of currency."),
        ]),
        ("📊 Strategies", [
            ("Which strategy is best?",
             "No universally best strategy exists — it depends on market conditions. MA Crossover works in trending markets. RSI and Bollinger Bands work better in ranging markets."),
            ("Why does MA Crossover show no trades?",
             "It needs at least 200 days of data to calculate the 200-day SMA. Use a start date at least 1 year before your analysis period."),
            ("Can I lose money with a high win rate?",
             "Yes! If average losses are much larger than average wins, a 60% win rate can still lose money overall. Always check Profit Factor — must be >1.0 to be profitable."),
        ]),
        ("🎲 Monte Carlo", [
            ("What does Monte Carlo simulation tell me?",
             "It shows the range of possible future outcomes based on historical return statistics. Instead of one answer, it gives thousands of possible scenarios and their probabilities."),
            ("Is Monte Carlo a prediction?",
             "No. It assumes future returns follow the same distribution as past returns — not guaranteed. It's a risk analysis tool, not a crystal ball."),
            ("How many simulations should I run?",
             "500 gives a stable distribution. 100 is fast but noisier. 1000 is very accurate but slower. 500 is the standard choice."),
        ]),
    ]

    for category, qas in faqs:
        section(category)
        for q, a in qas:
            st.markdown(f"<div class='faq-q'>❓ {q}</div>", unsafe_allow_html=True)
            st.markdown(f"<div class='faq-a'>{a}</div>", unsafe_allow_html=True)
