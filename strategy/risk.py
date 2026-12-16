def position_size(
    equity: float,
    entry: float,
    stop_loss: float,
    risk_pct: float = 0.005,
    max_leverage: float = 3.0,
) -> dict:
    """
    Calculate position size from risk.
    risk_pct 0.005 = 0.5% equity risk per trade.
    """
    if equity <= 0 or entry <= 0 or stop_loss <= 0:
        return {"qty": 0.0, "notional": 0.0, "risk_amount": 0.0, "leverage": 0.0}

    per_unit_risk = abs(entry - stop_loss)
    if per_unit_risk == 0:
        return {"qty": 0.0, "notional": 0.0, "risk_amount": 0.0, "leverage": 0.0}

    risk_amount = equity * risk_pct
    qty = risk_amount / per_unit_risk

    max_qty = equity * max_leverage / entry
    qty = min(qty, max_qty)

    notional = qty * entry
    leverage = notional / equity

    return {
        "qty": qty,
        "notional": notional,
        "risk_amount": risk_amount,
        "leverage": leverage,
    }


def liquidation_warning(entry: float, stop_loss: float, leverage: float) -> str:
    """
    Simple warning: if stop distance is wider than liquidation distance,
    liquidation can hit before stop loss.
    Approx liquidation move = 100% / leverage.
    """
    if entry <= 0 or leverage <= 0:
        return "Invalid entry or leverage"

    stop_distance_pct = abs(entry - stop_loss) / entry * 100
    liquidation_distance_pct = 100 / leverage

    if stop_distance_pct >= liquidation_distance_pct:
        return (
            f"WARNING: stop distance {stop_distance_pct:.1f}% is beyond "
            f"approx liquidation distance {liquidation_distance_pct:.1f}% at {leverage}x"
        )

    return f"OK: stop distance {stop_distance_pct:.1f}% inside liquidation distance {liquidation_distance_pct:.1f}%"


def circuit_breaker(equity_start_day: float, equity_now: float, max_daily_loss_pct: float = 0.02) -> bool:
    """
    Return True if trading must stop for today.
    Default max daily loss = 2%.
    """
    if equity_start_day <= 0:
        return True

    loss_pct = (equity_start_day - equity_now) / equity_start_day
    return loss_pct >= max_daily_loss_pct


def reward_risk(entry: float, stop_loss: float, target: float) -> float:
    """Reward / risk ratio. Must be above 1.5 for good trade."""
    risk = abs(entry - stop_loss)
    reward = abs(target - entry)

    if risk == 0:
        return 0.0

    return reward / risk