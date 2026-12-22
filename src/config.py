import logging
from pathlib import Path


log = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

TEST_DIR = PROJECT_ROOT / "test"
TYPETREE_GENERATOR_DIR = PROJECT_ROOT / "src" / "TypeTreeGenerator"

_OUTPUT_DIR = PROJECT_ROOT / "output"
RELEASE_DIR = _OUTPUT_DIR / "release"
SOURCE_DIR = _OUTPUT_DIR / "source"
DB_DIR = _OUTPUT_DIR / "db"
TEMP_DIR = _OUTPUT_DIR / "temp"
LOGS_DIR = _OUTPUT_DIR / "logs"

class Dirs:
    class Ensure:
        @staticmethod
        def release_dir() -> None:
            RELEASE_DIR.mkdir(parents=True, exist_ok=True)

        @staticmethod
        def source_dir() -> None:
            SOURCE_DIR.mkdir(parents=True, exist_ok=True)

        @staticmethod
        def db_dir() -> None:
            DB_DIR.mkdir(parents=True, exist_ok=True)

        @staticmethod
        def temp_dir() -> None:
            TEMP_DIR.mkdir(parents=True, exist_ok=True)

        @staticmethod
        def logs_dir() -> None:
            LOGS_DIR.mkdir(parents=True, exist_ok=True)

    class Exists:
        @staticmethod
        def typetree_generator_dir() -> bool:
            return TYPETREE_GENERATOR_DIR.exists()
