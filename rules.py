MAX_STAKE = 500
MAX_TOTAL = 1000


def settle(market: str, selection: str, home: int, away: int) -> bool:
    """Return True if the bet won."""
    if market == "result":
        winner = "home" if home > away else "away" if away > home else "draw"
        return selection == winner
    if market == "total":
        return selection == ("over" if home + away > 2.5 else "under")
    raise ValueError(f"Unknown market: {market}")


def check_bet(bet_id: str, stake: float, ledger: dict):
    """Return why a bet is not allowed, or None if it is safe."""
    if bet_id in ledger:
        return "duplicate"
    if stake <= 0 or stake > MAX_STAKE:
        return "stake limit"
    if sum(ledger.values()) + stake > MAX_TOTAL:
        return "total limit"
    return None