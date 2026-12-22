import logging
import zipfile
from pathlib import Path

from typing import IO


log = logging.getLogger(__name__)

class ApkReader:
    def __init__(self, apk_path: Path | str, chunk_size: int = 1048576):
        self.apk_path: Path = Path(apk_path)
        self.chunk_size: int = chunk_size
        self._zf = zipfile.ZipFile(self.apk_path, mode="r")
        self._info_map: dict[str, zipfile.ZipInfo] = {
            info.filename: info for info in self._zf.infolist() if not info.is_dir()
        }

    def __enter__(self) -> "ApkReader":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def close(self) -> None:
        if self._zf:
            self._zf.close()

    def exists(self, inner_path: str) -> bool:
        return inner_path.lstrip("/") in self._info_map

    def open_stream(self, inner_path: str) -> IO[bytes]:
        if self.exists(inner_path):
            return self._zf.open(self._info_map[inner_path.lstrip("/")], mode="r")
        else:
            raise FileNotFoundError(inner_path)

    def read_bytes(self, inner_path: str) -> bytes:
        with self.open_stream(inner_path) as f:
            return f.read()

    def dump_file(self, inner_path: str, output_path: Path) -> None:
        output_path.write_bytes(self.read_bytes(inner_path))
