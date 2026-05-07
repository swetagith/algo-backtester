""" trading strategies for backtesting."""
import pandas as pd
import numpy as np


#strategy 1:moving average crossover
def strategy_ma_crossover(df: pd.DataFrame, fast_period: int = 50, slow_period: int = 200) -> pd.DataFrame:
    """moving average crossover strategy."""
    df = df.copy()

    fast_col = f"SMA_{fast_period}"
    slow_col = f"SMA_{slow_period}"

    # Add SMAs if not already present
    if fast_col not in df.columns:
        df[fast_col] = df["Close"].rolling(window=fast_period).mean()
    if slow_col not in df.columns:
        df[slow_col] = df["Close"].rolling(window=slow_period).mean()

    # Position: 1 when fast > slow (uptrend), 0 otherwise
    df["Position"] = (df[fast_col] > df[slow_col]).astype(int)

    # Signal: difference between consecutive positions
    # +1 = just entered uptrend (BUY), -1 = just exited uptrend (SELL)
    df["Signal"] = df["Position"].diff().fillna(0)

    return df


#strategy 2:RSI 
def strategy_rsi(df: pd.DataFrame, oversold: int = 30, overbought: int = 70) -> pd.DataFrame:
    """ RSI strategy"""
    df = df.copy()

    if "RSI" not in df.columns:
        delta    = df["Close"].diff()
        gain     = delta.clip(lower=0)
        loss     = (-delta).clip(lower=0)
        avg_gain = gain.ewm(com=13, min_periods=14).mean()
        avg_loss = loss.ewm(com=13, min_periods=14).mean()
        rs       = avg_gain / avg_loss
        df["RSI"] = 100 - (100 / (1 + rs))

    df["Signal"] = 0

    # BUY signal: RSI crosses up through oversold level
    buy_signal  = (df["RSI"] < oversold)  & (df["RSI"].shift(1) >= oversold)

    # SELL signal: RSI crosses up through overbought level
    sell_signal = (df["RSI"] > overbought) & (df["RSI"].shift(1) <= overbought)

    df.loc[buy_signal,  "Signal"] = 1
    df.loc[sell_signal, "Signal"] = -1

    return df

#MCD crossover strategy
def strategy_macd(df: pd.DataFrame) -> pd.DataFrame:
    """ MACD crossover strategy."""
    df = df.copy()

    # Calculate MACD if not present
    if "MACD" not in df.columns:
        ema_12            = df["Close"].ewm(span=12, adjust=False).mean()
        ema_26            = df["Close"].ewm(span=26, adjust=False).mean()
        df["MACD"]        = ema_12 - ema_26
        df["MACD_Signal"] = df["MACD"].ewm(span=9, adjust=False).mean()

    df["Signal"] = 0

    # BUY:  MACD crosses above Signal line
    buy_signal  = (df["MACD"] > df["MACD_Signal"]) & (df["MACD"].shift(1) <= df["MACD_Signal"].shift(1))

    # SELL: MACD crosses below Signal line
    sell_signal = (df["MACD"] < df["MACD_Signal"]) & (df["MACD"].shift(1) >= df["MACD_Signal"].shift(1))

    df.loc[buy_signal,  "Signal"] = 1
    df.loc[sell_signal, "Signal"] = -1

    return df

#strategy 4:bollinger bands
def strategy_bollinger(df: pd.DataFrame) -> pd.DataFrame:
    """bollinger bands strategy."""
    df = df.copy()

    if "BB_Upper" not in df.columns:
        sma             = df["Close"].rolling(window=20).mean()
        std             = df["Close"].rolling(window=20).std()
        df["BB_Upper"]  = sma + (2 * std)
        df["BB_Lower"]  = sma - (2 * std)
        df["BB_Middle"] = sma

    df["Signal"] = 0

    # BUY: price crosses below lower band
    buy_signal  = (df["Close"] < df["BB_Lower"])  & (df["Close"].shift(1) >= df["BB_Lower"].shift(1))

    # SELL: price crosses above upper band
    sell_signal = (df["Close"] > df["BB_Upper"])  & (df["Close"].shift(1) <= df["BB_Upper"].shift(1))

    df.loc[buy_signal,  "Signal"] = 1
    df.loc[sell_signal, "Signal"] = -1

    return df

#strategy registry for easy acess and iteration
STRATEGIES = {
    "MA Crossover (50/200)":   strategy_ma_crossover,
    "RSI (30/70)":             strategy_rsi,
    "MACD Crossover":          strategy_macd,
    "Bollinger Bands":         strategy_bollinger,
}


#quick test
if __name__ == "__main__":
    from data_fetcher import fetch_stock_data

    df = fetch_stock_data("AAPL", "2020-01-01", "2023-12-31")
    df = strategy_ma_crossover(df)

    trades = df[df["Signal"] != 0][["Close", "Signal"]]
    print(f"Total signals generated: {len(trades)}")
    print(trades.head(10))