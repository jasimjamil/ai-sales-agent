"""GoHighLevel (GHL) connection - API v2 (LeadConnector).

Our code writes into each client's GHL sub-account: contacts, notes, tags and the pipeline stage.
Every GHL endpoint used is in this one file. Check against the official docs
(https://highlevel.stoplight.io/docs/integrations) before going live.

Auth: a Private Integration token created in the client's sub-account
(Settings -> Private Integrations), with contacts + opportunities scopes.

GHL problems never stop the sales engine: errors are logged and the engine continues.
"""

import logging
from datetime import datetime, timezone

import httpx

from .config import get_settings
from .models import STATUS_TO_STAGE, Client, Lead

log = logging.getLogger(__name__)

GHL_BASE = "https://services.leadconnectorhq.com"
DEFAULT_PIPELINE = "DCL AI Closer"

# Stage names we recognise for each step of the AI's process (first match wins).
# Lets the system work with the client's own pipelines, not only "DCL AI Closer".
STAGE_SYNONYMS = {
    "new_lead": ["new lead", "new leads", "new", "lead", "leads", "prospect", "prospects", "incoming", "inbox"],
    "contacted": ["contacted", "reached out", "outreach", "messaged", "attempted contact", "in contact", "connected"],
    "replied": ["replied", "responded", "response", "engaged", "conversation", "in conversation", "reply received"],
    "interested": ["interested", "qualified", "hot", "hot lead", "warm", "discovery", "negotiation", "booked"],
    "link_sent": ["link sent", "proposal sent", "offer sent", "checkout sent", "payment link sent", "quote sent",
                  "invoice sent", "proposal"],
    "won": ["won", "closed won", "customer", "customers", "paid", "purchased", "sold", "client", "enrolled"],
    "lost": ["lost", "closed lost", "not interested", "unqualified", "dead", "no response", "disqualified"],
}
STEP_ORDER = ["new_lead", "contacted", "replied", "interested", "link_sent", "won", "lost"]


def _norm(text) -> str:
    return " ".join(str(text or "").split()).lower()


def auto_map_stages(stages: list[dict], overrides: dict | None = None) -> tuple[dict, list]:
    """Map our steps to the pipeline's stages by name.

    - overrides: {"link_sent": "Proposal Sent"} picks a stage by hand
    - a missing middle step uses the previous step's stage (cards never move backwards)
    - Won/Lost don't need a stage: the card's status is set to won/lost instead
    Returns (stage_ids, human-readable report lines)."""
    by_name = {_norm(st.get("name")): st for st in stages}
    stage_ids, report, used = {}, [], set()
    for key in STEP_ORDER:
        chosen = None
        wanted = (overrides or {}).get(key)
        if wanted:
            chosen = by_name.get(_norm(wanted))
            if chosen is None:
                raise CRMError(f"Stage '{wanted}' (for {key}) not found. Stages: "
                               + ", ".join(f"'{st.get('name')}'" for st in stages))
        else:
            for synonym in STAGE_SYNONYMS[key]:
                st = by_name.get(synonym)
                if st and st.get("id") not in used:
                    chosen = st
                    break
        if chosen:
            stage_ids[key] = chosen["id"]
            used.add(chosen["id"])
            report.append(f"{key:<11} -> '{chosen.get('name')}'")
        elif key in ("won", "lost"):
            report.append(f"{key:<11} -> (no stage: card status set to {key})")
        else:
            previous = next((stage_ids[k] for k in reversed(STEP_ORDER[:STEP_ORDER.index(key)]) if k in stage_ids),
                            None)
            if previous is None and stages:
                previous = stages[0].get("id")  # nothing matched yet: start in the first stage
            if previous:
                stage_ids[key] = previous
                name = next((st.get("name") for st in stages if st.get("id") == previous), "?")
                report.append(f"{key:<11} -> '{name}' (no matching stage, stays here)")
    return stage_ids, report
GHL_VERSION = "2021-07-28"


class CRMError(Exception):
    pass


class GHLClient:
    def __init__(self, client: Client):
        self.client = client
        self.dry_run = get_settings().ghl_dry_run

    @property
    def configured(self) -> bool:
        return bool(self.client.ghl_token and self.client.ghl_location_id)

    def _request(self, method: str, path: str, **kwargs) -> dict:
        headers = {
            "Authorization": f"Bearer {self.client.ghl_token}",
            "Version": GHL_VERSION,
            "Accept": "application/json",
        }
        try:
            r = httpx.request(method, GHL_BASE + path, headers=headers, timeout=30, **kwargs)
        except httpx.HTTPError as e:
            raise CRMError(f"GHL connection error: {e}") from e
        if r.status_code >= 400:
            raise CRMError(f"GHL {method} {path} -> {r.status_code}: {r.text[:300]}")
        return r.json() if r.content else {}

    def _skip(self, what: str) -> bool:
        if not self.configured:
            log.debug("GHL not configured for client %s - skip %s", self.client.id, what)
            return True
        if self.dry_run:
            log.info("[DRY_RUN] GHL %s (client %s)", what, self.client.id)
            return True
        return False

    # ----- setup ---------------------------------------------------------
    def list_pipelines(self) -> list[dict]:
        data = self._request("GET", "/opportunities/pipelines", params={"locationId": self.client.ghl_location_id})
        return data.get("pipelines", [])

    def detect_pipeline(self, pipeline_name: str = "", overrides: dict | None = None) -> tuple[str, dict, list]:
        """Find the client's pipeline (any name) and map our steps to its stages.

        Works with the "DCL AI Closer" pipeline or any existing one (e.g. "Marketing Pipeline" with
        Qualified / Proposal Sent / Negotiation). Returns (pipeline_id, stage_ids, report_lines)."""
        pipeline_name = pipeline_name or self.client.ghl_pipeline_name or DEFAULT_PIPELINE
        pipelines = self.list_pipelines()
        chosen = next((p for p in pipelines if _norm(p.get("name")) == _norm(pipeline_name)), None)
        if not chosen:
            names = ", ".join(f"'{p.get('name', '')}'" for p in pipelines) or "none"
            raise CRMError(f"Pipeline '{pipeline_name}' not found in GHL. Pipelines in this sub-account: {names}")
        stage_ids, report = auto_map_stages(chosen.get("stages", []), overrides or {})
        return chosen["id"], stage_ids, report

    # ----- sync a lead ---------------------------------------------------
    def ensure_contact(self, lead: Lead) -> str:
        """Create the GHL contact (+ opportunity) for a lead once. Returns the contact id."""
        if lead.ghl_contact_id or self._skip(f"create contact {lead.name}"):
            return lead.ghl_contact_id
        first, _, last = (lead.name or "LinkedIn lead").partition(" ")
        data = self._request("POST", "/contacts/", json={
            "locationId": self.client.ghl_location_id,
            "firstName": first,
            "lastName": last,
            "name": lead.name,
            "website": lead.profile_url,
            "source": "DCL AI Closer - LinkedIn",
            "tags": ["linkedin-lead", "dcl-ai-closer"],
        })
        contact_id = (data.get("contact") or {}).get("id", "")
        lead.ghl_contact_id = contact_id
        self.add_note(lead, "NEW LEAD FOUND ON LINKEDIN\n"
                            f"• Who: {lead.name} - {lead.headline}\n"
                            f"• Found via: {lead.source}\n"
                            + (f"• Why now: {lead.intent_signal}\n" if lead.intent_signal else "")
                            + f"• AI score: {lead.score}/10 - {lead.score_reason}\n"
                            + (f"• Opening angle: {lead.angle}\n" if lead.angle else "")
                            + f"• Profile: {lead.profile_url}")
        self._create_opportunity(lead)
        return contact_id

    def ensure_opportunity(self, lead: Lead):
        """Card in the pipeline for a contact that already exists in GHL (Instagram/email leads)."""
        if lead.ghl_opportunity_id or self._skip(f"create card for {lead.name}"):
            return
        self._create_opportunity(lead)

    def _create_opportunity(self, lead: Lead):
        stage_id = (self.client.ghl_stage_ids or {}).get(STATUS_TO_STAGE.get(lead.status, "new_lead"))
        if not (self.client.ghl_pipeline_id and stage_id and lead.ghl_contact_id):
            return
        data = self._request("POST", "/opportunities/", json={
            "pipelineId": self.client.ghl_pipeline_id,
            "locationId": self.client.ghl_location_id,
            "name": f"{lead.name} ({(lead.channel or 'linkedin').title()})",
            "pipelineStageId": stage_id,
            "status": "open",
            "contactId": lead.ghl_contact_id,
        })
        lead.ghl_opportunity_id = (data.get("opportunity") or {}).get("id", "")

    def move_stage(self, lead: Lead, _retry: bool = True):
        """Move the lead's card to the stage that matches lead.status.
        Won/lost also set the card's status, so pipelines without Won/Lost stages work too."""
        if self._skip(f"move {lead.name} -> {lead.status}") or not lead.ghl_opportunity_id:
            return
        stage_id = (self.client.ghl_stage_ids or {}).get(STATUS_TO_STAGE.get(lead.status, ""))
        body = {}
        if stage_id:
            body["pipelineStageId"] = stage_id
        if lead.status == "won":
            body["status"] = "won"
        elif lead.status in ("lost", "opted_out"):
            body["status"] = "lost"
        if not body:
            return
        try:
            self._request("PUT", f"/opportunities/{lead.ghl_opportunity_id}", json=body)
        except CRMError as e:
            # The client may have renamed/deleted stages: re-read the pipeline once and retry.
            if _retry and stage_id and ("stage" in str(e).lower() or "-> 400" in str(e) or "-> 422" in str(e)):
                log.info("Stage update failed for client %s, re-reading pipeline: %s", self.client.id, e)
                self.client.ghl_pipeline_id, self.client.ghl_stage_ids, _ = self.detect_pipeline()
                return self.move_stage(lead, _retry=False)
            raise

    def add_note(self, lead: Lead, text: str):
        if self._skip(f"note on {lead.name}") or not lead.ghl_contact_id:
            return
        stamp = datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC")
        body = f"🤖 DCL AI Closer · {stamp}\n\n{text}"
        self._request("POST", f"/contacts/{lead.ghl_contact_id}/notes", json={"body": body[:5000]})

    def send_message(self, lead: Lead, text: str, channel: str, subject: str = "") -> str:
        """Reply on Instagram, Facebook Messenger or email through GHL Conversations (the client's channels)."""
        if self._skip(f"send {channel} message to {lead.name}") or not lead.ghl_contact_id:
            return ""
        if channel == "email":
            body = {"type": "Email", "contactId": lead.ghl_contact_id, "subject": subject or "Re: your message",
                    "html": text.replace("\n", "<br>"), "message": text}
        else:
            ghl_type = {"instagram": "IG", "facebook": "FB"}.get(channel, "IG")
            body = {"type": ghl_type, "contactId": lead.ghl_contact_id, "message": text}
        data = self._request("POST", "/conversations/messages", json=body)
        return data.get("messageId") or data.get("id") or ""

    def add_tags(self, lead: Lead, tags: list[str]):
        if self._skip(f"tags {tags} on {lead.name}") or not lead.ghl_contact_id:
            return
        self._request("POST", f"/contacts/{lead.ghl_contact_id}/tags", json={"tags": tags})


def dcl_note(contact_id: str, text: str):
    """Add a note to a client's contact in DCL's own GHL account (optional)."""
    from types import SimpleNamespace

    s = get_settings()
    if not (s.dcl_ghl_token and s.dcl_ghl_location_id and contact_id):
        return
    holder = SimpleNamespace(id=0, ghl_token=s.dcl_ghl_token, ghl_location_id=s.dcl_ghl_location_id)
    ghl = GHLClient(holder)  # type: ignore[arg-type]
    if not ghl.dry_run:
        ghl._request("POST", f"/contacts/{contact_id}/notes", json={"body": text})


def safe(fn, *args, **kwargs):
    """Run a GHL call; log and swallow errors so selling never stops because of the CRM."""
    try:
        return fn(*args, **kwargs)
    except Exception as e:  # noqa: BLE001
        log.warning("GHL sync failed (%s): %s", getattr(fn, "__name__", fn), e)
        return None
