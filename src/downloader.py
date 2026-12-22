import logging
import hashlib
import time
from urllib.parse import urlparse
from http.client import HTTPSConnection
from email.message import Message
from base64 import b64decode

from src.config import RELEASE_DIR, Dirs

log = logging.getLogger(__name__)

class Progress:
    def __init__(self, total_byte_size: int, bar_width: int = 20):
        self.total_byte_size: int = total_byte_size
        self.total_size: str = self.to_byte_unit(self.total_byte_size).lstrip(" ")
        self.bar_width: int = bar_width
        self.last_size: int = 0
        self.last_time: float = time.monotonic()

    @staticmethod
    def to_byte_unit(byte: int) -> str:
        units = [("PiB", 1024**5), ("TiB", 1024**4), ("GiB", 1024**3), ("MiB", 1024**2), ("KiB", 1024**1)]
        for unit, step in units:
            if byte >= 0.9375 * step:
                return f"{byte / step:6.2f} {unit}"
        return f"{byte:6.2f}   B"

    @staticmethod
    def to_time_unit(seconds: int) -> str:
        total = max(0, seconds)
        years, rem = divmod(total, 31557600)
        days, rem = divmod(rem, 86400)
        hours, rem = divmod(rem, 3600)
        minutes, seconds = divmod(rem, 60)

        parts = []
        if years:
            parts.append(f"{years}年")
        if days or parts:
            parts.append(f"{days:3}天")
        if hours or parts:
            parts.append(f"{hours:2}小时")
        if minutes or parts:
            parts.append(f"{minutes:2}分钟")
        parts.append(f"{seconds:2}秒")
        return "".join(parts)

    def _build_bar(self, now_byte_size: int) -> str:
        if self.total_byte_size == 0:
            ratio: float = 1.0
        else:
            ratio: float = min(1.0, max(0.0, now_byte_size / self.total_byte_size))

        filled: float = self.bar_width * ratio
        if filled >= self.bar_width:
            bar = "=" * self.bar_width
        elif filled == 0:
            bar = " " * self.bar_width
        else:
            bar = "=" * (int(filled) - 1) + ">" + " " * (self.bar_width - int(filled))

        return f"[\033[34m{bar}\033[0m] {ratio * 100:5.1f}%"

    def update(self, now_byte_size: int) -> str:
        now_time = time.monotonic()
        dt = now_time - self.last_time
        delta_bytes = now_byte_size-self.last_size

        if delta_bytes > 0 and dt > 0:
            speed: float = delta_bytes / dt
            remaining_bytes: int = max(0, self.total_byte_size-now_byte_size)
            download_speed: str = f"\033[32m{self.to_byte_unit(int(speed))}/s\033[0m"
            duration: int = int(remaining_bytes / speed)
            if duration <= 60:
                code = 36
            elif duration <= 180:
                code = 32
            elif duration <= 300:
                code = 33
            else:
                code = 31
            estimated_duration: str = f"\033[{code}m{self.to_time_unit(duration)}\033[0m"
        else:
            download_speed: str = "\033[31m0.00   B/s\033[0m"
            estimated_duration: str = "\033[31m计算中...\033[0m"

        self.last_size = now_byte_size
        self.last_time = now_time
        return " | ".join([
            f"目前进度: {self._build_bar(now_byte_size)}  {self.to_byte_unit(now_byte_size)}/{self.total_size}",
            f"下载速度: {download_speed}",
            f"预计时长: {estimated_duration}",
        ])

class Downloader:
    def __init__(self, url: str, name: str, size: int = 0, md5: str = "") -> None:
        self.parsed = urlparse(url)
        self.connection: HTTPSConnection = HTTPSConnection(self.parsed.netloc, timeout=10)
        self.path: str = self.parsed.path or "/"
        if self.parsed.query:
            self.path += f"?{self.parsed.query}"
        self.filename: str = name
        self.byte_size: int = size
        self.md5: str = md5

    def _fetch_remote_info(self) -> dict:
        self.connection.request("HEAD", self.path)
        response = self.connection.getresponse()
        response.read()

        if response.status in (403, 405) or not response.getheader("Content-Length"):
            self.connection.request("GET", self.path, headers={"Range": "bytes=0-0"})
            response = self.connection.getresponse()
            response.read()

        if response.status not in (200, 206):
            raise RuntimeError(response.status, response.reason)

        filename: str = ""
        content_display = response.getheader("Content-Disposition")
        if content_display:
            msg = Message()
            msg["Content-Disposition"] = content_display
            filename = msg.get_filename() or ""

        if not filename:
            filename = self.filename

        content_range = response.getheader("Content-Range")
        if content_range and "/" in content_range:
            total_str: str = content_range.split("/")[-1]
            file_size: int | None = int(total_str) if total_str.isdigit() else None
        else:
            length_str: str | None = response.getheader("Content-Length")
            file_size: int | None = int(length_str) if length_str and length_str.isdigit() else None

        checksum = {
            "etag": (response.getheader("ETag") or "").strip('""'),
            "content_md5": b64decode(str(response.getheader("Content-MD5"))).hex(),
            "oss_crc64": response.getheader("x-oss-hash-crc64ecma"),
            "cos_crc64": response.getheader("x-cos-hash-crc64ecma"),
            "s3_sha256": response.getheader("x-amz-checksum-sha256"),
        }
        checksum = {key: value for key, value in checksum.items() if value}

        return {
            "name": filename,
            "size": file_size,
            "checksum": checksum,
        }

    def download(self, chunk_size: int = 65536) -> str:
        url_info = self._fetch_remote_info()
        self.connection.request("GET", self.path)
        response = self.connection.getresponse()

        if response.status != 200:
            raise RuntimeError(response.status, response.reason)

        Dirs.Ensure.release_dir()
        name: str = url_info["name"]
        file_path = RELEASE_DIR / name
        temp_path = RELEASE_DIR / f"{name}.part"

        md5_hasher = hashlib.md5()
        total_bytes: int = 0
        expected_length = response.getheader("Content-Length")

        if expected_length and expected_length.isdigit():
            expected_length: int = int(expected_length)
        else:
            expected_length: int = self.byte_size

        progress = Progress(int(expected_length))
        last_update = time.monotonic()
        with open(temp_path, "wb") as f:
            while True:
                now = time.monotonic()
                chunk = response.read(chunk_size)
                if not chunk:
                    break
                f.write(chunk)
                md5_hasher.update(chunk)
                total_bytes += len(chunk)
                if now - last_update >= 1.0:
                    print(f"\r{progress.update(total_bytes)}\033[k", end="", flush=True)
                    last_update = now
        print(f"\r{progress.update(expected_length)}\033[k", end="", flush=True)

        if total_bytes != int(expected_length):
            raise RuntimeError(expected_length, total_bytes)

        md5 = md5_hasher.hexdigest()

        content_md5 = url_info["checksum"]["content_md5"].lower()
        if not content_md5:
            content_md5 = self.md5

        if md5.lower() != content_md5:
            raise ValueError(md5.lower(), content_md5)

        temp_path.replace(file_path)

        if temp_path.exists():
            temp_path.unlink(missing_ok=True)

        return file_path

if __name__ == "__main__":
    Downloader("url", "name").download() # TapTap APP 直接下载链接专用
