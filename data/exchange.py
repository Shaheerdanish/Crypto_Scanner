import ccxt
import pandas as pd


def _binance():
    return ccxt.binanceusdm(
        {"enableRateLimit": True, "options": {"defaultType": "future"}}
    )


def _okx():
    return ccxt.okx(
        {"enableRateLimit": True, "options": {"defaultType": "swap"}}
    )


def _ccxt_symbol(symbol: str) -> str:
    if symbol.endswith("/USDT") and ":USDT" not in symbol:
        return f"{symbol}:USDT"
    return symbol


def fetch_ohlcv(symbol: str = "EDEN/USDT", timeframe: str = "15m", limit: int = 300) -> pd.DataFrame:
    """
    Binance first (works on your PC in Pakistan).
    GitHub Actions runners are in the US, where Binance returns HTTP 451
    (restricted location), so fall back to OKX public data there.
    """
    ccxt_symbol = _ccxt_symbol(symbol)
    try:
        candles = _binance().fetch_ohlcv(ccxt_symbol, timeframe=timeframe, limit=limit)
    except Exception as e:
        print(f"{symbol}: Binance failed ({e}); trying OKX fallback")
        candles = _okx().fetch_ohlcv(ccxt_symbol, timeframe=timeframe, limit=limit)

    df = pd.DataFrame(
        candles,
        columns=["timestamp", "open", "high", "low", "close", "volume"],
    )
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    # Closed candles only, no repainting.
    df = df.iloc[:-1].reset_index(drop=True)
    return df


def fetch_funding_and_oi(symbol: str = "EDEN/USDT") -> dict:
    ccxt_symbol = _ccxt_symbol(symbol)
    for make_exchange in (_binance, _okx):
        try:
            exchange = make_exchange()
            funding = exchange.fetch_funding_rate(ccxt_symbol)
            funding_rate = float(funding.get("fundingRate") or 0.0)
            try:
                oi = exchange.fetch_open_interest(ccxt_symbol)
                open_interest = float(
                    oi.get("openInterestAmount") or oi.get("openInterestValue") or 0.0
                )
            except Exception:
                open_interest = 0.0
            return {"funding_rate": funding_rate, "open_interest": open_interest}
        except Exception:
            continue
    return {"funding_rate": 0.0, "open_interest": 0.0}


def fetch_market_df(symbol: str = "EDEN/USDT", timeframe: str = "15m", limit: int = 300) -> pd.DataFrame:
    df = fetch_ohlcv(symbol=symbol, timeframe=timeframe, limit=limit)
    extra = fetch_funding_and_oi(symbol=symbol)
    df["funding_rate"] = extra["funding_rate"]
    df["open_interest"] = extra["open_interest"]
    df["liquidations_1h"] = 0.0
    return df
