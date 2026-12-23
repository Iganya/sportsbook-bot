# Slipbot

A small Playwright bot that logs into a **local mock betting site**, reads the
available selections, and places bets only when a set of safety rules allows
it. It is a practice project for browser automation and safe, idempotent
bet placement — not a betting tool.

## Why a mock site?

The bot only ever talks to the FastAPI app in `site_app.py`, served on
`http://127.0.0.1:8000`. It never connects to a real sportsbook.

That is deliberate:

- **No real money or real accounts.** Every bet is a row in an in-memory Python
  list (`site_app.BETS`), and the login is hard-coded to `demo` / `demo`.
- **Legal and terms-of-service safety.** Automating a real betting site can
  violate its terms, and real stakes can cause real losses.
- **Reproducible, controllable tests.** The mock site exposes endpoints to
  change odds mid-run (`POST /odds`) and settle matches (`POST /result`), so
  we can test price-change rejection, duplicate prevention, and settlement
  logic deterministically.
- **No network dependency or scraping of third parties.** Everything runs
  locally and can be tested offline.

## Project layout

| File | Purpose |
| --- | --- |
| `site_app.py` | Mock betting site (FastAPI): login, match list, bet placement, odds/result admin endpoints. |
| `bot.py` | Playwright bot: logs in, scans selections, applies rules, places one bet per eligible selection. |
| `rules.py` | Safety checks (`check_bet`) and settlement logic (`settle`). |
| `check.py` | Posts match results to the mock site and verifies every bet settled correctly. |
| `watch.py` | Loops `bot.run()` every 30 seconds, logging errors and retrying. |
| `selenium_login.py` | Standalone Selenium smoke test for logging into the mock site. |
| `tests/test_slipbot.py` | Unit tests for settlement, safety rules, and "never double-bet". |

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

For `selenium_login.py` you also need Chrome and a matching driver available
to Selenium. The Playwright bot does not need Selenium.

## Running it

Start the mock site in one terminal:

```bash
source .venv/bin/activate
uvicorn site_app:app --host 127.0.0.1 --port 8000
```

In another terminal, run the bot once:

```bash
source .venv/bin/activate
python bot.py
```

`python bot.py` runs with a visible browser (`headless=False`) and logs to
`bot.log`. To run it repeatedly in the background, use `watch.py` instead:

```bash
python watch.py
```

After betting, settle the mock matches and verify the outcomes:

```bash
python check.py
```

`check.py` posts final scores (`ars-che 2-1`, `liv-eve 0-0`) to the mock site,
then prints each bet's status and `OK`/`MISMATCH` against `rules.settle`.

To run the tests:

```bash
pytest
```

## Safety rules

These are the rules that keep the bot from placing unwanted or duplicate bets.
They are enforced in code, not just by convention.

**In `rules.check_bet`:**

- **One bet per match and market.** The bet ID is `"{match}:{market}"`. If that
  ID is already in the ledger, the bet is skipped as a `duplicate`.
- **Maximum stake per bet:** `MAX_STAKE = 500`.
- **Maximum total exposure:** `MAX_TOTAL = 1000` across all recorded bets.
- Stakes must be positive.

**In `bot.py`:**

- **Practice odds filter.** Only selections priced between `2.0` and `3.5`
  are considered. This is a demo rule, not betting advice.
- **Stale-odds check.** Picks are read first; before placing each bet the bot
  re-reads the price. If it changed, the bet is skipped (`odds changed`).
- **Write-ahead ledger.** The stake is written to `ledger.json` *before*
  clicking "Place bet", so a crash after the click cannot lead to a second bet
  on the same selection. If the site does not reply `Accepted`, the entry is
  removed from the ledger.
- **Screenshot on failure.** Any unexpected exception saves a screenshot to
  `screenshots/` and logs the traceback.
- **Session reuse.** Login state is saved to `state.json` and reused on later
  runs; credentials are only the demo ones.

The mock site adds its own guard: a bet is rejected if the price submitted no
longer matches the current price (`Rejected: odds changed`).

## Configuration

Defaults live at the top of each module:

- `bot.py`: `BASE`, `STAKE` (100), `MIN_ODDS`/`MAX_ODDS` (2.0–3.5), and output
  paths `ledger.json`, `state.json`, `bot.log`, `screenshots/`.
- `rules.py`: `MAX_STAKE` (500), `MAX_TOTAL` (1000).
- `check.py`: `BASE` and the sample `SCORES`.
- `watch.py`: 30-second polling interval.

Runtime files (`ledger.json`, `state.json`, `bot.log`, `screenshots/`) are
generated at runtime and ignored by git.
