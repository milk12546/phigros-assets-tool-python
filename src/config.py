from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

LOGS_DIR = PROJECT_ROOT / "logs"
ASSETS_DIR = PROJECT_ROOT / "test"
OUTPUT_DIR = PROJECT_ROOT / "output"

class EnsureDirs:
    @staticmethod
    def logs_dir() -> None:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def output_dir() -> None:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
