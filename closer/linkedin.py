"""LinkedIn access through Unipile API v2 (https://developer.unipile.com/v2.0).

Every Unipile endpoint used by the system is in this one file. The v2 reference pages are in
docs/unipile/ (downloaded with scripts/fetch_unipile_docs.sh). In v2 every LinkedIn route is
scoped to the connected account: /v2/{account_id}/...

Lead sources:
  search_people   keyword people search, or a saved LinkedIn / Sales Navigator search URL (paginated)
  search_posts    recent posts about the client's topic (authors are warm leads)
  post_comments   people who commented on a post (their comment = buying signal)
  post_reactions  people who liked a post
  creator_posts   recent posts of creators the client's buyers follow
  get_profile     full profile of a candidate (headline, about) for better scoring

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

DEFAULT_BASE = "https://api.unipile.com/v2"

# Webhook events this app listens to (Unipile v2 event types)
WEBHOOK_EVENTS = [
    "message.new", "relation.new", "account.add", "account.reconnect", "account.remove",
    "account.status.running", "account.status.disconnected", "account.status.errored",
]


class LinkedInError(Exception):
    pass


class AccountDisconnected(LinkedInError):
    """The client's LinkedIn session ended (password change, security check, logged out).
    The client must reconnect through their Connect LinkedIn link."""


class FilesRefused(LinkedInError):
    """Unipile accepted none of the ways of attaching the file."""


class RateLimited(LinkedInError):
    """Unipile/LinkedIn asked us to slow down (HTTP 429). Stop reading for now; try again next run."""


DISCONNECT_HINTS = ("disconnected", "credentials", "checkpoint", "reconnect", "session expired", "invalid_session",
                    "account_restricted", "restricted")


def _items(data) -> list:
    """v2 lists come as {"object": ..., "data": [...], "next_cursor": ...}."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get("data") or data.get("items") or []
    return []


def _normalize_person(item: dict, source: str, source_type: str, signal: str = "") -> dict | None:
    """Turn a Unipile v2 user / search result into our standard profile dict."""
    if not isinstance(item, dict) or not item.get("id"):
        return None
    if item.get("type") in ("organization", "other"):  # company pages are not leads
        return None
    name = item.get("display_name") or " ".join(x for x in (item.get("first_name"), item.get("last_name")) if x)
    specifics = item.get("specifics") if isinstance(item.get("specifics"), dict) else {}
    distance = str(item.get("network_distance") or specifics.get("network_distance") or "").upper()
    public_id = item.get("public_identifier") or ""
    return {
        "id": item["id"],
        "public_identifier": public_id,
        "name": name or "",
        "headline": item.get("headline") or item.get("description") or "",
        "location": item.get("location") or "",
        "profile_url": item.get("profile_url") or (f"https://www.linkedin.com/in/{public_id}" if public_id else ""),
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


def native_post_id(post_url: str) -> str | None:
    """LinkedIn post URL -> native id accepted by Unipile 'Get a Post' (e.g. 'activity:746125...')."""
    m = re.search(r"(activity|ugcPost|share)[-:](\d{10,})", post_url or "")
    return f"{m.group(1)}:{m.group(2)}" if m else None


social_id_from_url = native_post_id  # old name, kept for compatibility


class UnipileClient:
    def __init__(self, dsn: str | None = None, api_key: str | None = None):
        s = get_settings()
        raw = (dsn if dsn is not None else s.unipile_dsn).strip().rstrip("/")
        self.api_key = api_key if api_key is not None else s.unipile_api_key
        self.service_key = s.unipile_service_key
        self.dry_run = s.dry_run
        if not raw:
            raw = DEFAULT_BASE if self.api_key else ""
        if raw and not raw.startswith("http"):
            raw = "https://" + raw
        if raw and "/v2" not in raw:
            raw = raw.split("/api/v1")[0] + "/v2"  # older DSN-style values -> v2 on the same host
        self.base = raw
        self.dsn = raw.split("://", 1)[-1].split("/", 1)[0] if raw else ""

    @property
    def configured(self) -> bool:
        return bool(self.base and self.api_key)

    def _request(self, method: str, path: str, service: bool = False, **kwargs):
        if not self.configured:
            raise LinkedInError("Unipile is not configured (UNIPILE_DSN / UNIPILE_API_KEY)")
        key = (self.service_key or self.api_key) if service else self.api_key
        headers = {"X-API-KEY": key, "accept": "application/json"}
        try:
            kwargs.setdefault("timeout", 60)
            r = httpx.request(method, self.base + path, headers=headers, **kwargs)
        except httpx.HTTPError as e:
            raise LinkedInError(f"Unipile connection error: {e}") from e
        if r.status_code == 429:
            raise RateLimited(f"Unipile {method} {path} -> 429 Too Many Requests (retry after "
                              f"{r.headers.get('retry-after', '?')} s)")
        if r.status_code >= 400:
            message = f"Unipile {method} {path} -> {r.status_code}: {r.text[:300]}"
            if any(hint in r.text.lower() for hint in DISCONNECT_HINTS):
                raise AccountDisconnected(message)
            raise LinkedInError(message)
        return r.json() if r.content else {}

    # ----- lead sources (reading - safe in DRY_RUN) --------------------------
    def location_id(self, account_id: str, name: str) -> str | None:
        """LinkedIn's id for a location name (e.g. "United Kingdom"), for the people-search location filter."""
        if not self.configured or not name.strip():
            return None
        data = self._request("GET", f"/{account_id}/linkedin/search/parameters",
                             params={"type": "LOCATION", "keywords": name.strip(), "limit": 10})
        items = [i for i in _items(data) if i.get("id")]
        exact = [i for i in items if (i.get("name") or "").strip().lower() == name.strip().lower()]
        return str((exact or items)[0]["id"]) if (exact or items) else None

    def search_people(self, account_id: str, keywords: str = "", limit: int = 25, cursor: str | None = None,
                      api: str = "classic", search_url: str = "", location_ids: list[str] | None = None
                      ) -> tuple[list[dict], str | None]:
        """People search by keywords, or by a LinkedIn/Sales Navigator search URL copied from the browser.
        Returns (profiles, next_cursor). Pass next_cursor next time to get the following page."""
        label = "saved search" if search_url else f"search: {keywords}"
        source_type = "search_url" if search_url else "keyword_search"
        if not self.configured:
            return demo_profiles(keywords or search_url, limit, label, source_type), None
        params = {"cursor": cursor} if cursor else {}
        if search_url:
            product = "sales-navigator/" if "/sales/" in search_url else ""
            params["limit"] = limit
            data = self._request("POST", f"/{account_id}/linkedin/{product}search", params=params,
                                 json={"url": search_url})
        elif api == "sales_navigator":
            data = self._request("POST", f"/{account_id}/linkedin/sales-navigator/search/people", params=params,
                                 json={"keywords": keywords})
        else:
            body = {"keywords": keywords}
            if location_ids:
                body["location"] = list(location_ids)
            data = self._request("POST", f"/{account_id}/linkedin/search/people", params=params, json=body)
        people = [_normalize_person(i, label, source_type) for i in _items(data)]
        return [p for p in people if p][:limit], (data or {}).get("next_cursor")

    def search_posts(self, account_id: str, keywords: str, limit: int = 10) -> list[dict]:
        """Recent posts about a topic (past week). Returns [{social_id, text, author (profile dict)}]."""
        if not self.configured:
            return demo_posts(keywords, min(limit, 2))
        data = self._request("POST", f"/{account_id}/linkedin/search/posts", params={"limit": limit},
                             json={"keywords": keywords, "sort_by": "DATE", "date_posted": "PAST_WEEK"})
        posts = []
        for item in _items(data):
            if not item.get("id"):
                continue
            text = (item.get("text") or "")[:300]
            author = _normalize_person(item.get("author") or {}, f"posted about '{keywords}'", "post_author",
                                       signal=f"Wrote a post: {text}")
            posts.append({"social_id": item["id"], "text": text, "author": author})
        return posts

    def resolve_post_id(self, account_id: str, post_url: str) -> str | None:
        """A post URL the client picked -> Unipile post id (needed to read its comments)."""
        native = native_post_id(post_url)
        if not native:
            return None
        if not self.configured:
            return native
        data = self._request("GET", f"/{account_id}/posts/{native}")
        return (data or {}).get("id")

    def creator_posts(self, account_id: str, creator: str, limit: int = 3) -> list[dict]:
        """Recent posts of a creator the client's buyers follow. Returns [{social_id, text, creator}]."""
        slug = creator_slug(creator)
        if not slug:
            return []
        if not self.configured:
            return [{"social_id": f"urn:li:activity:{2000 + i}", "text": f"{slug} post {i}", "creator": slug}
                    for i in range(min(limit, 2))]
        profile = self._request("GET", f"/{account_id}/users/{slug}")
        user_id = (profile or {}).get("id") or slug
        name = (profile or {}).get("display_name") or slug
        data = self._request("GET", f"/{account_id}/users/{user_id}/posts", params={"limit": limit})
        return [{"social_id": item["id"], "text": (item.get("text") or "")[:300], "creator": name}
                for item in _items(data)[:limit] if item.get("id")]

    def post_comments(self, account_id: str, social_id: str, label: str, limit: int = 50) -> list[dict]:
        """People who commented on a post. Their comment is saved as the buying signal."""
        if not self.configured:
            return demo_profiles(social_id, 3, label, "post_comment", signal="Commented: I really need to learn this")
        data = self._request("GET", f"/{account_id}/posts/{social_id}/comments", params={"limit": limit})
        out = []
        for c in _items(data):
            if c.get("is_sender"):
                continue  # the client's own comment
            p = _normalize_person(c.get("author") or {}, label, "post_comment",
                                  signal=f"Commented: {(c.get('text') or '')[:300]}")
            if p:
                out.append(p)
        return out

    def post_reactions(self, account_id: str, social_id: str, label: str, limit: int = 50) -> list[dict]:
        """People who liked/reacted to a post (weaker signal than a comment)."""
        if not self.configured:
            return demo_profiles(social_id + "r", 2, label, "post_reaction", signal="Liked a post about the topic")
        data = self._request("GET", f"/{account_id}/posts/{social_id}/reactions", params={"limit": limit})
        out = []
        for r in _items(data):
            if r.get("is_sender"):
                continue
            p = _normalize_person(r.get("sender") or {}, label, "post_reaction", signal="Liked a post about the topic")
            if p:
                out.append(p)
        return out

    def get_profile(self, account_id: str, identifier: str) -> dict | None:
        """Full profile: adds 'about' (LinkedIn summary) for better scoring. identifier = id or public name."""
        if not self.configured:
            return None
        data = self._request("GET", f"/{account_id}/users/{identifier}")
        p = _normalize_person(data or {}, "profile", "profile")
        if p:
            p["about"] = ((data or {}).get("bio") or "")[:600]
        return p

    # ----- sending (blocked in DRY_RUN) -----------------------------------
    def send_invite(self, account_id: str, provider_id: str, note: str = "", force: bool = False) -> None:
        """force=True: send even in DRY_RUN (only used for the owner's own test leads)."""
        if (self.dry_run and not force) or not self.configured:
            log.info("[DRY_RUN] invite -> %s | note: %s", provider_id, note)
            return
        body = {"user_id": provider_id}
        if note:
            body["message"] = note[: get_settings().invite_note_max_chars]
        self._request("POST", f"/{account_id}/users/me/relation-requests", json=body)

    @staticmethod
    def _multipart_formats(files):
        """Ways of putting files in a multipart body. Unipile wants `attachments` to be an ARRAY of
        {content, content_type, filename}; with one plain 'attachments' part it sees a single item
        ("body/attachments : Expected array"). Indexed field names build the array explicitly."""
        def nested(fields: dict):
            parts = []
            for i, (name, data, mime) in enumerate(files):
                fields[f"attachments[{i}][filename]"] = name
                fields[f"attachments[{i}][content_type]"] = mime
                parts.append((f"attachments[{i}][content]", (name, data, mime)))
            return fields, parts
        return [
            ("attachments[i][content]", nested),
            ("attachments[i]", lambda fields: (fields, [(f"attachments[{i}]", f) for i, f in
                                                         enumerate((n, d, m) for n, d, m in files)])),
            ("attachments (repeated)", lambda fields: (fields, [("attachments", f) for f in files])),
        ]

    def _post_with_files(self, path: str, fields: dict, files) -> dict:
        """POST a message with files as multipart/form-data (JSON + base64 is refused above ~1-2 MB with 413).
        Tries the formats in _multipart_formats; the first one Unipile accepts is remembered."""
        formats = self._multipart_formats(files)
        good = getattr(UnipileClient, "_multipart_ok", None)
        formats.sort(key=lambda f: f[0] != good)
        last = None
        for label, build in formats:
            data, parts = build(dict(fields))
            try:
                result = self._request("POST", path, data=data, files=parts, timeout=300)
                UnipileClient._multipart_ok = label
                return result
            except (AccountDisconnected, RateLimited):
                raise
            except LinkedInError as e:
                last = e
                if not any(code in str(e) for code in ("-> 400", "-> 422")):
                    raise  # not a format problem (e.g. 413 too large, 5xx) - don't retry
                log.info("Unipile refused multipart format %s: %s", label, e)
        raise FilesRefused(str(last))

    def start_chat(self, account_id: str, provider_id: str, text: str, force: bool = False, files=None) -> str:
        """Send the first chat message to a 1st-degree connection. Returns the chat id."""
        if (self.dry_run and not force) or not self.configured:
            log.info("[DRY_RUN] new chat -> %s | %s | %d file(s)", provider_id, text, len(files or []))
            return f"dry-chat-{uuid.uuid4().hex[:8]}"
        # LinkedIn uses inboxes: a new 1-to-1 chat must start from the Classic primary inbox
        path = f"/{account_id}/inboxes/CLASSIC_PRIMARY/chats/send"
        if files:
            data = self._post_with_files(path, {"users_ids": provider_id, "text": text}, files)
        else:
            data = self._request("POST", path, json={"users_ids": provider_id, "text": text})
        return (data or {}).get("chat_id", "")

    def send_message(self, account_id: str, chat_id: str, text: str, force: bool = False, files=None) -> None:
        if (self.dry_run and not force) or not self.configured:
            log.info("[DRY_RUN] message in chat %s | %s | %d file(s)", chat_id, text, len(files or []))
            return
        path = f"/{account_id}/chats/{chat_id}/messages/send"
        if files:
            self._post_with_files(path, {"text": text}, files)
        else:
            self._request("POST", path, json={"text": text})

    def recent_chats(self, account_id: str, limit: int = 30) -> list[dict]:
        """The account's chats, newest message first: {id, user_id, last_message_at, last_from_me}."""
        if not self.configured:
            return []
        out = []
        for c in _items(self._request("GET", f"/{account_id}/chats", params={"limit": limit})):
            last = c.get("last_message") if isinstance(c.get("last_message"), dict) else {}
            out.append({"id": c.get("id", ""), "user_id": c.get("user_id") or "",
                        "last_message_at": c.get("last_message_timestamp") or c.get("updated_at") or "",
                        "last_from_me": bool(last.get("is_sender"))})
        return out

    def chat_messages(self, account_id: str, chat_id: str, limit: int = 20) -> list[dict]:
        """Latest messages of a chat, newest first: {id, text, sender_id, is_sender, is_event, timestamp}."""
        if not self.configured or not chat_id:
            return []
        data = self._request("GET", f"/{account_id}/chats/{chat_id}/messages", params={"limit": limit})
        return [{"id": m.get("id", ""), "text": m.get("text") or "", "sender_id": m.get("sender_id", ""),
                 "is_sender": bool(m.get("is_sender")), "is_event": bool(m.get("is_event")),
                 "timestamp": m.get("timestamp", "")} for m in _items(data)]

    def sent_invitations(self, account_id: str, max_pages: int = 10) -> list[dict]:
        """Pending connection requests sent by the account: [{id (request id), user_id, public_identifier}]."""
        if not self.configured:
            return []
        out, cursor = [], None
        for _ in range(max_pages):
            params = {"type": "sent", "limit": 100}
            if cursor:
                params["cursor"] = cursor
            data = self._request("GET", f"/{account_id}/users/me/relation-requests", params=params) or {}
            for item in _items(data):
                user = item.get("user") if isinstance(item.get("user"), dict) else {}
                out.append({"id": item.get("id", ""), "user_id": user.get("id", ""),
                            "public_identifier": user.get("public_identifier", ""),
                            "name": user.get("display_name", "")})
            cursor = data.get("next_cursor")
            if not cursor:
                break
        return out

    def cancel_invitation(self, account_id: str, request_id: str, force: bool = False) -> None:
        """Withdraw a pending connection request (blocked in DRY_RUN unless force)."""
        if (self.dry_run and not force) or not self.configured:
            log.info("[DRY_RUN] withdraw invitation %s", request_id)
            return
        self._request("POST", f"/{account_id}/users/me/relation-requests/{request_id}/cancel")

    def recent_relations(self, account_id: str, limit: int = 100) -> list[dict]:
        """The account's 1st-degree connections (one page, newest first on LinkedIn): {id, public_identifier}.
        Used to notice accepted invitations without the webhook."""
        if not self.configured:
            return []
        data = self._request("GET", f"/{account_id}/users/me/relations", params={"limit": limit})
        out = []
        for item in _items(data):
            user = item.get("user") if isinstance(item.get("user"), dict) else item
            out.append({"id": user.get("id", ""), "public_identifier": user.get("public_identifier", "")})
        return out

    def delete_message(self, account_id: str, chat_id: str, message_id: str, force: bool = False) -> None:
        """Delete one of our own messages (LinkedIn only allows this for recent messages)."""
        if (self.dry_run and not force) or not self.configured:
            log.info("[DRY_RUN] delete message %s in chat %s", message_id, chat_id)
            return
        self._request("DELETE", f"/{account_id}/chats/{chat_id}/messages/{message_id}")

    def chat_partner(self, account_id: str, chat_id: str) -> str:
        """The other person's user id in a 1-to-1 chat."""
        if not self.configured or not chat_id:
            return ""
        return (self._request("GET", f"/{account_id}/chats/{chat_id}") or {}).get("user_id") or ""

    # ----- setup helpers -----------------------------------------------------
    def list_accounts(self) -> list[dict]:
        """All LinkedIn accounts connected to this Unipile workspace."""
        out = []
        for item in _items(self._request("GET", "/accounts")):
            if not isinstance(item, dict):
                continue
            provider = item.get("provider") or item.get("type") or ""
            kind = str(provider.get("type", provider) if isinstance(provider, dict) else provider).upper()
            if kind and "LINKEDIN" not in kind:
                continue
            out.append({"id": item.get("id") or item.get("account_id") or "", "name": str(item.get("name", "")),
                        "provider_id": "", "username": "", "created_at": str(item.get("created_at", ""))})
        return out

    def account_status(self, account_id: str) -> str:
        """Unipile's status for the account: running | degraded | partial | errored | disconnected."""
        if not self.configured or not account_id:
            return ""
        return str((self._request("GET", f"/accounts/{account_id}") or {}).get("status", ""))

    def raw_accounts(self):
        """Unipile's unprocessed answer for GET /accounts (to debug)."""
        return self._request("GET", "/accounts")

    def hosted_auth_link(self, state: str, redirect_uri: str, expires_iso: str) -> str:
        """Secure Unipile page where a client logs in to their own LinkedIn.
        After login Unipile sends them to redirect_uri?account_id=...&state=..."""
        data = self._request("POST", "/auth/link", json={
            "providers": "linkedin",
            "expires_on": expires_iso,
            "redirect_uri": redirect_uri,
            "state": state,
        })
        return (data or {}).get("link", "")

    def create_webhook(self, url: str, description: str = "DCL AI Closer") -> dict:
        """Register one endpoint for all the events we use. Returns Unipile's answer (includes its signing secret)."""
        return self._request("POST", "/webhooks/endpoints/", service=True, json={
            "url": url, "trigger_events": WEBHOOK_EVENTS, "description": description,
        })

    def list_webhooks(self) -> list[dict]:
        return _items(self._request("GET", "/webhooks/endpoints", service=True))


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
