# API Quick Reference

## Server Status

```bash
curl http://localhost:8000/health
```

Response:
```json
{"status": "healthy", "timestamp": "2026-04-12T..."}
```

---

## Get Available Strategies

```bash
curl http://localhost:8000/strategies
```

Response:
```json
[
  {
    "name": "MA Crossover 50/200",
    "description": "Buy when SMA50 > SMA200",
    "parameters": {
      "fast_period": {"default": 50, "type": "int"},
      "slow_period": {"default": 200, "type": "int"}
    }
  },
  {...}
]
```

---

## Run a Backtest

```bash
curl -X POST http://localhost:8000/backtest \
  -H "Content-Type: application/json" \
  -d '{
    "ticker": "AAPL",
    "strategy": "MA Crossover 50/200",
    "start_date": "2020-01-01",
    "end_date": "2024-12-31",
    "initial_capital": 100000,
    "position_size": 1.0,
    "commission_pct": 0.001,
    "slippage_pct": 0.001,
    "strategy_params": null
  }'
```

Response:
```json
{
  "ticker": "AAPL",
  "strategy": "MA Crossover 50/200",
  "initial_capital": 100000,
  "final_value": 245000.50,
  "total_return_pct": 145.00,
  "cagr_pct": 22.50,
  "sharpe_ratio": 1.85,
  "sortino_ratio": 2.15,
  "max_drawdown_pct": -35.20,
  "win_rate_pct": 62.5,
  "total_trades": 24,
  "num_winning_trades": 15,
  "num_losing_trades": 9,
  "metrics": {...},
  "trade_log": [...]
}
```

---

## Query Parameters

### Backtest Request

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `ticker` | string | required | Stock symbol (AAPL, INFY.NS, etc.) |
| `strategy` | string | required | Strategy name |
| `start_date` | string | required | YYYY-MM-DD format |
| `end_date` | string | required | YYYY-MM-DD format |
| `initial_capital` | float | 100000 | Starting capital in USD |
| `position_size` | float | 1.0 | Fraction of capital per trade (0.0-1.0) |
| `commission_pct` | float | 0.001 | Commission as decimal (0.001 = 0.1%) |
| `slippage_pct` | float | 0.001 | Slippage as decimal |
| `strategy_params` | object | null | Strategy-specific parameters |

---

## Run Monte Carlo Simulation

```bash
curl -X POST http://localhost:8000/monte-carlo \
  -H "Content-Type: application/json" \
  -d '{
    "ticker": "AAPL",
    "strategy": "MA Crossover 50/200",
    "start_date": "2020-01-01",
    "end_date": "2024-12-31",
    "initial_capital": 100000,
    "n_simulations": 500,
    "n_days": 252,
    "position_size": 1.0
  }'
```

Response:
```json
{
  "simulations": [[... arrays of simulated paths ...]],
  "final_values": [... final values from each simulation ...],
  "percentile_5": 150000.00,
  "percentile_25": 180000.00,
  "percentile_50": 245000.00,
  "percentile_75": 310000.00,
  "percentile_95": 420000.00,
  "mean": 255000.00,
  "std": 85000.00,
  "prob_profit": 78.5,
  "prob_loss_20": 15.2,
  "last_value": 245000.00,
  "n_simulations": 500,
  "n_days": 252
}
```

---

## Compare All Strategies

```bash
curl -X POST http://localhost:8000/compare \
  -H "Content-Type: application/json" \
  -d '{
    "ticker": "AAPL",
    "start_date": "2020-01-01",
    "end_date": "2024-12-31",
    "initial_capital": 100000
  }'
```

Response:
```json
{
  "ticker": "AAPL",
  "results": [
    {
      "strategy": "MA Crossover 50/200",
      "final_value": 245000.50,
      "total_return_pct": 145.00,
      "sharpe_ratio": 1.85,
      "max_drawdown_pct": -35.20,
      "total_trades": 24
    },
    {...}
  ]
}
```

---

## Get Data Summary

```bash
curl "http://localhost:8000/data-summary?ticker=AAPL"
```

Response:
```json
{
  "ticker": "AAPL",
  "rows": 1000,
  "start_date": "2020-01-01",
  "end_date": "2024-12-31",
  "status": "cached"
}
```

---

## Fetch and Cache Data

```bash
curl -X POST "http://localhost:8000/fetch-data?ticker=AAPL&start_date=2020-01-01&end_date=2024-12-31"
```

Response:
```json
{
  "ticker": "AAPL",
  "rows": 1000,
  "start_date": "2020-01-01",
  "end_date": "2024-12-31",
  "status": "success"
}
```

---

## Python Examples

### Basic Backtest

```python
import requests

API_URL = "http://localhost:8000"

response = requests.post(
    f"{API_URL}/backtest",
    json={
        "ticker": "AAPL",
        "strategy": "MA Crossover 50/200",
        "start_date": "2020-01-01",
        "end_date": "2024-12-31",
        "initial_capital": 100000,
    }
)

result = response.json()
print(f"Return: {result['total_return_pct']:.2f}%")
print(f"Sharpe: {result['sharpe_ratio']:.2f}")
```

### Multiple Stocks

```python
stocks = ["AAPL", "MSFT", "GOOGL"]
results = {}

for ticker in stocks:
    response = requests.post(
        f"{API_URL}/backtest",
        json={
            "ticker": ticker,
            "strategy": "MA Crossover 50/200",
            "start_date": "2020-01-01",
            "end_date": "2024-12-31",
            "initial_capital": 100000,
        }
    )
    results[ticker] = response.json()

# Analyze results
for ticker, data in results.items():
    print(f"{ticker}: {data['total_return_pct']:.2f}%")
```

### Compare Strategies

```python
response = requests.post(
    f"{API_URL}/compare",
    json={
        "ticker": "AAPL",
        "start_date": "2020-01-01",
        "end_date": "2024-12-31",
        "initial_capital": 100000,
    }
)

results = response.json()

# Find best strategy
best = max(results['results'], 
           key=lambda x: x['sharpe_ratio'])
print(f"Best strategy: {best['strategy']}")
print(f"Sharpe Ratio: {best['sharpe_ratio']:.2f}")
```

### Monte Carlo with Analysis

```python
response = requests.post(
    f"{API_URL}/monte-carlo",
    json={
        "ticker": "AAPL",
        "strategy": "MA Crossover 50/200",
        "start_date": "2020-01-01",
        "end_date": "2024-12-31",
        "initial_capital": 100000,
        "n_simulations": 1000,
        "n_days": 252,
    }
)

mc = response.json()

print(f"Current Value: ${mc['last_value']:,.0f}")
print(f"Median Outcome: ${mc['percentile_50']:,.0f}")
print(f"Worst Case (5th): ${mc['percentile_5']:,.0f}")
print(f"Best Case (95th): ${mc['percentile_95']:,.0f}")
print(f"Probability of Profit: {mc['prob_profit']:.1f}%")
```

---

## JavaScript Examples

### Fetch Strategies

```javascript
fetch('http://localhost:8000/strategies')
  .then(r => r.json())
  .then(strategies => {
    console.log('Available strategies:', 
                strategies.map(s => s.name));
  });
```

### Run Backtest

```javascript
const backtest = async () => {
  const response = await fetch(
    'http://localhost:8000/backtest',
    {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        ticker: 'AAPL',
        strategy: 'MA Crossover 50/200',
        start_date: '2020-01-01',
        end_date: '2024-12-31',
        initial_capital: 100000
      })
    }
  );
  
  const result = await response.json();
  console.log(`Return: ${result.total_return_pct.toFixed(2)}%`);
  console.log(`Sharpe: ${result.sharpe_ratio.toFixed(2)}`);
};

backtest();
```

---

## Error Handling

### Common Errors

| Status | Error | Solution |
|--------|-------|----------|
| 400 | No data fetched | Check ticker symbol and date range |
| 400 | Unknown strategy | List strategies first, use exact name |
| 404 | Not found | Check endpoint path |
| 500 | Internal error | Check server logs |
| Connection refused | Server offline | Start server: `uvicorn server:app --port 8000` |

### Example Error Response

```json
{"detail": "Unknown strategy: Invalid50200"}
```

---

## Testing with cURL

### All Strategies

```bash
curl http://localhost:8000/strategies | jq '.[] | .name'
```

### Specific Backtest

```bash
curl -X POST http://localhost:8000/backtest \
  -H "Content-Type: application/json" \
  -d @backtest_request.json | jq '.total_return_pct'
```

Create `backtest_request.json`:
```json
{
  "ticker": "AAPL",
  "strategy": "MA Crossover 50/200",
  "start_date": "2020-01-01",
  "end_date": "2024-12-31",
  "initial_capital": 100000
}
```

---

## Rate Limits

Currently **no rate limiting** implemented. For production, add:

```python
# In server.py
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.post("/backtest")
@limiter.limit("10/minute")
async def backtest(...):
    ...
```

---

## API Documentation

**Interactive API Docs** (Swagger UI):
```
http://localhost:8000/docs
```

**Alternative Docs** (ReDoc):
```
http://localhost:8000/redoc
```

---

## Version Info

- **FastAPI**: 0.104.1
- **Python**: 3.7+
- **API Style**: RESTful with JSON

---

For full details, see `ARCHITECTURE.md` or `server.py` source code.
