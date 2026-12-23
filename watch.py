import logging
import time

import bot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

while True:
    try:
        logging.info("Placed %d bets", bot.run())
    except Exception:
        logging.error("Run failed, trying again")
    time.sleep(30)