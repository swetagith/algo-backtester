#!/usr/bin/env bash
# QUICKSTART.md - Get started in 2 minutes!

# 📈 AlgoTrader Pro - Quickstart Guide

## ⚡ 30-Second Setup

### 1. Install Dependencies (1 min)
```bash
pip install -r requirements.txt
```

### 2. Start Application (30 sec)
```bash
python start_app.py
```

### 3. Open Browser (instant)
- Frontend: `http://localhost:8501`
- API Docs: `http://localhost:8000/docs`

## ✅ Done! 

---

## 🎯 First Steps

1. **Wait for startup message:**
   ```
   ✓ Backend Server: http://localhost:8000
   ✓ Frontend Client: http://localhost:8501
   ```

2. **Select a stock ticker:**
   - US: `AAPL`, `MSFT`, `GOOGL`, `AMZN`, `TSLA`
   - India: `RELIANCE.NS`, `INFY.NS`, `TCS.NS`, `HDFCBANK.NS`

3. **Choose a strategy:**
   - MA Crossover 50/200
   - RSI (30/70)
   - MACD Crossover
   - Bollinger Bands

4. **Set date range:**
   - Typically: 2020-01-01 to 2024-12-31
   - Minimum: 200+ days of data

5. **Click "Run Backtest"**

6. **View results:**
   - Performance metrics
   - Trade log
   - Charts & analysis

---

## 🔍 What You'll See

### Dashboard Page
- **Performance Metrics:**
  - Total Return % 
  - CAGR (Annual growth)
  - Sharpe Ratio (Risk-adjusted return)
  - Max Drawdown (Worst loss)
  - Win Rate
  - Final Portfolio Value

- **Price Chart:**
  - Candlestick prices
  - Moving averages
  - Buy/sell signals

- **Trade Log:**
  - All buy/sell transactions
  - Entry/exit prices
  - P&L for each trade

### Compare Strategies Page
- Run all 4 strategies on same stock
- Compare returns, risk metrics
- Rankings by performance

### Monte Carlo Page
- Project future portfolio paths
- Risk probability analysis
- Best/worst case scenarios

---

## 📱 Try These Examples

### Example 1: US Tech Stock
```
Ticker: AAPL
Strategy: MA Crossover 50/200
Dates: 2020-01-01 to 2024-12-31
Capital: $100,000
```

### Example 2: Indian Stock
```
Ticker: RELIANCE.NS
Strategy: RSI (30/70)
Dates: 2020-01-01 to 2024-12-31
Capital: ₹50,00,000 (~$60k)
```

### Example 3: Compare All
```
Ticker: MSFT
Strategy: <doesn't matter for Compare>
Click: "📊 Compare All Strategies"
```

---

## 🛠️ Troubleshooting (1 min)

### Problem: "Server Offline" message
**Solution:**
```bash
# Restart the application
python start_app.py

# Or manually start server
uvicorn server:app --port 8000
```

### Problem: Port 8000 already in use
**Solution:**
```bash
# Use different port
uvicorn server:app --port 9000
```

### Problem: "No data found"
**Solution:**
- Check ticker spelling (case-insensitive OK)
- Verify date range exists
- Try a different stock

### Problem: Backtest runs slow
**Solution:**
- Reduce date range
- Server runs in background (be patient)
- Check internet connection

---

## 💡 Tips & Tricks

### 1. Currency Conversion
- Select currency in sidebar (USD/INR)
- Automatic conversion applied

### 2. Advanced Settings
- Click "Advanced Options"
- Adjust commission, slippage, position size
- Everything optional (defaults are realistic)

### 3. Re-run Tests
- Change parameters, click button again
- No need to restart app
- Results update instantly

### 4. Export Data
- Right-click on trade log
- Copy to clipboard
- Paste to Excel/Sheets

### 5. API Access
- Open: http://localhost:8000/docs
- Try API calls directly
- Build your own tools

---

## 📚 Learn More

After getting comfortable:

1. **Read ARCHITECTURE.md**
   - Full technical details
   - Deployment options
   - Production setup

2. **Read API_REFERENCE.md**
   - All API endpoints
   - Code examples
   - Python + JavaScript samples

3. **Review Source Code**
   - `server.py` - Backend logic
   - `app_client.py` - Frontend code
   - Inline comments explain everything

4. **Explore strategies.py**
   - How strategies work
   - Add your own

---

## 🎓 What This Teaches You

- ✓ How to build web APIs (FastAPI)
- ✓ How to build dashboards (Streamlit)
- ✓ Client-server architecture
- ✓ Trading strategy backtesting
- ✓ Financial metrics calculation
- ✓ Monte Carlo simulation
- ✓ Data validation & error handling
- ✓ REST API best practices

Perfect for your portfolio!

---

## 🚀 Next Level

### Try the API Directly
```bash
# Get available strategies
curl http://localhost:8000/strategies | jq '.[] | .name'

# Run backtest
curl -X POST http://localhost:8000/backtest \
  -H "Content-Type: application/json" \
  -d '{
    "ticker": "AAPL",
    "strategy": "MA Crossover 50/200",
    "start_date": "2020-01-01",
    "end_date": "2024-12-31",
    "initial_capital": 100000
  }' | jq '.total_return_pct'
```

### Build a Bot
Create your own trading bot using the API:
```python
import requests

def backtest_stock(ticker, strategy):
    response = requests.post(
        'http://localhost:8000/backtest',
        json={
            'ticker': ticker,
            'strategy': strategy,
            'start_date': '2020-01-01',
            'end_date': '2024-12-31',
            'initial_capital': 100000
        }
    )
    return response.json()

# Test multiple stocks
for ticker in ['AAPL', 'MSFT', 'GOOGL']:
    result = backtest_stock(ticker, 'MA Crossover 50/200')
    print(f"{ticker}: {result['total_return_pct']:.1f}%")
```

---

## 🆘 Need Help?

1. **Check app logs:**
   - Tab at bottom of Streamlit

2. **Check server logs:**
   - Terminal where you ran `python start_app.py`

3. **API documentation:**
   - Visit http://localhost:8000/docs
   - Readable, interactive documentation

4. **Code documentation:**
   - Read `server.py` comments
   - Read `app_client.py` comments

5. **Architecture guide:**
   - Open `ARCHITECTURE.md`
   - Comprehensive troubleshooting section

---

## ⏱️ Time to Success

| Task | Time | Notes |
|------|------|-------|
| Install | 1 min | One command |
| Start | 30 sec | Automatic startup |
| First backtest | 2 min | Data fetch + analysis |
| Explore dashboard | 5 min | Play with settings |
| Learn API | 10 min | Read ARCHITECTURE.md |
| **Total** | **~20 min** | **Ready to use!** |

---

## 🎉 You're All Set!

### Quick checklist:
- [x] Installed Python 3.9+
- [x] Ran `pip install -r requirements.txt`
- [x] Ran `python start_app.py`
- [x] Opened http://localhost:8501
- [x] Ran first backtest
- [x] Explored dashboard
- [ ] Ready to deploy? → See ARCHITECTURE.md

---

## 📞 Still Need Help?

**Check these in order:**
1. This file (QUICKSTART.md) ← You are here
2. COMPLETION_REPORT.md (overview)
3. ARCHITECTURE.md (detailed guide)
4. API_REFERENCE.md (API docs)
5. Source code comments (inline docs)

---

**Enjoy your algorithmic trading backtester!** 🚀📈

Next: Open `http://localhost:8501` and start analyzing trading strategies!
