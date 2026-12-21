import logging
from pathlib import Path

from src.config import EnsureDirs


def setup_logging(output_file: Path, level: int = logging.DEBUG) -> None:
    EnsureDirs.logs_dir()
    root = logging.getLogger()
    if root.handlers:
        return
    root.setLevel(level)
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s:%(lineno)d | %(message)s")
    for handler in (logging.StreamHandler(), logging.FileHandler(output_file, mode="w", encoding="utf-8")):
        handler.setLevel(level)
        handler.setFormatter(fmt)
        root.addHandler(handler)
