"""Technical indicators for stock analysis and trading strategies."""

import pandas as pd
import numpy as np


#SMA
def add_sma(df: pd.DataFrame, period: int, column: str = "Close") -> pd.DataFrame:
    """ SMA=Simple moving average is the unwighted average of the last N closing prices.It smooths ot prices and helps indentify trends."""
    df[f"SMA_{period}"] = df[column].rolling(window=period).mean()
    return df


#EMA
def add_ema(df: pd.DataFrame, period: int, column: str = "Close") -> pd.DataFrame:
    """
    EMA gives MORE weight to recent prices (unlike SMA which treats all equally).
    Reacts faster to price changes — preferred by active traders.
    """
    df[f"EMA_{period}"] = df[column].ewm(span=period, adjust=False).mean()
    return df


#RSI 
def add_rsi(df: pd.DataFrame, period: int = 14, column: str = "Close") -> pd.DataFrame:
    """
    RSI measures the speed and magnitude of price changes.
    Range: 0 to 100.

    RSI < 30 → Oversold  → Potential BUY opportunity
    RSI > 70 → Overbought → Potential SELL opportunity
    RSI = 50 → Neutral

    Formula:
        RS  = Average Gain over N days / Average Loss over N days
        RSI = 100 - (100 / (1 + RS))
    """
    delta = df[column].diff()                    # Daily price change

    gain = delta.clip(lower=0)                   # Keep only positive changes (gains)
    loss = (-delta).clip(lower=0)                # Keep only negative changes (losses, made positive)

    # Use exponential moving average for smoother results
    avg_gain = gain.ewm(com=period - 1, min_periods=period).mean()
    avg_loss = loss.ewm(com=period - 1, min_periods=period).mean()

    rs = avg_gain / avg_loss                     # Relative Strength
    df["RSI"] = 100 - (100 / (1 + rs))
    return df


#MACD-Moving average convergence divergences is a momentum indicator that shows the relationship between two moving averages of a stock price.
def add_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9, column: str = "Close") -> pd.DataFrame:
    """
    MACD = Difference between Fast EMA and Slow EMA.
    Used to identify trend direction and momentum.

    Components:
        MACD Line   = EMA(12) - EMA(26)        ← fast momentum
        Signal Line = EMA(9) of MACD Line      ← slower smoothing
        Histogram   = MACD Line - Signal Line  ← shows divergence

    BUY  signal: MACD line crosses ABOVE Signal line
    SELL signal: MACD line crosses BELOW Signal line
    """
    ema_fast   = df[column].ewm(span=fast,   adjust=False).mean()
    ema_slow   = df[column].ewm(span=slow,   adjust=False).mean()

    df["MACD"]        = ema_fast - ema_slow
    df["MACD_Signal"] = df["MACD"].ewm(span=signal, adjust=False).mean()
    df["MACD_Hist"]   = df["MACD"] - df["MACD_Signal"]
    return df


#bollinger bands-volatility indicator used for mean reversion strategies and volatility breakouts
def add_bollinger_bands(df: pd.DataFrame, period: int = 20, std_dev: float = 2.0, column: str = "Close") -> pd.DataFrame:
    """
    Bollinger Bands = Moving Average ± (N * Standard Deviation)

    The bands expand when volatility is HIGH and contract when LOW.

    Upper Band = SMA(20) + 2 * StdDev
    Lower Band = SMA(20) - 2 * StdDev

    Strategy:
        Price touches LOWER band → potential BUY (oversold)
        Price touches UPPER band → potential SELL (overbought)
        Squeeze (bands very close) → big move incoming
    """
    sma             = df[column].rolling(window=period).mean()
    std             = df[column].rolling(window=period).std()

    df["BB_Middle"] = sma
    df["BB_Upper"]  = sma + (std_dev * std)
    df["BB_Lower"]  = sma - (std_dev * std)
    df["BB_Width"]  = (df["BB_Upper"] - df["BB_Lower"]) / df["BB_Middle"]
    return df


#average true range-volatility measure used for position sizing and stop=loss placement
def add_atr(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """
    ATR measures volatility — how much a stock moves on average per day.
    Used for position sizing and stop-loss placement.

    True Range = max of:
        1. High - Low                    (today's range)
        2. |High - Previous Close|       (gap up)
        3. |Low  - Previous Close|       (gap down)
    """
    high_low   = df["High"] - df["Low"]
    high_close = (df["High"] - df["Close"].shift()).abs()
    low_close  = (df["Low"]  - df["Close"].shift()).abs()

    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df["ATR"]  = true_range.ewm(span=period, adjust=False).mean()
    return df


#add all indicators in one call
def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Adds all indicators to the DataFrame in one call."""
    df = add_sma(df, 20)
    df = add_sma(df, 50)
    df = add_sma(df, 200)
    df = add_ema(df, 12)
    df = add_ema(df, 26)
    df = add_rsi(df, 14)
    df = add_macd(df)
    df = add_bollinger_bands(df)
    df = add_atr(df)
    return df


#quick test
if __name__ == "__main__":
    from data_fetcher import fetch_stock_data

    df = fetch_stock_data("AAPL", "2021-01-01", "2023-12-31")
    df = add_all_indicators(df)

    print("Columns after adding indicators:")
    print(df.columns.tolist())
    print("\nLast 3 rows:")
    print(df.tail(3).to_string())