"""Marketplace onboarding: prove a seller domain, then resolve its owner."""

from dataclasses import dataclass
import json
import os
import time
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(code)
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class SellerAssets:
    seller_email: str
    company_domain: str
    txt_name: str
    txt_value: str


@dataclass(frozen=True)
class BuyerUpdate:
    buyer_email: str
    order_id: str
    handoff_note: str


@dataclass(frozen=True)
class OnboardingResult:
    order_id: str
    seller_user_id: str
    domain: str
    state: str


class InfraiClient:
    def __init__(self, key: str | None = None, request: Callable[..., Any] | None = None):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = "https://api.infrai.cc"
        self._request = request or self._http_request

    def _http_request(self, method: str, path: str, *, body: dict[str, Any] | None = None,
                      query: dict[str, str] | None = None) -> tuple[int, dict[str, Any], dict[str, str]]:
        url = self.base_url + path
        if query:
            url += "?" + urlencode(query)
        payload = json.dumps(body).encode() if body is not None else None
        response = urlopen(Request(url, data=payload, method=method, headers={
            "Authorization": f"Bearer {self.key}", "Content-Type": "application/json",
        }))
        return response.status, json.loads(response.read()), dict(response.headers)

    def call(self, method: str, path: str, *, body: dict[str, Any] | None = None,
             query: dict[str, str] | None = None) -> dict[str, Any]:
        for attempt in range(3):
            try:
                status, envelope, headers = self._request(method, path, body=body, query=query)
            except Exception:
                raise
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            if status == 429 and attempt < 2:
                delay = float(headers.get("Retry-After", 2 ** attempt))
                time.sleep(delay)
                continue
            if status >= 500:
                raise InfraiError("UPSTREAM_ERROR", envelope, status)
            return envelope.get("data") or {}
        raise InfraiError("RATE_LIMITED", {}, 429)

    def add_domain(self, domain: str) -> dict[str, Any]:
        return self.call("POST", "/v1/dns/domain/add", body={"domain": domain})

    def upsert_txt(self, zone_id: str, name: str, content: str) -> dict[str, Any]:
        return self.call("PUT", "/v1/dns/record/upsert", body={
            "zone_id": zone_id, "record_type": "TXT", "name": name, "content": content,
        })

    def verify_domain(self, domain: str) -> dict[str, Any]:
        return self.call("POST", "/v1/dns/domain/verify", body={"domain": domain})

    def user_by_email(self, email: str) -> dict[str, Any]:
        return self.call("GET", "/v1/auth/user/get_by_email", query={"email": email})


def onboard_marketplace_order(client: InfraiClient, assets: SellerAssets,
                               update: BuyerUpdate) -> OnboardingResult:
    """Complete handoff only after the TXT proof and owner lookup both succeed."""
    zone = client.add_domain(assets.company_domain)
    zone_id = str(zone["zone_id"])
    client.upsert_txt(zone_id, assets.txt_name, assets.txt_value)
    verification = client.verify_domain(assets.company_domain)
    if verification.get("verified") is not True:
        raise ValueError("domain ownership is not confirmed")
    owner = client.user_by_email(assets.seller_email)
    user_id = str(owner.get("user_id", owner.get("id", "")))
    if not user_id:
        raise ValueError("seller owner was not resolved")
    return OnboardingResult(update.order_id, user_id, assets.company_domain, "handoff_ready")


# The same key and base URL cover infrai.dns.domain.add and infrai.auth.user.get_by_email.
