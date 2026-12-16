import requests

MCP_URL = "https://mcp.coinfuty.com/api/mcp"

def fetch_coinfuty_markets():
    """Return {SYMBOL: dict} from Coinfuty, or {} on any failure."""
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "get_coins_markets", "arguments": {}},
    }
    try:
        r = requests.post(MCP_URL, json=payload, timeout=20)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        print(f"Coinfuty fetch failed: {e}")
        return {}

    # MCP responses vary; search nested structures for coin rows.
    rows = []
    def walk(x):
        if isinstance(x, list):
            for i in x:
                walk(i)
        elif isinstance(x, dict):
            if any(k in x for k in ("symbol", "coin", "ticker")):
                rows.append(x)
            for v in x.values():
                walk(v)
    walk(data)

    out = {}
    for row in rows:
        sym = str(row.get("symbol") or row.get("coin") or row.get("ticker") or "").upper().replace("/USDT", "").replace("USDT", "")
        if sym:
            out[sym] = row
    print(f"Coinfuty coins loaded: {len(out)}")
    return out

def get_float(row, keys, default=0.0):
    for k in keys:
        if k in row and row[k] is not None:
            try:
                return float(str(row[k]).replace("%", "").replace(",", ""))
            except Exception:
                pass
    return default
