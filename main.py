import logging
from time import strftime
from pathlib import Path

from src.config import LOGS_DIR, RELEASE_DIR
from src.logger import setup_logging
from src.taptap import Client
from src.downloader import Downloader
from src.zipfile import ApkReader
from src.game_info import parser


log_path = LOGS_DIR / f"{strftime("%Y-%m-%d_%H-%M-%S")}.log"
game_path = RELEASE_DIR / "com.PigeonGames.Phigros-163.apk"

def init_logging(output_path: Path, level: int = logging.DEBUG) -> None:
    setup_logging(output_path, level=level)
    logging.getLogger(__name__).info("日志启动成功")

def main(apk_path: Path | None = None) -> None:
    if not apk_path:
        result = Client(165287).get_download_info() # Phigros = 165287
        apk_path = Downloader(result["url"], result["name"], result["size"], result["md5"]).download()

    if not Path(apk_path).exists():
        raise FileNotFoundError(apk_path)

    with ApkReader(apk_path) as apk:
        parser(apk)

if __name__ == "__main__":
    init_logging(log_path)
    main(game_path)
