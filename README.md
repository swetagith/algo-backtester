#Algorithmic Trading Backtester
### Minor Project — B.Tech CSE | Finance + Technology

---

###What This Project Does
Tests trading strategies on historical stock data to see how profitable they
would have been — without risking any real money.

---

## Project Structure
```
algo_backtester/
├── app.py              ← Original: All-in-one Streamlit app
├── server.py           ← NEW: FastAPI backend server
├── app_client.py       ← NEW: Streamlit client (uses server)
│
├── backtester.py       ← Core simulation engine
├── strategies.py       ← 4 trading strategy implementations
├── indicators.py       ← Technical indicators (SMA, EMA, RSI, MACD, Bollinger Bands)
├── metrics.py          ← Performance metrics calculation
├── data_fetcher.py     ← Yahoo Finance integration
├── monte_carlo.py      ← Monte Carlo simulation logic
│
├── start_app.py        ← Cross-platform startup script
├── start_app.bat       ← Windows startup script
│
├── requirements.txt    ← Python dependencies
├── ARCHITECTURE.md     ← NEW: Server architecture documentation
├── README.md           ← This file
└── data_cache/         ← Auto-created (downloaded data)
```


---

## How to Run

### Step 1 — Install Python (3.9+)
Download from https://python.org

### Step 2 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 3a — Run Original (Single Process)
All logic runs in one Streamlit application:

```bash
streamlit run app.py
```

Opens at: `http://localhost:8501`

---

### Step 3b — Run with Server Architecture (Recommended)

This separates frontend and backend, enabling scalability and API reuse.

**Option A: Automatic (using startup script)**
```bash
python start_app.py
```

**Option B: Manual (two terminals)**

Terminal 1 - Start backend:
```bash
uvicorn server:app --reload --port 8000
```

Terminal 2 - Start frontend:
```bash
streamlit run app_client.py
```

Access:
- Frontend: `http://localhost:8501`
- Backend: `http://localhost:8000`
- API Docs: `http://localhost:8000/docs`

---

## Which Version to Use?

| Feature | `app.py` | `app_client.py` + `server.py` |
|---------|----------|------------------------------|
| Single Command | ✅ | ❌ |
| API Access | ❌ | ✅ |
| Multiple Users | ❌ | ✅ |
| Horizontal Scaling | ❌ | ✅ |
| Deployment Flexibility | ❌ | ✅ |
| Simpler Setup | ✅ | ❌ |
| **AI Optimization** | ❌ | ✅ |

**Start with `app.py` for testing. Use `server.py + app_client.py` for production!**

---

## Using the REST API (Server Version)

When using the server architecture, you can call the API directly from any language:

```python
import requests

# Run a backtest
response = requests.post('http://localhost:8000/backtest', json={
    'ticker': 'AAPL',
    'strategy': 'MA Crossover 50/200',
    'start_date': '2020-01-01',
    'end_date': '2024-12-31',
    'initial_capital': 100_000
})

result = response.json()
print(f"Total Return: {result['total_return_pct']:.2f}%")
```

See `ARCHITECTURE.md` for full API documentation and deployment guides.

---

## Strategies Implemented
| Strategy            | Logic                                           |
|---------------------|-------------------------------------------------|
| MA Crossover 50/200 | Buy when SMA50 > SMA200 (Golden Cross)          |
| RSI (30/70)         | Buy when RSI < 30, Sell when RSI > 70           |
| MACD Crossover      | Buy when MACD line crosses above Signal line    |
| Bollinger Bands     | Buy at lower band, Sell at upper band           |

---

## Metrics Calculated
- Total Return (%)
- CAGR — Compound Annual Growth Rate
- Sharpe Ratio (risk-adjusted return)
- Sortino Ratio (downside-risk adjusted)
- Maximum Drawdown (worst loss)
- Win Rate, Profit Factor
- Full Trade Log

---

## Stock Symbols Reference
| Exchange | Examples                                   |
|----------|--------------------------------------------|
| US       | AAPL, MSFT, TSLA, GOOGL, AMZN             |
| India    | RELIANCE.NS, TCS.NS, INFY.NS, HDFCBANK.NS |

---

## Research Paper Angle
Title Suggestion:
"Comparative Analysis of Technical Indicator-Based Trading Strategies:
A Backtesting Framework with Risk-Adjusted Performance Evaluation"

Journals to target:
- IRJET (free, fast review)
- IJARCCE
- arXiv.org (free preprint)

---

## Possible Enhancements
- Machine Learning-based strategy (LSTM, Random Forest)
- Multi-stock portfolio backtesting
- Parameter optimization (Grid Search)
- Monte Carlo simulation for strategy robustness
- Options pricing (Black-Scholes model)
- Paper trading mode (live simulation)