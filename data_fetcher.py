"""data_fetcher.py:Robust data fetching with caching and error handling."""

import yfinance as yf
import pandas as pd
import os
import requests
import time
from datetime import date, datetime, timedelta

CACHE_DIR = "data_cache"

INDIAN_TICKER_ALIASES = {
    "ADANIENT", "ADANIPORTS", "APOLLOHOSP", "ASIANPAINT", "AXISBANK",
    "BAJAJ-AUTO", "BAJFINANCE", "BAJAJFINSV", "BHARTIARTL", "BPCL",
    "BRITANNIA", "CIPLA", "COALINDIA", "DIVISLAB", "DRREDDY",
    "EICHERMOT", "GRASIM", "HCLTECH", "HDFC", "HDFCBANK",
    "HDFCLIFE", "HEROMOTOCO", "HINDALCO", "HINDUNILVR", "ICICIBANK",
    "INDUSINDBK", "INFY", "ITC", "JSWSTEEL", "KOTAKBANK",
    "LT", "M&M", "MARUTI", "NESTLEIND", "NTPC",
    "ONGC", "POWERGRID", "RELIANCE", "SBILIFE", "SBIN",
    "SHREECEM", "SUNPHARMA", "TATACONSUM", "TATAMOTORS", "TATASTEEL",
    "TCS", "TECHM", "TITAN", "ULTRACEMCO", "UPL",
    "WIPRO",
}


def normalize_ticker(ticker: str) -> str:
    """Return the Yahoo Finance symbol used by the app."""
    symbol = ticker.upper().strip()
    if "." not in symbol and symbol in INDIAN_TICKER_ALIASES:
        return f"{symbol}.NS"
    return symbol


def _ticker_candidates(ticker: str) -> list[str]:
    """Return Yahoo-compatible symbols to try, in preferred order."""
    symbol = normalize_ticker(ticker)
    candidates = [symbol]

    if symbol.endswith(".NS"):
        candidates.append(symbol.replace(".NS", ".BO"))
    elif symbol.endswith(".BO"):
        candidates.append(symbol.replace(".BO", ".NS"))
    elif "." not in symbol:
        candidates.extend([f"{symbol}.NS", f"{symbol}.BO"])

    seen = set()
    return [candidate for candidate in candidates if not (candidate in seen or seen.add(candidate))]


def _safe_end_date(end_date: str) -> str:
    """ensures end date is not in the future to avoid yfinance issues."""
    today     = date.today()
    safe_end  = today - timedelta(days=2)
    given_end = pd.to_datetime(end_date).date()
    if given_end >= today:
        print(f"[Warning] End date {end_date} is too recent. Using {safe_end} instead.")
        return str(safe_end)
    return end_date


def _flatten_columns(raw: pd.DataFrame) -> pd.DataFrame:
    """flattens multiindex columns if present(common with yfinance downloads)."""
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    return raw


def _force_numeric(df: pd.DataFrame) -> pd.DataFrame:
    """Force all OHLCV columns to numeric dtype."""
    for col in ["Open", "High", "Low", "Close", "Volume"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _clean_cached_data(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize cached CSV data into the same shape as downloaded data."""
    df.index = pd.to_datetime(df.index).normalize()
    df.index.name = "Date"
    df = _force_numeric(df)
    df.dropna(how="all", inplace=True)
    df.ffill(inplace=True)
    df = df[~df.index.duplicated(keep="first")]
    df.sort_index(inplace=True)
    return df


def _load_cache_file(cache_file: str) -> pd.DataFrame:
    df = pd.read_csv(cache_file, index_col=0, parse_dates=True)
    return _clean_cached_data(df)


def _filter_date_range(df: pd.DataFrame, start_date: str, end_date: str) -> pd.DataFrame:
    start = pd.to_datetime(start_date)
    end = pd.to_datetime(end_date)
    return df[(df.index >= start) & (df.index <= end)].copy()


def _load_nearest_cached_data(ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
    """Load any cached data for this ticker that overlaps the requested range."""
    if not os.path.isdir(CACHE_DIR):
        return pd.DataFrame()

    prefix = f"{ticker}_"
    candidates = []
    for filename in os.listdir(CACHE_DIR):
        if not filename.startswith(prefix) or not filename.endswith(".csv"):
            continue

        cache_file = os.path.join(CACHE_DIR, filename)
        try:
            cached = _load_cache_file(cache_file)
        except Exception as e:
            print(f"[Cache] Skipping unreadable cache {filename}: {e}")
            continue

        filtered = _filter_date_range(cached, start_date, end_date)
        if not filtered.empty:
            candidates.append((len(filtered), filtered.index[-1], filename, filtered))

    if not candidates:
        return pd.DataFrame()

    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    _, _, filename, df = candidates[0]
    print(f"[Cache] Using nearest cached data from {filename}...")
    return df


def _download_yahoo_chart(ticker: str, start: str, end: str) -> pd.DataFrame:
    """Download OHLCV data from Yahoo's chart endpoint when yfinance is rate-limited."""
    start_ts = int(pd.Timestamp(start).timestamp())
    end_ts = int((pd.Timestamp(end) + pd.Timedelta(days=1)).timestamp())
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
    params = {
        "period1": start_ts,
        "period2": end_ts,
        "interval": "1d",
        "events": "history",
        "includeAdjustedClose": "true",
    }
    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        response = requests.get(url, params=params, headers=headers, timeout=20)
        response.raise_for_status()
        payload = response.json()
        result = payload.get("chart", {}).get("result") or []
        if not result:
            return pd.DataFrame()

        data = result[0]
        timestamps = data.get("timestamp") or []
        quote = (data.get("indicators", {}).get("quote") or [{}])[0]
        adjclose = (data.get("indicators", {}).get("adjclose") or [{}])[0].get("adjclose")
        if not timestamps or not quote:
            return pd.DataFrame()

        df = pd.DataFrame({
            "Open": quote.get("open"),
            "High": quote.get("high"),
            "Low": quote.get("low"),
            "Close": quote.get("close"),
            "Volume": quote.get("volume"),
        }, index=pd.to_datetime(timestamps, unit="s").tz_localize("UTC").tz_convert(None))

        if adjclose:
            adjusted = pd.Series(adjclose, index=df.index)
            factor = adjusted / df["Close"]
            for col in ["Open", "High", "Low", "Close"]:
                df[col] = df[col] * factor

        df.index.name = "Date"
        df = _clean_cached_data(df)
        return _filter_date_range(df, start, end)
    except Exception as e:
        print(f"[Warning] Yahoo chart failed for {ticker}: {e}")
        return pd.DataFrame()


def _download_with_retry(ticker: str, start: str, end: str, retries: int = 3) -> pd.DataFrame:
    """attempts to download data with multiple strategies to bypass common yfinance issues."""
    ticker = normalize_ticker(ticker)
    end = _safe_end_date(end)

    # Strategy 1: Normal download with retries
    for attempt in range(retries):
        try:
            print(f"[Download] Attempt {attempt+1}: {ticker} ({start} → {end})")
            raw = yf.download(
                ticker,
                start       = start,
                end         = end,
                progress    = False,
                auto_adjust = True,
            )
            if not raw.empty:
                return raw
        except Exception as e:
            print(f"[Warning] Attempt {attempt+1} failed: {e}")
        time.sleep(2)

     #stategy2:try longer period to bypass yfinance limits
    print(f"[Retry] Trying period='5y' for {ticker}...")
    try:
        raw = yf.download(ticker, period="5y", progress=False, auto_adjust=True)
        if not raw.empty:
            raw = raw[raw.index >= pd.to_datetime(start)]
            raw = raw[raw.index <= pd.to_datetime(end)]
            if not raw.empty:
                return raw
    except Exception as e:
        print(f"[Warning] period=5y failed: {e}")

    time.sleep(2)

    #strategy3:try max period to bypass yfinance limits
    print(f"[Retry] Trying period='max' for {ticker}...")
    try:
        raw = yf.download(ticker, period="max", progress=False, auto_adjust=True)
        if not raw.empty:
            raw = raw[raw.index >= pd.to_datetime(start)]
            raw = raw[raw.index <= pd.to_datetime(end)]
            if not raw.empty:
                return raw
    except Exception as e:
        print(f"[Warning] period=max failed: {e}")

    time.sleep(2)

    #strategy 4:try NS. and BO. suffixes for indian stocks

    if ".NS" not in ticker and ".BO" not in ticker:
        alt_ticker = ticker + ".NS"
        print(f"[Retry] Trying {alt_ticker} (NSE format)...")
        try:
            raw = yf.download(alt_ticker, start=start, end=end,
                              progress=False, auto_adjust=True)
            if not raw.empty:
                return raw
        except Exception as e:
            print(f"[Warning] {alt_ticker} failed: {e}")

    # Strategy 5: Try .BO (BSE) for Indian stocks
    if ".BO" not in ticker:
        alt_ticker = ticker.replace(".NS", ".BO") if ".NS" in ticker else ticker + ".BO"
        print(f"[Retry] Trying {alt_ticker} (BSE format)...")
        try:
            raw = yf.download(alt_ticker, start=start, end=end,
                              progress=False, auto_adjust=True)
            if not raw.empty:
                return raw
        except Exception as e:
            print(f"[Warning] {alt_ticker} failed: {e}")

    return pd.DataFrame()


def _download_with_retry(ticker: str, start: str, end: str, retries: int = 3) -> pd.DataFrame:
    """Download data with yfinance plus a direct Yahoo chart fallback."""
    ticker = normalize_ticker(ticker)
    end = _safe_end_date(end)
    candidates = _ticker_candidates(ticker)

    for candidate in candidates:
        print(f"[Download] Trying Yahoo chart API for {candidate}...")
        raw = _download_yahoo_chart(candidate, start, end)
        if not raw.empty:
            return raw

    for attempt in range(retries):
        try:
            print(f"[Download] Attempt {attempt + 1}: {ticker} ({start} to {end})")
            raw = yf.download(
                ticker,
                start=start,
                end=end,
                progress=False,
                auto_adjust=True,
                threads=False,
            )
            if not raw.empty:
                return raw
        except Exception as e:
            print(f"[Warning] Attempt {attempt + 1} failed: {e}")
        time.sleep(2)

    for period in ["5y", "max"]:
        print(f"[Retry] Trying period='{period}' for {ticker}...")
        try:
            raw = yf.download(ticker, period=period, progress=False, auto_adjust=True, threads=False)
            if not raw.empty:
                raw = raw[raw.index >= pd.to_datetime(start)]
                raw = raw[raw.index <= pd.to_datetime(end)]
                if not raw.empty:
                    return raw
        except Exception as e:
            print(f"[Warning] period={period} failed: {e}")
        time.sleep(2)

    for alt_ticker in candidates[1:]:
        print(f"[Retry] Trying {alt_ticker}...")
        try:
            raw = yf.download(
                alt_ticker,
                start=start,
                end=end,
                progress=False,
                auto_adjust=True,
                threads=False,
            )
            if not raw.empty:
                return raw
        except Exception as e:
            print(f"[Warning] {alt_ticker} failed: {e}")

    return pd.DataFrame()


def fetch_stock_data(
    ticker:     str,
    start_date: str,
    end_date:   str,
    use_cache:  bool = True,
) -> pd.DataFrame:
    
    """fetches historical stock data with caching and robust error handling."""
    original_ticker = ticker
    ticker = normalize_ticker(ticker)
    os.makedirs(CACHE_DIR, exist_ok=True)

    # Fix end date before building cache filename
    end_date   = _safe_end_date(end_date)
    cache_file = os.path.join(CACHE_DIR, f"{ticker}_{start_date}_{end_date}.csv")

    # ── Load from cache ────────────────────────────────────────────────────
    if use_cache and os.path.exists(cache_file):
        print(f"[Cache] Loading {ticker} from local file...")
        try:
            df = _load_cache_file(cache_file)
            if not df.empty:
                return df
        except Exception:
            print(f"[Cache] Corrupt cache, re-downloading...")
            os.remove(cache_file)

    if use_cache:
        df = _load_nearest_cached_data(ticker, start_date, end_date)
        if not df.empty:
            return df

    # Download fresh data 
    raw = _download_with_retry(ticker, start_date, end_date)

    if raw.empty:
        if use_cache:
            df = _load_nearest_cached_data(ticker, start_date, end_date)
            if not df.empty:
                return df

        raise ValueError(
            f"No data found for '{original_ticker}'"
            f"{f' (tried {ticker})' if ticker != original_ticker else ''}.\n"
            f"Possible reasons:\n"
            f"1. Wrong ticker symbol — check on finance.yahoo.com\n"
            f"2. Yahoo Finance rate limit — wait 10 minutes and try again\n"
            f"3. Date range has no trading data\n"
            f"For Indian stocks use: RELIANCE.NS, TCS.NS, INFY.NS, HDFCBANK.NS"
        )

    # Fix MultiIndex columns 
    raw = _flatten_columns(raw)

    # Force numeric types 
    raw = _force_numeric(raw)

    # Keep only OHLCV 
    available = [c for c in ["Open", "High", "Low", "Close", "Volume"]
                 if c in raw.columns]
    df = raw[available].copy()

    # Clean 
    df.dropna(how="all", inplace=True)
    df.ffill(inplace=True)
    df = df[~df.index.duplicated(keep="first")]
    df.sort_index(inplace=True)

    # Final check
    if df.empty:
        raise ValueError(
            f"Downloaded data for '{ticker}' is empty after cleaning. "
            f"Try a different date range."
        )

    # Save to cache 
    if use_cache:
        df.to_csv(cache_file)
        print(f"[Cache] Saved to {cache_file}")

    print(f"[Done] {len(df)} trading days loaded for {ticker}")
    return df


def get_data_summary(df: pd.DataFrame, ticker: str) -> dict:
    """Returns a quick summary of the downloaded data."""
    return {
        "ticker":         ticker,
        "start":          str(df.index[0].date()),
        "end":            str(df.index[-1].date()),
        "total_days":     len(df),
        "starting_price": round(float(df["Close"].iloc[0]), 2),
        "ending_price":   round(float(df["Close"].iloc[-1]), 2),
        "total_return_%": round(
            (float(df["Close"].iloc[-1]) / float(df["Close"].iloc[0]) - 1) * 100, 2
        ),
    }


if __name__ == "__main__":
    # Test US stock
    print("=== Testing AAPL ===")
    df = fetch_stock_data("AAPL", "2020-01-01", "2024-12-31")
    print(df.tail())
    print(get_data_summary(df, "AAPL"))

    # Test Indian stock
    print("\n=== Testing RELIANCE.NS ===")
    df2 = fetch_stock_data("RELIANCE.NS", "2020-01-01", "2024-12-31")
    print(df2.tail())
    print(get_data_summary(df2, "RELIANCE.NS"))
