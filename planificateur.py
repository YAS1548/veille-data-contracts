"""Lance main.py au démarrage, puis chaque jour à 8 h. Arrêt : Ctrl+C."""
import logging
import subprocess
import sys
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler

RACINE = Path(__file__).parent


def lancer():
    resultat = subprocess.run([sys.executable, str(RACINE / "main.py")], cwd=RACINE)
    if resultat.returncode:
        logging.error("main.py a échoué (code %s)", resultat.returncode)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    planning = BlockingScheduler()
    planning.add_job(lancer, "cron", hour=8, minute=0,
                     misfire_grace_time=3600, coalesce=True)
    lancer()
    planning.start()