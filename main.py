"""Starts the bot. The settings come from the environment, or from a .env file."""
import logging
import os
import sys

from dotenv import load_dotenv

from holybot.bot import HolyBot
from holybot.points import Points


def main():
    load_dotenv()
    token = os.environ.get("DISCORD_TOKEN")
    if not token:
        sys.exit("DISCORD_TOKEN is missing. Copy .env.example to .env and fill it in.")
    bot = HolyBot(
        points=Points(os.environ.get("DATABASE") or "pointing_system.db"),
        supervisor_role=int(os.environ.get("SUPERVISOR_ROLE_ID") or 1148530335550804018),
        team_id=int(os.environ.get("CTFTIME_TEAM_ID") or 266864),
        prefix=os.environ.get("PREFIX") or "!",
    )
    bot.run(token, root_logger=True, log_level=logging.INFO)


if __name__ == "__main__":
    main()
