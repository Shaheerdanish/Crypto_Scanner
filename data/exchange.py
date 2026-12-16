import ccxt
import pandas as pd


def get_exchange() -> ccxt.binanceusdm:
    """Binance USD-M futures public data. No API key needed."""
    return ccxt.binanceusdm(
        {
            "enableRateLimit": True,
            "options": {"defaultType": "future"},
        }
    )


def fetch_ohlcv(symbol: str = "EDEN/USDT", timeframe: str = "15m", limit: int = 300) -> pd.DataFrame:
    """
    Fetch OHLCV candles.
    Symbol format for ccxt futures: EDEN/USDT:USDT
    We accept EDEN/USDT and convert it.
    """
    exchange = get_exchange()

    ccxt_symbol = symbol
    if symbol.endswith("/USDT") and ":USDT" not in symbol:
        ccxt_symbol = f"{symbol}:USDT"

    candles = exchange.fetch_ohlcv(ccxt_symbol, timeframe=timeframe, limit=limit)

    df = pd.DataFrame(
        candles,
        columns=["timestamp", "open", "high", "low", "close", "volume"],
    )
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)

    # Remove last candle if it is still forming.
    # Signal must use closed candle only, no repainting.
    df = df.iloc[:-1].reset_index(drop=True)

    return df


def fetch_funding_and_oi(symbol: str = "EDEN/USDT") -> dict:
    """
    Fetch latest funding rate and open interest.
    Returns zeros if exchange does not provide data.
    """
    exchange = get_exchange()

    ccxt_symbol = symbol
    if symbol.endswith("/USDT") and ":USDT" not in symbol:
        ccxt_symbol = f"{symbol}:USDT"

    funding_rate = 0.0
    open_interest = 0.0

    try:
        funding = exchange.fetch_funding_rate(ccxt_symbol)
        funding_rate = float(funding.get("fundingRate") or 0.0)
    except Exception:
        funding_rate = 0.0

    try:
        oi = exchange.fetch_open_interest(ccxt_symbol)
        open_interest = float(oi.get("openInterestAmount") or oi.get("openInterestValue") or 0.0)
    except Exception:
        open_interest = 0.0

    return {
        "funding_rate": funding_rate,
        "open_interest": open_interest,
    }


def fetch_market_df(symbol: str = "EDEN/USDT", timeframe: str = "15m", limit: int = 300) -> pd.DataFrame:
    """
    Fetch candles and attach latest funding/OI as columns.
    For backtest, use historical funding/OI CSV.
    For live scanner, latest values are attached to all rows as context.
    """
    df = fetch_ohlcv(symbol=symbol, timeframe=timeframe, limit=limit)
    extra = fetch_funding_and_oi(symbol=symbol)

    df["funding_rate"] = extra["funding_rate"]
    df["open_interest"] = extra["open_interest"]
    df["liquidations_1h"] = 0.0

    return df