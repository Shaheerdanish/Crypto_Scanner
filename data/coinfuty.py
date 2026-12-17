"""Coinfuty market context (OI, funding, long/short) via its free MCP endpoint.

Stdlib only, so no new dependency is needed in requirements.txt.
Any failure returns {} and the scanner keeps working without Coinfuty.
"""
import json
import urllib.request

MCP_URL = "https://mcp.coinfuty.com/api/mcp"


def _coin_rows(data) -> list:
    """Collect coin dicts from an MCP response.

    MCP tool results often arrive as a JSON string inside
    result.content[].text, so strings are parsed as JSON when possible.
    """
    rows = []

    def walk(x):
        if isinstance(x, str):
            try:
                walk(json.loads(x))
            except (ValueError, TypeError):
                pass
        elif isinstance(x, list):
            for item in x:
                walk(item)
        elif isinstance(x, dict):
            if any(k in x for k in ("symbol", "coin", "ticker")):
                rows.append(x)
            for value in x.values():
                walk(value)

    walk(data)
    return rows


def fetch_coinfuty_markets() -> dict:
    """Return {BASE_SYMBOL: row} from Coinfuty, or {} on any failure."""
    payload = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "get_coins_markets", "arguments": {}},
    }).encode()
    request = urllib.request.Request(
        MCP_URL,
        data=payload,
        headers={"Content-Type": "application/json",
                 "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode())
    except Exception as error:
        print(f"Coinfuty fetch failed: {error}")
        return {}

    out = {}
    for row in _coin_rows(data):
        symbol = str(
            row.get("symbol") or row.get("coin") or row.get("ticker") or ""
        ).upper().replace("/USDT", "").replace("USDT", "").strip()
        if symbol:
            out[symbol] = row
    print(f"Coinfuty coins loaded: {len(out)}")
    if out:
        # One sample row in the log proves the real field names on the
        # first manual run, so bonus keys can be checked against reality.
        sample = next(iter(out.values()))
        print("Coinfuty sample fields:", sorted(sample.keys()))
    return out


def get_float(row: dict, keys, default=None):
    """First parseable float among keys, else default (None = missing).

    Missing must stay distinguishable from a real 0, otherwise a coin
    with no funding field would earn 'funding not crowded' points free.
    """
    for key in keys:
        if key in row and row[key] is not None:
            try:
                return float(str(row[key]).replace("%", "").replace(",", ""))
            except (ValueError, TypeError):
                pass
    return default

def coinfuty_long_score(row):
    """Confirmation only. Missing data = 0 and flagged, never free points."""
    if not row: return 0,["Coinfuty no data - WATCH only"],{"data":False}
    oi=get_float(row,["oi_change_24h","open_interest_change_24h","oiChange24h","oi_change"])
    funding=get_float(row,["funding_rate","funding","fundingRate"])
    ls=get_float(row,["long_short_ratio","longShortRatio","ls_ratio"])
    vol=get_float(row,["volume_change_24h","volumeChange24h","volume_change"])
    # A row whose field names we do not recognise is NOT confirmation.
    # Require at least 2 of the 4 fields to parse, else WATCH only.
    # (2026-12-17 fix: {"symbol": "BTC"} used to return data=True.)
    parsed=sum(v is not None for v in (oi,funding,ls,vol))
    if parsed<2:
        return 0,["Coinfuty fields not recognised - WATCH only"],{"data":False,"parsed_fields":parsed,"oi_change":oi,"funding":funding,"long_short":ls,"volume_change":vol}
    score=0; reasons=[]
    if oi is not None and oi>0: score+=7; reasons.append("OI rising")
    if funding is not None and funding<0.03: score+=6; reasons.append("funding not crowded")
    if funding is not None and funding>=0.08: score-=10; reasons.append("funding crowded longs")
    if ls is not None and ls<1.0: score+=6; reasons.append("shorts heavy, squeeze fuel")
    if ls is not None and ls>1.4: score-=8; reasons.append("longs crowded")
    if vol is not None and vol>0: score+=5; reasons.append("volume expanding")
    return score,reasons,{"data":True,"oi_change":oi,"funding":funding,"long_short":ls,"volume_change":vol}
