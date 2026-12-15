import json
import os
import time
import urllib.error
import urllib.request
from urllib.parse import quote
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status
        self.detail = detail


class InfraiClient:
    def __init__(self, key: str | None = None, base_url="https://api.infrai.cc/v1"):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(
            self.base_url + path,
            data=payload,
            method=method,
            headers={
                "Authorization": f"Bearer {self.key}",
                "Content-Type": "application/json",
            },
        )
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    status = response.status
                    envelope = json.loads(response.read())
            except urllib.error.HTTPError as error:
                status = error.code
                envelope = json.loads(error.read())
            except urllib.error.URLError as error:
                if attempt == 2:
                    raise RuntimeError(f"Infrai transport error: {error.reason}") from error
                time.sleep(2**attempt)
                continue

            if status == 429 and attempt < 2:
                time.sleep(2**attempt)
                continue
            if not envelope.get("ok"):
                detail = envelope.get("error", {})
                code = detail.get("code", "INFRAI_REQUEST_REJECTED")
                raise InfraiError(code, detail, status)
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def ensure_bucket(self, name: str) -> None:
        self.request("POST", "/storage/bucket/create", {"name": name})

    def list_objects(self, bucket: str) -> list[dict[str, Any]]:
        envelope = self.request("GET", f"/storage/object/list/{bucket}")
        return envelope["data"]["items"]

    def get_object(self, bucket: str, key: str) -> dict[str, Any]:
        envelope = self.request("GET", f"/storage/object/get/{quote(bucket, safe='')}/{quote(key, safe='')}")
        return envelope["data"]

    def image_metadata(self, image: dict[str, str]) -> dict[str, Any]:
        envelope = self.request("POST", "/image/metadata", {"image": image})
        return envelope["data"]


@dataclass(frozen=True)
class Account:
    tenant: str
    email: str
    state: str = "active"


class MediaLibrary:
    def __init__(self, client: InfraiClient):
        self.client = client
        self.accounts: dict[str, Account] = {}

    def onboard(self, tenant: str, email: str) -> Account:
        bucket = f"media-{tenant}"
        self.client.ensure_bucket(bucket)
        account = Account(tenant=tenant, email=email)
        self.accounts[tenant] = account
        return account

    def suspend(self, tenant: str) -> Account:
        account = self.accounts[tenant]
        updated = Account(account.tenant, account.email, "suspended")
        self.accounts[tenant] = updated
        return updated

    def index(self, tenant: str) -> list[dict[str, Any]]:
        objects = self.client.list_objects(f"media-{tenant}")
        indexed = []
        for item in objects:
            image = item.get("key") or item.get("name")
            if not image:
                continue
            content = self.client.get_object(f"media-{tenant}", image)
            metadata = self.client.image_metadata({"base64": content["data_base64"]})
            indexed.append({"key": image, "metadata": metadata})
        return indexed
