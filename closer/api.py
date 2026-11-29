"""Web server: webhooks from Unipile + GHL, checkout tracking link, admin API.

Start locally:  uvicorn closer.api:app --reload
"""

import hashlib
import hmac
import html
import json
import logging
import os
import re
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import func, select, text

from .config import get_settings
from .crm import CRMError, GHLClient, dcl_note, safe
from .db import init_db, session_scope
from .engine import Engine, InboundMessage
from .linkedin import LinkedInError
from .models import CLOSED, Client, Lead

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("closer.api")

_engine: Engine | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = Engine()
    return _engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    from .client_config import apply_client_config

    for line in apply_client_config():  # config/clients.json -> database, on every deploy
        log.info("Client settings applied: %s", line)
    scheduler = None
    if os.getenv("RUN_SCHEDULER", "true").lower() == "true":
        from .jobs import build_scheduler

        scheduler = build_scheduler(get_engine())
        scheduler.start()
        log.info("Scheduler started. DRY_RUN=%s", get_settings().dry_run)
    yield
    if scheduler:
        scheduler.shutdown(wait=False)


app = FastAPI(title="DCL AI Closer", lifespan=lifespan)
_MEDIA = Path(__file__).resolve().parent.parent / "media"
if _MEDIA.is_dir():  # demo videos (fallback link when LinkedIn refuses the attachment)
    app.mount("/media", StaticFiles(directory=str(_MEDIA)), name="media")


# ------------------------------------------------------------------ security
def check_webhook_secret(request: Request, x_webhook_secret: str | None = Header(default=None)):
    secret = x_webhook_secret or request.query_params.get("secret")
    if secret != get_settings().webhook_secret:
        raise HTTPException(status_code=401, detail="bad webhook secret")


def check_admin(x_admin_key: str | None = Header(default=None)):
    if x_admin_key != get_settings().admin_api_key:
        raise HTTPException(status_code=401, detail="bad admin key")


# ------------------------------------------------------------------ public
@app.get("/", response_class=HTMLResponse)
def home():
    return ("<h2>DCL AI Closer is running</h2><p>This is the AI's server - there is nothing to do here. "
            "Leads and conversations are in GoHighLevel.</p><p><a href='/health'>Health check</a></p>")


@app.get("/health")
def health():
    """Server + database check. Railway uses this to decide if a new deploy is healthy."""
    s = get_settings()
    try:
        with session_scope() as session:
            session.execute(text("SELECT 1"))
            clients = session.execute(select(func.count(Client.id))).scalar_one()
        database = "ok"
    except Exception as e:  # noqa: BLE001
        log.error("Health check: database error: %s", e)
        return JSONResponse(status_code=503, content={"ok": False, "database": f"error: {str(e)[:200]}"})
    return {"ok": True, "database": database, "clients": clients, "dry_run": s.dry_run, "fake_ai": s.fake_ai}


@app.get("/go/{token}")
def checkout_redirect(token: str):
    """Tracking link sent to leads. Counts the click, then redirects to the client's checkout page."""
    url = get_engine().record_click(token)
    if not url:
        raise HTTPException(status_code=404, detail="link not found")
    return RedirectResponse(url, status_code=302)


@app.get("/linkedin-connected", response_class=HTMLResponse)
def linkedin_connected(account_id: str = "", state: str = "", error_type: str = ""):
    """Unipile sends the client here after they log in: ?account_id=acc_...&state=<their token>."""
    if error_type:
        return HTMLResponse(f"<h2>LinkedIn was not connected</h2><p>Reason: {html.escape(error_type)}. "
                            "Please open your link again, or reply to our email for a new one.</p>", status_code=400)
    if account_id and state:
        with session_scope() as session:
            client = session.execute(select(Client).where(Client.public_token == state)).scalar_one_or_none()
            if client:
                client.unipile_account_id = account_id
                get_engine().set_linkedin_status(client, "ok")
                log.info("Client %s connected LinkedIn account %s", client.id, account_id)
    return "<h2>LinkedIn connected!</h2><p>You can close this page. Your AI Closer will start within 24 hours.</p>"


# ------------------------------------------------------------------ Unipile webhooks (API v2 events)
def _verify_unipile_signature(raw: bytes, header: str | None) -> bool:
    """Optional extra check: Unipile signs each delivery (unipile-signature: t=...,v0=HMAC-SHA256)."""
    secret = get_settings().unipile_webhook_secret
    if not secret:
        return True  # not configured: the ?secret= in the URL still protects the endpoint
    try:
        parts = dict(part.split("=", 1) for part in (header or "").split(","))
        expected = hmac.new(secret.encode(), f"{parts['t']}.".encode() + raw, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, parts.get("v0", ""))
    except (KeyError, ValueError):
        return False


def _event_account_id(event: dict, payload: dict) -> str:
    account = event.get("account")
    return (event.get("account_id") or (account.get("id") if isinstance(account, dict) else "")
            or payload.get("account_id") or "")


def _process_unipile_event(event: dict):
    """Runs after the webhook has answered (Unipile only waits 5 seconds)."""
    engine = get_engine()
    etype = event.get("type") or event.get("event") or ""
    payload = event.get("payload") if isinstance(event.get("payload"), dict) else {}
    account_id = _event_account_id(event, payload)

    if etype == "message.new":
        if payload.get("is_event") or not (payload.get("text") or "").strip():
            return
        msg = InboundMessage(
            account_id=account_id,
            chat_id=payload.get("chat_id", ""),
            sender_provider_id=payload.get("sender_id", ""),
            text=payload.get("text", ""),
            message_id=payload.get("id", ""),
            from_self=bool(payload.get("is_sender")),
        )
        lead_id, message_id = engine.handle_inbound(msg)
        if lead_id:
            engine.respond_to_lead(lead_id, message_id)  # waits ~20-55 s, then answers
    elif etype == "relation.new":
        user = payload.get("user") if isinstance(payload.get("user"), dict) else payload
        provider_id = user.get("id") or payload.get("user_id") or ""
        if provider_id:
            engine.handle_accepted(account_id, provider_id)
    elif etype in ("account.status.running", "account.reconnect", "account.add"):
        engine.set_linkedin_status_by_account(account_id, "ok")
    elif etype in ("account.status.disconnected", "account.status.errored", "account.remove"):
        reason = payload.get("reason") or etype
        engine.set_linkedin_status_by_account(account_id, "disconnected", f"Unipile: {reason}")


@app.post("/webhooks/unipile", dependencies=[Depends(check_webhook_secret)])
async def unipile_webhook(request: Request, background: BackgroundTasks):
    raw = await request.body()
    if not _verify_unipile_signature(raw, request.headers.get("unipile-signature")):
        raise HTTPException(status_code=401, detail="bad signature")
    try:
        event = json.loads(raw or b"{}")
    except ValueError:
        raise HTTPException(status_code=400, detail="invalid JSON") from None
    if not isinstance(event, dict):
        raise HTTPException(status_code=400, detail="invalid event")
    background.add_task(_process_unipile_event, event)
    return {"ok": True, "received": event.get("type") or event.get("event") or "unknown"}


# ------------------------------------------------------------------ GHL workflow webhooks
def _yes(value) -> bool:
    return str(value or "").strip().lower() in ("yes", "true", "1", "on", "checked", "y")


def _apply_setup_form(client: Client, data: dict):
    """Map the 'You're in' setup form (and the checkout) onto the client's settings."""
    def get(*keys):
        for k in keys:
            if data.get(k):
                return str(data[k]).strip()
        return ""

    if get("name", "full_name"):
        client.name = get("name", "full_name")
    for field, keys in {
        "email": ("email",), "program_name": ("program_name",), "program_url": ("program_url",),
        "price": ("price", "program_price"), "checkout_url": ("checkout_url", "checkout_link"),
        "voice_samples": ("voice_samples", "posts"), "instagram_handle": ("instagram", "instagram_handle"),
        "timezone": ("timezone",), "search_urls": ("search_urls",), "topic_post_urls": ("topic_post_urls",),
        "exclude_keywords": ("exclude_keywords",), "extra_rules": ("extra_rules",),
    }.items():
        if get(*keys):
            setattr(client, field, get(*keys))

    teaches = get("teaches", "what_it_teaches")
    if teaches or get("offer"):
        client.offer = get("offer") or (
            f"{client.program_name or 'The program'}: {teaches}"
            + (f" Program page: {client.program_url}" if client.program_url else ""))
    job_titles = get("job_titles", "who_is_it_for")
    if job_titles or get("ideal_buyer"):
        client.ideal_buyer = get("ideal_buyer") or f"Professionals with these roles: {job_titles}."

    # "3-5 creators or topics your buyers follow": LinkedIn URLs -> creators, the rest -> topic keywords
    creators, topics = [], []
    for item in re.split(r"[,\n]", get("creators_topics", "creators")):
        item = item.strip()
        if item:
            (creators if ("linkedin.com/in/" in item or item.startswith("@")) else topics).append(item)
    if creators:
        client.creators = ", ".join(creators)
    keywords = topics + ([get("search_keywords")] if get("search_keywords") else [])
    if keywords:
        client.search_keywords = ", ".join(keywords)
    tags = data.get("tags") or ""
    tags = ",".join(tags) if isinstance(tags, list) else str(tags)
    if (_yes(data.get("buyer_list")) or _yes(data.get("day1_buyer_list"))
            or "buyer-list" in tags.lower() or "buyer-list" in str(data.get("buyer_list", "")).lower()):
        client.buyer_list_ordered = True  # $47 Day-1 Buyer List bought (field "yes" or contact tag "buyer-list")


def _send_connect_link(client: Client):
    s = get_settings()
    link = f"{s.public_base_url.rstrip('/')}/connect/{client.public_token}"
    text = (f"Hi {client.name.split()[0] if client.name else ''},\n\nLast step: connect your LinkedIn so your "
            f"AI Closer can start. It takes 1 minute:\n{link}\n\n- DCL AI Closer")
    safe(dcl_note, client.dcl_contact_id, f"Connect LinkedIn link for this client: {link}")
    if s.resend_api_key and client.email:
        try:
            httpx.post("https://api.resend.com/emails", timeout=30,
                       headers={"Authorization": f"Bearer {s.resend_api_key}"},
                       json={"from": s.report_from_email, "to": [client.email],
                             "subject": "Connect your LinkedIn - your AI Closer is almost live",
                             "text": text}).raise_for_status()
        except httpx.HTTPError as e:
            log.warning("Connect-link email failed for client %s: %s", client.id, e)
    return link


@app.post("/webhooks/ghl", dependencies=[Depends(check_webhook_secret)])
async def ghl_webhook(request: Request, background: BackgroundTasks):
    """Called by GHL workflows (Webhook action). Put ?event=... in the URL.

    From DCL's own GHL account (the client is identified by contact id / email):
      onboard   checkout or setup form submitted -> client created/updated (inactive until DCL activates)
      cancel    subscription cancelled           -> client deactivated

    From a client's sub-account (identified by its location id):
      inbound   someone wrote on Instagram or email (&channel=instagram|email) -> the AI replies via GHL
      won       card moved to Won                -> lead marked as sale
      pause     tag 'pause-ai' added             -> AI stops for this lead
      resume    tag 'pause-ai' / 'needs-human' removed -> AI continues
    """
    payload = await request.json()
    custom = payload.get("customData") or {}
    data = {**payload, **custom}
    event = request.query_params.get("event") or data.get("event", "")
    location_id = (payload.get("location") or {}).get("id") or data.get("location_id", "")
    contact_id = data.get("contact_id") or data.get("contactId") or ""

    if event in ("onboard", "cancel"):
        with session_scope() as session:
            client = None
            if contact_id:
                client = session.execute(select(Client).where(Client.dcl_contact_id == contact_id)).scalar_one_or_none()
            if client is None and data.get("email"):
                client = session.execute(select(Client).where(Client.email == str(data["email"]).strip())
                                         ).scalars().first()
            if event == "cancel":
                if client is None:
                    raise HTTPException(status_code=404, detail="unknown client")
                client.active = False
                return {"ok": True, "client_id": client.id, "active": False}
            is_new = client is None
            if is_new:
                client = Client(name="New client", dcl_contact_id=contact_id)
                session.add(client)
            if contact_id and not client.dcl_contact_id:
                client.dcl_contact_id = contact_id
            _apply_setup_form(client, data)
            session.flush()
            link = _send_connect_link(client) if (is_new or not client.unipile_account_id) else ""
            return {"ok": True, "client_id": client.id, "active": client.active, "connect_linkedin_url": link,
                    "buyer_list_ordered": client.buyer_list_ordered}

    if event == "inbound":
        message = data.get("message")
        text = message.get("body", "") if isinstance(message, dict) else str(message or data.get("body", ""))
        channel = request.query_params.get("channel") or data.get("channel", "instagram")
        name = data.get("full_name") or " ".join(x for x in (data.get("first_name"), data.get("last_name")) if x)
        engine = get_engine()
        lead_id, message_id = engine.handle_ghl_inbound(location_id, contact_id, text, channel, name,
                                                        str(data.get("message_id") or ""))
        if lead_id:
            background.add_task(engine.respond_to_lead, lead_id, message_id)
        return {"ok": True, "lead_id": lead_id}

    with session_scope() as session:
        client = session.execute(select(Client).where(Client.ghl_location_id == location_id)).scalar_one_or_none() \
            if location_id else None
        if client is None:
            raise HTTPException(status_code=404, detail="unknown GHL location")
        lead = session.execute(
            select(Lead).where(Lead.client_id == client.id, Lead.ghl_contact_id == contact_id)
        ).scalar_one_or_none()
        if lead is None:
            raise HTTPException(status_code=404, detail="unknown contact")
        if event == "won":
            lead.status = "won"
        elif event == "pause":
            lead.paused = True
        elif event == "resume":
            lead.paused = False
            lead.needs_human = False
        else:
            return {"ok": True, "ignored": event}
        return {"ok": True, "lead_id": lead.id, "event": event}


@app.get("/connect/{token}")
def connect_linkedin(token: str):
    """The client's personal 'Connect LinkedIn' button: opens Unipile's secure LinkedIn login."""
    s = get_settings()
    with session_scope() as session:
        client = session.execute(select(Client).where(Client.public_token == token)).scalar_one_or_none()
        if client is None:
            raise HTTPException(404, "link not found")
    expires = (datetime.now(timezone.utc) + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    try:
        url = get_engine().li.hosted_auth_link(state=token, redirect_uri=f"{s.public_base_url.rstrip('/')}/linkedin-connected",
                                               expires_iso=expires)
    except LinkedInError as e:
        log.warning("Connect link failed: %s", e)
        return HTMLResponse("<h2>Something went wrong</h2><p>Please try again in a few minutes or contact DCL.</p>",
                            status_code=503)
    return RedirectResponse(url, status_code=302)


# ------------------------------------------------------------------ admin API (for DCL)
class ClientIn(BaseModel):
    name: str
    program_name: str = ""
    program_url: str = ""
    creators: str = ""
    instagram_handle: str = ""
    buyer_list_ordered: bool = False
    email: str = ""
    offer: str = ""
    price: str = ""
    checkout_url: str = ""
    ideal_buyer: str = ""
    search_keywords: str = ""
    search_urls: str = ""
    topic_post_urls: str = ""
    exclude_keywords: str = ""
    linkedin_search_api: str = "classic"
    voice_samples: str = ""
    extra_rules: str = ""
    timezone: str = "UTC"
    unipile_account_id: str = ""
    linkedin_provider_id: str = ""
    ghl_location_id: str = ""
    ghl_token: str = ""
    active: bool = False


def _client_out(c: Client) -> dict:
    return {"id": c.id, "name": c.name, "active": c.active, "email": c.email, "timezone": c.timezone,
            "linkedin_connected": bool(c.unipile_account_id), "ghl_connected": bool(c.ghl_token and c.ghl_location_id),
            "ghl_pipeline_ready": bool(c.ghl_pipeline_id and c.ghl_stage_ids)}


@app.get("/admin/clients", dependencies=[Depends(check_admin)])
def list_clients():
    with session_scope() as session:
        return [_client_out(c) for c in session.execute(select(Client).order_by(Client.id)).scalars()]


@app.post("/admin/clients", dependencies=[Depends(check_admin)])
def create_client(body: ClientIn):
    with session_scope() as session:
        c = Client(**body.model_dump())
        session.add(c)
        session.flush()
        return _client_out(c)


@app.patch("/admin/clients/{client_id}", dependencies=[Depends(check_admin)])
def update_client(client_id: int, body: dict):
    allowed = set(ClientIn.model_fields) | {"daily_invite_cap", "daily_message_cap"}
    with session_scope() as session:
        c = session.get(Client, client_id)
        if not c:
            raise HTTPException(404, "client not found")
        for k, v in body.items():
            if k in allowed:
                setattr(c, k, v)
        return _client_out(c)


@app.post("/admin/clients/{client_id}/ghl-pipeline", dependencies=[Depends(check_admin)])
def detect_ghl_pipeline(client_id: int, pipeline_name: str = "DCL AI Closer"):
    """Reads the client's GHL pipeline and saves the stage ids."""
    with session_scope() as session:
        c = session.get(Client, client_id)
        if not c:
            raise HTTPException(404, "client not found")
        try:
            c.ghl_pipeline_id, c.ghl_stage_ids, report = GHLClient(c).detect_pipeline(pipeline_name)
            c.ghl_pipeline_name = pipeline_name
        except CRMError as e:
            raise HTTPException(400, str(e)) from e
        return {"pipeline_id": c.ghl_pipeline_id, "stages": c.ghl_stage_ids, "mapping": report}


@app.post("/admin/clients/{client_id}/linkedin-link", dependencies=[Depends(check_admin)])
def linkedin_link(client_id: int):
    """The client's personal Connect LinkedIn link (opens Unipile's secure login when clicked)."""
    with session_scope() as session:
        c = session.get(Client, client_id)
        if not c:
            raise HTTPException(404, "client not found")
        return {"url": f"{get_settings().public_base_url.rstrip('/')}/connect/{c.public_token}"}


@app.get("/admin/clients/{client_id}/stats", dependencies=[Depends(check_admin)])
def client_stats(client_id: int, days: int = 7):
    with session_scope() as session:
        c = session.get(Client, client_id)
        if not c:
            raise HTTPException(404, "client not found")
        return get_engine().client_stats(session, c, days)


@app.get("/admin/clients/{client_id}/leads", dependencies=[Depends(check_admin)])
def client_leads(client_id: int, status: str | None = None, limit: int = 50):
    with session_scope() as session:
        q = select(Lead).where(Lead.client_id == client_id)
        if status:
            q = q.where(Lead.status == status)
        leads = session.execute(q.order_by(Lead.updated_at.desc()).limit(limit)).scalars()
        return [{"id": lead.id, "name": lead.name, "headline": lead.headline, "status": lead.status,
                 "score": lead.score, "needs_human": lead.needs_human, "paused": lead.paused,
                 "open": lead.status not in CLOSED} for lead in leads]


JOBS = {"find_leads", "send_outreach", "run_followups", "weekly_report", "build_buyer_list"}


@app.post("/admin/jobs/{job}", dependencies=[Depends(check_admin)])
def run_job(job: str, client_id: int, background: BackgroundTasks):
    """Run a job now (for testing), e.g. POST /admin/jobs/find_leads?client_id=1"""
    if job not in JOBS:
        raise HTTPException(400, f"job must be one of {sorted(JOBS)}")
    background.add_task(getattr(get_engine(), job), client_id)
    return {"ok": True, "started": job}
