import requests
from rules import settle

BASE = "http://127.0.0.1:8000"
SCORES = {"ars-che": (2, 1), "liv-eve": (0, 0)}

for match_id, (home, away) in SCORES.items():
    requests.post(f"{BASE}/result", data={"match_id": match_id, "home": home, "away": away},
                  timeout=10).raise_for_status()

for bet in requests.get(f"{BASE}/api/bets", timeout=10).json():
    home, away = SCORES[bet["match_id"]]
    expected = "won" if settle(bet["market"], bet["selection"], home, away) else "lost"
    returns = bet["stake"] * bet["price"] if expected == "won" else 0
    verdict = "OK" if bet["status"] == expected else "MISMATCH"
    print(bet["match_id"], bet["selection"], bet["status"], returns, verdict)