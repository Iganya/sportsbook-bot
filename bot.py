import json
import logging
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

from rules import check_bet

BASE = "http://127.0.0.1:8000"
STAKE = 100
MIN_ODDS, MAX_ODDS = 2.0, 3.5  # practice rule, not betting advice
log = logging.getLogger("slipbot")


def load(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def login(page):
    page.goto(f"{BASE}/login")
    page.get_by_label("Username").fill("demo")
    page.get_by_label("Password").fill("demo")
    page.get_by_role("button", name="Log in").click()
    page.wait_for_url(f"{BASE}/")


def run(base=BASE, ledger_path="ledger.json", headless=True):
    global BASE
    BASE = base
    ledger_file = Path(ledger_path)
    ledger = load(ledger_file)
    placed = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        state = "state.json" if Path("state.json").exists() else None
        context = browser.new_context(storage_state=state)
        page = context.new_page()
        try:
            page.goto(f"{BASE}/")
            if "/login" in page.url:
                login(page)
                context.storage_state(path="state.json")
            # Read every selection first, because placing a bet leaves the page.
            picks = []
            for form in page.locator("form.selection").all():
                price = float(form.locator(".odds").inner_text())
                if MIN_ODDS <= price <= MAX_ODDS:
                    ids = [form.get_attribute(f"data-{n}")
                           for n in ("match", "market", "selection")]
                    picks.append((*ids, price))
            for match, market, selection, seen_price in picks:
                bet_id = f"{match}:{market}"  # one bet per match per market
                reason = check_bet(bet_id, STAKE, ledger)
                if reason:
                    log.info("Skipped %s: %s", bet_id, reason)
                    continue
                page.goto(f"{BASE}/")
                form = page.locator(f'form[data-match="{match}"][data-market="{market}"]'
                                    f'[data-selection="{selection}"]')
                if float(form.locator(".odds").inner_text()) != seen_price:
                    log.info("Skipped %s: odds changed", bet_id)
                    continue
                form.get_by_label("Stake").fill(str(STAKE))
                # Record BEFORE clicking: a crash must never cause a second bet.
                ledger[bet_id] = STAKE
                ledger_file.write_text(json.dumps(ledger))
                form.get_by_role("button", name="Place bet").click()
                message = page.locator("#msg").inner_text()
                log.info("%s %s: %s", bet_id, selection, message)
                if message == "Accepted":
                    placed += 1
                else:
                    del ledger[bet_id]
                    ledger_file.write_text(json.dumps(ledger))
        except Exception:
            Path("screenshots").mkdir(exist_ok=True)
            page.screenshot(path=f"screenshots/{datetime.now():%Y%m%d-%H%M%S}.png")
            log.exception("Bot failed")
            raise
        finally:
            browser.close()
    return placed


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, filename="bot.log",
                        format="%(asctime)s %(message)s")
    print(f"Placed {run(headless=False)} bets")