from pathlib import Path

from loguru import logger

# Create log directory
LOG_DIR = Path("storage/logs")
LOG_DIR.mkdir(parents=True, exist_ok=True)

# Remove default logger
logger.remove()

# Configure default extra values to avoid KeyErrors when using the default logger
logger.configure(extra={"agent": "System"})

import sys

def safe_print(msg: str) -> None:
    try:
        sys.stdout.write(msg)
        sys.stdout.flush()
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "utf-8"
        sys.stdout.write(msg.encode(enc, errors="replace").decode(enc))
        sys.stdout.flush()

# Console logging
logger.add(
    sink=safe_print,
    level="INFO",
    colorize=True,
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{extra[agent]}</cyan> | "
        "{message}"
    ),
)

# File logging
logger.add(
    LOG_DIR / "application.log",
    rotation="10 MB",
    retention="30 days",
    compression="zip",
    level="DEBUG",
    enqueue=True,
    format=(
        "{time:YYYY-MM-DD HH:mm:ss} | "
        "{level} | "
        "{extra[agent]} | "
        "{message}"
    ),
)

def get_logger(agent_name: str):
    """
    Return a logger bound to a specific agent.
    """
    return logger.bind(agent=agent_name)
