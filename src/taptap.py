import logging
import string
import json
import time
from http.client import HTTPSConnection
from uuid import uuid4
from urllib.parse import quote
from random import sample
from hashlib import md5


log = logging.getLogger(__name__)

class Client:
    def __init__(self, app_id: int) -> None:
        self.connection: HTTPSConnection = HTTPSConnection("api.taptapdada.com")
        self.salt = "PeCkE6Fu0B10Vm9BKfPfANwCUAn5POcs"
        self.app_id: int = app_id
        self.uid: str = str(uuid4())
        self.ua: str = "okhttp/5.5.1"
        x_ua_params: dict = {
            "V": 1,
            "PN": "TapTap",
            "VN": "2.96.18-rel.104200",
            "VN_CODE": 296181042,
            "LOC": "CN",
            "LANG": "zh_CN",
            "CH": "default",
            "UID": self.uid,
            "NT": 1,
            "SR": "1200x2670",
            "DEB": "Xiaomi",
            "DEM": "24129PN74C",
            "OSV": 15,
        }
        self.x_ua_param = "&".join(f"{key}={value}" for key, value in x_ua_params.items())
        self.x_ua: str = quote(self.x_ua_param, safe="")

        self._fetch_remote_info()

    @staticmethod
    def _nonce() -> str:
        chars = string.ascii_lowercase + string.digits
        return "".join(sample(chars, 5))

    def _fetch_remote_info(self) -> None:
        path = f"/app/v2/detail-by-id/{self.app_id}?X-UA={self.x_ua}"
        self.connection.request("GET", path, headers={"User-Agent": self.ua})
        response = self.connection.getresponse()
        respond = json.loads(response.read())
        apk_id: int = respond["data"]["download"]["apk_id"]

        params: dict = {
            "abi": "arm64-v8a,armeabi-v7a,armeabi",
            "id": apk_id,
            "node": self.uid,
            "nonce": self._nonce(),
            "sandbox": 1,
            "screen_densities": "xhdpi",
            "time": int(time.time()),
        }
        param = "&".join(f"{key}={value}" for key, value in params.items())
        byte = f"X-UA={self.x_ua_param}&{param}{self.salt}"
        sign = md5(byte.encode()).hexdigest()
        self.body = f"{param}&sign={sign}".encode()

    def get_download_info(self) -> dict:
        path = f"/apk/v1/detail?X-UA={self.x_ua}"
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": self.ua
        }
        self.connection.request("POST", path, body=self.body, headers=headers)

        response = self.connection.getresponse()
        respond = json.loads(response.read())["data"]["apk"]

        try:
            url: str = respond["download"]
            log.debug("获取下载地址: %s", url)
            if url.startswith(("https://d-tc",)):
                log.warning("该下载地址速度较慢，十秒后重新获取新链接。")
                time.sleep(10)
                raise RuntimeError

            log.debug("获取文件名: %s", respond["name"])
            log.debug("获取版本名: %s", respond["version_name"])
            log.debug("获取版本号: %d", respond["version_code"])

            return {
                "url": url,
                "name": respond["name"],
                "size": respond["size"],
                "md5": respond["md5"],
                "version_name": respond["version_name"],
                "version_code": respond["version_code"],
            }
        except RuntimeError:
            log.debug("重新获取新链接。")
            return Client(self.app_id).get_download_info()

if __name__ == "__main__":
    result = Client(165287).get_download_info() # Phigros = 165287
    print(result)
