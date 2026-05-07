# AlgoTrader Pro - Server-Side Architecture

This document explains the new server-side (client-server) architecture for the AlgoTrader Pro backtesting platform.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                 STREAMLIT CLIENT                        │
│              (app_client.py)                            │
│     User Interface & Visualization Layer                │
│                                                         │
│  • Dashboard                                            │
│  • Strategy Comparison                                  │
│  • Monte Carlo Visualization                           │
│  • Real-time Results Display                           │
└────────────────┬────────────────────────────────────────┘
                 │
              HTTP/REST
         (requests library)
                 │
┌────────────────▼────────────────────────────────────────┐
│          FASTAPI BACKEND SERVER                         │
│            (server.py)                                  │
│     REST API & Business Logic Layer                     │
│                                                         │
│  ├─ Data Fetching (yfinance)                           │
│  ├─ Indicator Calculation                              │
│  ├─ Strategy Execution                                 │
│  ├─ Backtest Simulation                                │
│  ├─ Metrics Calculation                                │
│  └─ Monte Carlo Simulation                             │
└────────────────┬────────────────────────────────────────┘
                 │
          File System Access
                 │
┌────────────────▼────────────────────────────────────────┐
│           DATA & CACHE LAYER                            │
│                                                         │
│  ├─ data_cache/          (CSV files)                    │
│  ├─ backtester.py        (Simulation engine)            │
│  ├─ strategies.py        (Trading strategies)           │
│  ├─ indicators.py        (Technical indicators)         │
│  ├─ metrics.py           (Performance metrics)          │
│  └─ monte_carlo.py       (Simulation logic)             │
└─────────────────────────────────────────────────────────┘
```

## Installation & Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

This installs both original dependencies and new backend requirements:
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `pydantic` - Data validation
- `requests` - HTTP client

### 2. Verify Installation

```bash
# Check FastAPI
python -c "import fastapi; print(f'FastAPI {fastapi.__version__}')"

# Check Uvicorn
python -c "import uvicorn; print(f'Uvicorn {uvicorn.__version__}')"
```

## Running the Application

### Option 1: Traditional (Single Process)

```bash
# Run original app directly (all logic in one process)
streamlit run app.py
```

Opens at: `http://localhost:8501`

---

### Option 2: Client-Server Architecture (Recommended)

**Terminal 1 - Start Backend Server:**

```bash
# Start FastAPI server on port 8000
uvicorn server:app --reload --port 8000

# Or with more workers:
uvicorn server:app --workers 4 --port 8000

# Or without auto-reload (production):
uvicorn server:app --port 8000 --host 0.0.0.0
```

Expected output:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

Server API docs available at: `http://localhost:8000/docs`

---

**Terminal 2 - Start Frontend Client:**

```bash
# Start Streamlit frontend on port 8501
streamlit run app_client.py

# Specify custom port:
streamlit run app_client.py --server.port 8502
```

Opens at: `http://localhost:8501`

---

## Using the API

### Direct REST API Calls

You can use the backend API standalone from any HTTP client.

#### Example 1: Get Available Strategies

```bash
curl http://localhost:8000/strategies
```

Response:
```json
[
  {
    "name": "MA Crossover 50/200",
    "description": "Golden Cross / Death Cross strategy",
    "parameters": {
      "fast_period": {"default": 50, "type": "int"},
      "slow_period": {"default": 200, "type": "int"}
    }
  },
  ...
]
```

#### Example 2: Run a Backtest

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
    "slippage_pct": 0.001
  }'
```

#### Example 3: Run Monte Carlo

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

### Python Example

```python
import requests

# Configure API
API_URL = "http://localhost:8000"

# Run backtest
response = requests.post(
    f"{API_URL}/backtest",
    json={
        "ticker": "AAPL",
        "strategy": "MA Crossover 50/200",
        "start_date": "2020-01-01",
        "end_date": "2024-12-31",
        "initial_capital": 100_000,
        "position_size": 1.0,
        "commission_pct": 0.001,
        "slippage_pct": 0.001,
    }
)

result = response.json()
print(f"Total Return: {result['total_return_pct']:.2f}%")
print(f"Sharpe Ratio: {result['sharpe_ratio']:.2f}")
print(f"Max Drawdown: {result['max_drawdown_pct']:.2f}%")
```

## API Endpoints Reference

### Health & Info

- **GET `/health`** - Server health check
  ```json
  {"status": "healthy", "timestamp": "2026-04-12T..."}
  ```

- **GET `/strategies`** - List available strategies
  ```json
  [{"name": "...", "description": "...", "parameters": {...}}, ...]
  ```

### Backtesting

- **POST `/backtest`** - Run a single backtest
  - Required fields: `ticker`, `strategy`, `start_date`, `end_date`
  - Optional fields: `initial_capital`, `position_size`, `commission_pct`, `slippage_pct`, `strategy_params`
  - Returns: Comprehensive backtest results with metrics

### Analysis

- **POST `/monte-carlo`** - Run Monte Carlo simulation
  - Required fields: `ticker`, `strategy`, `start_date`, `end_date`
  - Optional fields: `n_simulations`, `n_days`
  - Returns: Distribution of outcomes, percentiles

- **POST `/compare`** - Compare all strategies
  - Required fields: `ticker`, `start_date`, `end_date`
  - Returns: Results for all strategies

### Data Management

- **GET `/data-summary?ticker=AAPL`** - Get cached data info
- **POST `/fetch-data`** - Fetch and cache stock data

## Deployment Options

### Local Development

```bash
# Terminal 1
uvicorn server:app --reload --port 8000

# Terminal 2
streamlit run app_client.py
```

### Docker Deployment

Create `Dockerfile`:
```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:
```bash
docker build -t algotrader-server .
docker run -p 8000:8000 algotrader-server
```

### Production Deployment (Linux/Cloud)

```bash
# Install Gunicorn for production ASGI server
pip install gunicorn

# Run with Gunicorn (4 workers, 2 threads each)
gunicorn server:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile - \
  --error-logfile -
```

## Configuration

### Server Configuration

Edit `server.py` to customize:

```python
# CORS origins (allow specific domains)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://myapp.com"],
    ...
)

# Logging level
logging.basicConfig(level=logging.DEBUG)  # For more verbosity
```

### Client Configuration

Edit `app_client.py`:

```python
# Change server URL
API_BASE_URL = "https://api.myserver.com"

# Increase timeout for slow servers
API_TIMEOUT = 600  # 10 minutes
```

## Troubleshooting

### Server Won't Start

```bash
# Check if port 8000 is in use
netstat -an | grep 8000

# Kill process on port 8000 (Linux/Mac)
lsof -i :8000 | grep LISTEN | awk '{print $2}' | xargs kill -9

# Kill process on port 8000 (Windows)
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### Client Can't Connect to Server

```bash
# Check if server is running
curl http://localhost:8000/health

# Check if port 8501 is blocked (client)
streamlit run app_client.py --server.port 8502
```

### Backtest Times Out

The API has a 5-minute timeout by default. For very large date ranges:

1. Increase timeout in `app_client.py`:
   ```python
   API_TIMEOUT = 900  # 15 minutes
   ```

2. Or run backtest on a more powerful machine

### CORS Errors

If you see "CORS" errors in browser console:

```python
# In server.py, modify CORS settings:
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins (dev only)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Performance Tips

1. **Caching**: The server automatically caches downloaded data
   - Cache location: `data_cache/`
   - Delete old files to save space

2. **Worker Processes**: Run with multiple workers for concurrent requests
   ```bash
   uvicorn server:app --workers 4
   ```

3. **Separate Machines**: For heavy backtests, run client and server on different machines
   ```bash
   # Server on machine A
   uvicorn server:app --host 0.0.0.0 --port 8000
   
   # Client on machine B
   # Update API_BASE_URL = "http://<machine-A-IP>:8000"
   streamlit run app_client.py
   ```

## Files Structure

```
algo_backtester/
├── server.py                 # 🚀 NEW - FastAPI backend
├── app_client.py             # 🚀 NEW - Streamlit client (uses server)
├── app.py                    # Original (all-in-one)
│
├── backtester.py             # Core simulation engine
├── strategies.py             # Trading strategies
├── indicators.py             # Technical indicators
├── metrics.py                # Performance metrics
├── data_fetcher.py           # Yahoo Finance integration
├── monte_carlo.py            # Simulation logic
│
├── requirements.txt          # Updated with FastAPI, Uvicorn
├── data_cache/               # Auto-created (downloaded data)
└── ARCHITECTURE.md           # This file
```

## Migration Guide

### From Original to Server Architecture

**Before:**
```bash
streamlit run app.py
```

**After:**
```bash
# Terminal 1
uvicorn server:app --port 8000

# Terminal 2
streamlit run app_client.py
```

All functionality remains the same, but with advantages:
- Better scalability
- Can deploy backend and frontend independently
- API is accessible to other applications
- Easier to add features (new endpoints)

## Next Steps

1. **API Documentation**: Access auto-generated docs
   ```
   http://localhost:8000/docs
   ```

2. **Custom Strategies**: Add new strategies in `strategies.py`, automatically available via API

3. **Database**: Consider adding SQLAlchemy + PostgreSQL for persisting backtest results

4. **Authentication**: Add JWT tokens to `server.py` for production deployment

5. **Rate Limiting**: Use `slowapi` library to prevent abuse

## Support

For issues or questions:
1. Check `ARCHITECTURE.md` (this file)
2. Review `server.py` inline documentation
3. Check API docs at `http://localhost:8000/docs`
4. Run with `--reload` flag for auto-restart on changes
