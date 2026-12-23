from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from rules import settle

app = FastAPI()

MATCHES = {
    "ars-che": {"name": "Arsenal v Chelsea",
                "odds": {("result", "home"): 2.10, ("result", "draw"): 3.40,
                         ("result", "away"): 3.60, ("total", "over"): 1.90,
                         ("total", "under"): 1.95}},
    "liv-eve": {"name": "Liverpool v Everton",
                "odds": {("result", "home"): 1.50, ("result", "draw"): 4.20,
                         ("result", "away"): 6.50, ("total", "over"): 1.70,
                         ("total", "under"): 2.15}},
}
BETS = []


def logged_in(request: Request):
    return request.cookies.get("session") == "demo-session"


@app.get("/login", response_class=HTMLResponse)
def login_page():
    return """<h1>Log in</h1><form method="post">
    <label>Username <input name="username"></label>
    <label>Password <input name="password" type="password"></label>
    <button>Log in</button></form>"""


@app.post("/login")
def login(username: str = Form(), password: str = Form()):
    if (username, password) != ("demo", "demo"):
        return HTMLResponse("Wrong details", status_code=401)
    response = RedirectResponse("/", status_code=303)
    response.set_cookie("session", "demo-session", httponly=True)
    return response


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    if not logged_in(request):
        return RedirectResponse("/login")
    html = "<h1>Matches</h1>"
    for match_id, match in MATCHES.items():
        html += f"<h2>{match['name']}</h2>"
        for (market, selection), price in match["odds"].items():
            html += f"""<form method="post" action="/bet" class="selection"
              data-match="{match_id}" data-market="{market}" data-selection="{selection}">
              {market} {selection} <span class="odds">{price:.2f}</span>
              <input type="hidden" name="match_id" value="{match_id}">
              <input type="hidden" name="market" value="{market}">
              <input type="hidden" name="selection" value="{selection}">
              <input type="hidden" name="price" value="{price}">
              <input name="stake" aria-label="Stake">
              <button>Place bet</button></form>"""
    return html


@app.post("/bet", response_class=HTMLResponse)
def bet(request: Request, match_id: str = Form(), market: str = Form(),
        selection: str = Form(), price: float = Form(), stake: float = Form()):
    if not logged_in(request):
        return HTMLResponse("Log in first", status_code=401)
    if MATCHES[match_id]["odds"][(market, selection)] != price:
        return "<p id='msg'>Rejected: odds changed</p>"
    BETS.append({"match_id": match_id, "market": market, "selection": selection,
                 "price": price, "stake": stake, "status": "open"})
    return "<p id='msg'>Accepted</p>"


@app.post("/odds")
def change_odds(match_id: str = Form(), market: str = Form(),
                selection: str = Form(), price: float = Form()):
    """Lets you move a price while the bot is watching."""
    MATCHES[match_id]["odds"][(market, selection)] = price
    return {"ok": True}


@app.post("/result")
def result(match_id: str = Form(), home: int = Form(), away: int = Form()):
    """Stands in for the real match finishing."""
    for b in BETS:
        if b["match_id"] == match_id and b["status"] == "open":
            won = settle(b["market"], b["selection"], home, away)
            b["status"] = "won" if won else "lost"
    return {"ok": True}


@app.get("/api/bets")
def bets():
    return BETS