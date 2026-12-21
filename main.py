import logging

from src.config import LOGS_DIR, ASSETS_DIR, OUTPUT_DIR, EnsureDirs
from src.logger import setup_logging
from src.taptap import Client
from src.downloader import Downloader


def init_logging(output_path = LOGS_DIR / "log.txt", level: int = logging.DEBUG) -> None:
    setup_logging(output_path, level=level)
    logging.getLogger(__name__).info("日志启动成功")

def main() -> None:
    result = Client(165287).get_download_info() # Phigros = 165287
    apk_path = Downloader(result["url"], result["name"], result["size"], result["md5"]).download()

if __name__ == "__main__":
    init_logging(LOGS_DIR / "log.txt", logging.DEBUG)
    main()
