import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
MAX_UPLOAD = 256 * 1024
SESSIONS = ROOT / "sessions"
BOT_LOG = ROOT / "bot_flight.log"


def local_path(variable: str, default: str) -> Path:
    return ROOT / os.environ.get(variable, default)


LEVEL_PATH = local_path("LEVEL_PATH", "../LR2/light_maze.json")
GAME_LOG = local_path("GAME_LOG", "../LR2/maze_analytics.log")
