"""LinkedIn access through Unipile (https://www.unipile.com).

Every Unipile endpoint used by the system is in this one file. If Unipile changes
something, this is the only place to update. Endpoints follow Unipile's v1 REST API;
check them against https://developer.unipile.com before going live.

Lead sources:
  search_people   keyword people search, or a saved LinkedIn / Sales Navigator search URL (paginated)
  search_posts    recent posts about the client's topic (authors are warm leads)
  post_comments   people who commented on a post (their comment = buying signal)
  post_reactions  people who liked a post
  creator_posts   recent posts of creators the client's buyers follow (their commenters are leads)
  get_profile     full profile of a candidate (about, current role) for better scoring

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


class AccountDisconnected(LinkedInError):
    """The client's LinkedIn session ended (password change, security check, logged out).
    The client must reconnect through their Connect LinkedIn link."""


DISCONNECT_HINTS = ("disconnected", "credentials", "checkpoint", "reconnect", "session expired", "invalid_session",
                    "account_restricted", "restricted")


def _normalize_person(item: dict, source: str, source_type: str, signal: str = "") -> dict | None:
    """Turn a Unipile person object into our standard profile dict."""
    if not isinstance(item, dict):
        return None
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
        "source_type": source_type,
        "signal": signal,
        "about": "",
    }


def creator_slug(creator: str) -> str | None:
    """'https://www.linkedin.com/in/jane-doe/' -> 'jane-doe'. Plain names with spaces can't be looked up."""
    creator = (creator or "").strip()
    m = re.search(r"linkedin\.com/in/([^/?#]+)", creator)
    if m:
        return m.group(1)
    return creator.lstrip("@") if creator and " " not in creator and "/" not in creator else None


def social_id_from_url(post_url: str) -> str | None:
    m = re.search(r"activity[-:](\d+)", post_url or "")
    return f"urn:li:activity:{m.group(1)}" if m else None


class UnipileClient:
    def __init__(self, dsn: str | None = None, api_key: str | None = None):
        s = get_settings()
        raw = (dsn or s.unipile_dsn).strip().rstrip("/")
        self.api_key = api_key or s.unipile_api_key
        self.dry_run = s.dry_run
        if raw.startswith("http"):
            # Full API address from the dashboard, e.g. https://api.unipile.com/v2
            self.base = raw
            self.dsn = raw.split("://", 1)[1].split("/", 1)[0]
        else:
            # Older accounts: DSN like api8.unipile.com:13851
            self.dsn = raw
            self.base = f"https://{raw}/api/v1"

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
            message = f"Unipile {method} {path} -> {r.status_code}: {r.text[:300]}"
            if any(hint in r.text.lower() for hint in DISCONNECT_HINTS):
                raise AccountDisconnected(message)
            raise LinkedInError(message)
        return r.json() if r.content else {}

    # ----- lead sources (reading - safe in DRY_RUN) --------------------------
    def search_people(self, account_id: str, keywords: str = "", limit: int = 25, cursor: str | None = None,
                      api: str = "classic", search_url: str = "") -> tuple[list[dict], str | None]:
        """People search by keywords, or by a LinkedIn/Sales Navigator search URL copied from the browser.
        Returns (profiles, next_cursor). Pass next_cursor next time to get the following page."""
        label = "saved search" if search_url else f"search: {keywords}"
        source_type = "search_url" if search_url else "keyword_search"
        if not self.configured:
            return demo_profiles(keywords or search_url, limit, label, source_type), None
        params = {"account_id": account_id, "limit": limit}
        if cursor:
            params["cursor"] = cursor
        body = {"url": search_url} if search_url else {"api": api, "category": "people", "keywords": keywords}
        data = self._request("POST", "/linkedin/search", params=params, json=body)
        people = [_normalize_person(i, label, source_type) for i in data.get("items", [])]
        return [p for p in people if p], data.get("cursor")

    def search_posts(self, account_id: str, keywords: str, limit: int = 10) -> list[dict]:
        """Recent posts about a topic. Returns [{social_id, text, author (profile dict)}]."""
        if not self.configured:
            return demo_posts(keywords, min(limit, 2))
        data = self._request("POST", "/linkedin/search", params={"account_id": account_id, "limit": limit},
                             json={"api": "classic", "category": "posts", "keywords": keywords})
        posts = []
        for item in data.get("items", []):
            social_id = item.get("social_id") or social_id_from_url(item.get("share_url", "")) or item.get("id")
            if not social_id:
                continue
            text = (item.get("text") or "")[:300]
            author = _normalize_person(item.get("author") or {}, f"posted about '{keywords}'", "post_author",
                                       signal=f"Wrote a post: {text}")
            posts.append({"social_id": social_id, "text": text, "author": author})
        return posts

    def creator_posts(self, account_id: str, creator: str, limit: int = 3) -> list[dict]:
        """Recent posts of a creator the client's buyers follow. Returns [{social_id, text, creator}]."""
        slug = creator_slug(creator)
        if not slug:
            return []
        if not self.configured:
            return [{"social_id": f"urn:li:activity:{2000 + i}", "text": f"{slug} post {i}", "creator": slug}
                    for i in range(min(limit, 2))]
        profile = self._request("GET", f"/users/{slug}", params={"account_id": account_id})
        provider_id = profile.get("provider_id") or slug
        name = " ".join(x for x in (profile.get("first_name"), profile.get("last_name")) if x) or slug
        data = self._request("GET", f"/users/{provider_id}/posts", params={"account_id": account_id, "limit": limit})
        posts = []
        for item in data.get("items", [])[:limit]:
            social_id = item.get("social_id") or social_id_from_url(item.get("share_url", "")) or item.get("id")
            if social_id:
                posts.append({"social_id": social_id, "text": (item.get("text") or "")[:300], "creator": name})
        return posts

    def post_comments(self, account_id: str, social_id: str, label: str, limit: int = 50) -> list[dict]:
        """People who commented on a post. Their comment is saved as the buying signal."""
        if not self.configured:
            return demo_profiles(social_id, 3, label, "post_comment", signal="Commented: I really need to learn this")
        data = self._request("GET", f"/posts/{social_id}/comments", params={"account_id": account_id, "limit": limit})
        out = []
        for c in data.get("items", []):
            author = c.get("author_details") or c.get("author") or {}
            p = _normalize_person(author, label, "post_comment", signal=f"Commented: {(c.get('text') or '')[:300]}")
            if p:
                out.append(p)
        return out

    def post_reactions(self, account_id: str, social_id: str, label: str, limit: int = 50) -> list[dict]:
        """People who liked/reacted to a post (weaker signal than a comment)."""
        if not self.configured:
            return demo_profiles(social_id + "r", 2, label, "post_reaction", signal="Liked a post about the topic")
        data = self._request("GET", f"/posts/{social_id}/reactions", params={"account_id": account_id, "limit": limit})
        out = []
        for r in data.get("items", []):
            p = _normalize_person(r.get("author") or r, label, "post_reaction", signal="Liked a post about the topic")
            if p:
                out.append(p)
        return out

    def get_profile(self, account_id: str, identifier: str) -> dict | None:
        """Full profile: adds 'about' and current role, used for better scoring."""
        if not self.configured:
            return None
        data = self._request("GET", f"/users/{identifier}", params={"account_id": account_id})
        p = _normalize_person(data, "profile", "profile")
        if p:
            role = ""
            exp = data.get("work_experience") or data.get("experience") or []
            if exp and isinstance(exp[0], dict):
                role = f"{exp[0].get('position', '')} at {exp[0].get('company', '')}".strip(" at")
            p["about"] = " | ".join(x for x in ((data.get("summary") or "")[:600], role) if x)
        return p

    # ----- sending (blocked in DRY_RUN) -----------------------------------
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

    # ----- setup helpers -----------------------------------------------------
    def list_accounts(self) -> list[dict]:
        """All LinkedIn accounts connected to your Unipile workspace."""
        data = self._request("GET", "/accounts")
        if isinstance(data, list):
            items = data
        else:
            items = data.get("items") or data.get("data") or data.get("accounts") or data.get("results") or []
        out = []
        for item in items:
            if not isinstance(item, dict):
                continue
            provider = item.get("type") or item.get("provider") or item.get("provider_type") or ""
            kind = str(provider.get("type", provider) if isinstance(provider, dict) else provider).upper()
            if kind and "LINKEDIN" not in kind:
                continue
            im = (item.get("connection_params") or {}).get("im") or {}
            out.append({"id": item.get("id") or item.get("account_id") or "", "name": str(item.get("name", "")),
                        "provider_id": im.get("id") or "", "username": im.get("username") or im.get("publicIdentifier") or "",
                        "created_at": item.get("created_at", "")})
        return out

    def raw_accounts(self):
        """Unipile's unprocessed answer for GET /accounts (to debug API versions)."""
        return self._request("GET", "/accounts")

    def hosted_auth_link(self, name: str, notify_url: str, success_url: str, expires_iso: str) -> str:
        """Link a client opens to connect their LinkedIn account to Unipile.
        v1 and v2 use different paths, so the known variants are tried in order."""
        body = {
            "type": "create",
            "providers": ["LINKEDIN"],
            "api_url": self.base.rsplit("/api/v1", 1)[0] if "/api/v1" in self.base else f"https://{self.dsn}",
            "expiresOn": expires_iso,
            "name": name,
            "notify_url": notify_url,
            "success_redirect_url": success_url,
        }
        errors = []
        for path in ("/accounts/hosted", "/accounts/hosted/link", "/accounts/link", "/accounts/hosted-auth",
                     "/hosted/accounts/link"):
            try:
                data = self._request("POST", path, json=body)
            except LinkedInError as e:
                errors.append(str(e))
                text = str(e)
                # wrong route for this API version -> try the next one; real errors stop here
                if any(code in text for code in ("-> 404", "-> 405")) or "params/account_id" in text:
                    continue
                raise
            url = data.get("url") or data.get("link") or (data.get("data") or {}).get("url", "")
            if url:
                return url
            errors.append(f"{path}: no url in response {str(data)[:200]}")
        raise LinkedInError("Could not create a hosted login link. Tried:\n  " + "\n  ".join(errors))

    def create_webhook(self, request_url: str, source: str, name: str, secret: str) -> dict:
        """source='messaging' for new messages, 'users' for accepted invitations."""
        return self._request("POST", "/webhooks", json={
            "request_url": request_url,
            "source": source,
            "name": name,
            "headers": [{"key": "X-Webhook-Secret", "value": secret}, {"key": "Content-Type", "value": "application/json"}],
        })


# ----- demo data for testing without Unipile -----------------------------------
DEMO_PEOPLE = [
    ("Ayesha Khan", "HR Manager | Exploring AI tools for my team", "Lahore"),
    ("John Miller", "Marketing Director - learning AI automation", "Austin"),
    ("Priya Sharma", "Operations Lead | Interested in AI productivity", "Dubai"),
    ("Carlos Diaz", "Freelance designer", "Madrid"),
    ("Fatima Noor", "Founder, small agency - want to use AI for clients", "Karachi"),
    ("Tom Becker", "Student", "Berlin"),
    ("Sara Lee", "Sales Manager | AI curious", "Toronto"),
    ("Mike Ross", "Technical Recruiter | Hiring AI engineers", "London"),
    ("Hina Malik", "Team Lead, Customer Success | upskilling in AI", "Islamabad"),
    ("David Chen", "Head of Operations - drowning in reports, want AI help", "Singapore"),
]


def demo_profiles(seed: str, limit: int, label: str, source_type: str, signal: str = "") -> list[dict]:
    start = int(hashlib.sha1(seed.encode()).hexdigest(), 16) % len(DEMO_PEOPLE)
    out = []
    for i in range(min(limit, len(DEMO_PEOPLE))):
        name, headline, loc = DEMO_PEOPLE[(start + i) % len(DEMO_PEOPLE)]
        pid = "demo-" + hashlib.sha1(name.encode()).hexdigest()[:10]
        out.append({
            "id": pid, "public_identifier": pid, "name": name, "headline": headline, "location": loc,
            "profile_url": f"https://www.linkedin.com/in/{pid}", "is_connected": i % 2 == 0,
            "source": label, "source_type": source_type, "signal": signal, "about": "",
        })
    return out


def demo_posts(keywords: str, limit: int) -> list[dict]:
    authors = demo_profiles("posts" + keywords, limit, f"posted about '{keywords}'", "post_author",
                            signal=f"Wrote a post asking how to start with {keywords}")
    return [{"social_id": f"urn:li:activity:{1000 + i}", "text": f"How do I get started with {keywords}?",
             "author": a} for i, a in enumerate(authors)]
