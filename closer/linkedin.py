"""LinkedIn access through Unipile (https://www.unipile.com).

Every Unipile endpoint used by the system is in this one file. If Unipile changes
something, this is the only place to update. Endpoints follow Unipile's v1 REST API;
check them against https://developer.unipile.com before going live.

DRY_RUN=true  -> sends are only logged (reads still use Unipile if keys are set)
no Unipile keys -> demo profiles are returned so you can test lead finding
"""

import hashlib
import logging
import re
import uuid

import httpx

from .config import get_settings

log = logging.getLogger(__name__)


class LinkedInError(Exception):
    pass


def _normalize_person(item: dict, source: str) -> dict | None:
    """Turn a Unipile person object into our standard profile dict."""
    pid = item.get("provider_id") or item.get("id") or item.get("member_id")
    if not pid:
        return None
    name = item.get("name") or " ".join(x for x in (item.get("first_name"), item.get("last_name")) if x)
    distance = str(item.get("network_distance") or item.get("distance") or "").upper()
    public_id = item.get("public_identifier") or ""
    return {
        "id": pid,
        "public_identifier": public_id,
        "name": name or "",
        "headline": item.get("headline") or item.get("occupation") or "",
        "location": item.get("location") or "",
        "profile_url": item.get("public_profile_url") or item.get("profile_url")
        or (f"https://www.linkedin.com/in/{public_id}" if public_id else ""),
        "is_connected": distance in ("FIRST_DEGREE", "DISTANCE_1", "1"),
        "source": source,
    }


class UnipileClient:
    def __init__(self, dsn: str | None = None, api_key: str | None = None):
        s = get_settings()
        self.dsn = (dsn or s.unipile_dsn).replace("https://", "").rstrip("/")
        self.api_key = api_key or s.unipile_api_key
        self.dry_run = s.dry_run
        self.base = f"https://{self.dsn}/api/v1"

    @property
    def configured(self) -> bool:
        return bool(self.dsn and self.api_key)

    def _request(self, method: str, path: str, **kwargs) -> dict:
        if not self.configured:
            raise LinkedInError("Unipile is not configured (UNIPILE_DSN / UNIPILE_API_KEY)")
        headers = {"X-API-KEY": self.api_key, "accept": "application/json"}
        try:
            r = httpx.request(method, self.base + path, headers=headers, timeout=60, **kwargs)
        except httpx.HTTPError as e:
            raise LinkedInError(f"Unipile connection error: {e}") from e
        if r.status_code >= 400:
            raise LinkedInError(f"Unipile {method} {path} -> {r.status_code}: {r.text[:300]}")
        return r.json() if r.content else {}

    # ----- reading (safe in DRY_RUN) -----------------------------------
    def search_people(self, account_id: str, keywords: str, limit: int = 25) -> list[dict]:
        if not self.configured:
            return demo_profiles(keywords, limit)
        data = self._request(
            "POST", "/linkedin/search", params={"account_id": account_id, "limit": limit},
            json={"api": "classic", "category": "people", "keywords": keywords},
        )
        people = [_normalize_person(i, f"search: {keywords}") for i in data.get("items", [])]
        return [p for p in people if p][:limit]

    def post_engagers(self, account_id: str, post_url: str, limit: int = 50) -> list[dict]:
        """People who commented on a LinkedIn post about the client's topic (warm leads)."""
        if not self.configured:
            return demo_profiles("post " + post_url[-20:], min(limit, 5))
        m = re.search(r"activity[-:](\d+)", post_url)
        if not m:
            raise LinkedInError(f"Could not find the post id in {post_url}")
        social_id = f"urn:li:activity:{m.group(1)}"
        data = self._request("GET", f"/posts/{social_id}/comments", params={"account_id": account_id, "limit": limit})
        out = []
        for c in data.get("items", []):
            author = c.get("author_details") or c.get("author") or {}
            if isinstance(author, dict):
                p = _normalize_person(author, f"commented on post {m.group(1)}")
                if p:
                    out.append(p)
        return out

    def get_profile(self, account_id: str, identifier: str) -> dict | None:
        if not self.configured:
            return None
        data = self._request("GET", f"/users/{identifier}", params={"account_id": account_id})
        return _normalize_person(data, "profile")

    # ----- sending (blocked in DRY_RUN) --------------------------------
    def send_invite(self, account_id: str, provider_id: str, note: str = "") -> None:
        if self.dry_run or not self.configured:
            log.info("[DRY_RUN] invite -> %s | note: %s", provider_id, note)
            return
        body = {"provider_id": provider_id, "account_id": account_id}
        if note:
            body["message"] = note[:300]
        self._request("POST", "/users/invite", json=body)

    def start_chat(self, account_id: str, provider_id: str, text: str) -> str:
        """Send the first chat message to a 1st-degree connection. Returns the chat id."""
        if self.dry_run or not self.configured:
            log.info("[DRY_RUN] new chat -> %s | %s", provider_id, text)
            return f"dry-chat-{uuid.uuid4().hex[:8]}"
        # multipart/form-data, as Unipile expects for messages
        files = {"account_id": (None, account_id), "attendees_ids": (None, provider_id), "text": (None, text)}
        data = self._request("POST", "/chats", files=files)
        return data.get("chat_id") or data.get("id") or ""

    def send_message(self, account_id: str, chat_id: str, text: str) -> None:
        if self.dry_run or not self.configured:
            log.info("[DRY_RUN] message in chat %s | %s", chat_id, text)
            return
        self._request("POST", f"/chats/{chat_id}/messages", files={"text": (None, text)})

    # ----- setup helpers -------------------------------------------------
    def hosted_auth_link(self, name: str, notify_url: str, success_url: str, expires_iso: str) -> str:
        """Link a client opens to connect their LinkedIn account to Unipile."""
        data = self._request("POST", "/hosted/accounts/link", json={
            "type": "create",
            "providers": ["LINKEDIN"],
            "api_url": f"https://{self.dsn}",
            "expiresOn": expires_iso,
            "name": name,
            "notify_url": notify_url,
            "success_redirect_url": success_url,
        })
        return data.get("url", "")

    def create_webhook(self, request_url: str, source: str, name: str, secret: str) -> dict:
        """source='messaging' for new messages, 'users' for accepted invitations."""
        return self._request("POST", "/webhooks", json={
            "request_url": request_url,
            "source": source,
            "name": name,
            "headers": [{"key": "X-Webhook-Secret", "value": secret}, {"key": "Content-Type", "value": "application/json"}],
        })


def demo_profiles(keywords: str, limit: int) -> list[dict]:
    """Fake profiles for testing without Unipile."""
    roles = [
        ("Ayesha Khan", "HR Manager | Exploring AI tools for my team", "Lahore"),
        ("John Miller", "Marketing Director - learning AI automation", "Austin"),
        ("Priya Sharma", "Operations Lead | Interested in AI productivity", "Dubai"),
        ("Carlos Diaz", "Freelance designer", "Madrid"),
        ("Fatima Noor", "Founder, small agency - want to use AI for clients", "Karachi"),
        ("Tom Becker", "Student", "Berlin"),
        ("Sara Lee", "Sales Manager | AI curious", "Toronto"),
    ]
    out = []
    for i, (name, headline, loc) in enumerate(roles[:limit]):
        pid = "demo-" + hashlib.sha1(name.encode()).hexdigest()[:10]
        out.append({
            "id": pid, "public_identifier": pid, "name": name, "headline": headline, "location": loc,
            "profile_url": f"https://www.linkedin.com/in/{pid}", "is_connected": i % 2 == 0,
            "source": f"search: {keywords}",
        })
    return out
