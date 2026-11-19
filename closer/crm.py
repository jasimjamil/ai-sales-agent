"""GoHighLevel (GHL) connection - API v2 (LeadConnector).

Our code writes into each client's GHL sub-account: contacts, notes, tags and the pipeline stage.
Every GHL endpoint used is in this one file. Check against the official docs
(https://highlevel.stoplight.io/docs/integrations) before going live.

Auth: a Private Integration token created in the client's sub-account
(Settings -> Private Integrations), with contacts + opportunities scopes.

GHL problems never stop the sales engine: errors are logged and the engine continues.
"""

import logging

import httpx

from .config import get_settings
from .models import GHL_STAGE_NAMES, STATUS_TO_STAGE, Client, Lead

log = logging.getLogger(__name__)

GHL_BASE = "https://services.leadconnectorhq.com"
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

    def detect_pipeline(self, pipeline_name: str = "DCL AI Closer") -> tuple[str, dict]:
        """Find the pipeline and map our stage keys to GHL stage ids by stage name."""
        pipelines = self.list_pipelines()
        chosen = next((p for p in pipelines if p.get("name", "").lower() == pipeline_name.lower()), None)
        if not chosen:
            names = ", ".join(p.get("name", "") for p in pipelines) or "none"
            raise CRMError(f"Pipeline '{pipeline_name}' not found in GHL. Found: {names}")
        # Match names ignoring case and extra spaces ("Link sent " == "Link Sent")
        by_name = {" ".join(s.get("name", "").split()).lower(): s.get("id") for s in chosen.get("stages", [])}
        stage_ids = {}
        for key, stage_name in GHL_STAGE_NAMES.items():
            if stage_name.lower() not in by_name:
                found = ", ".join(f"'{st.get('name', '')}'" for st in chosen.get("stages", [])) or "none"
                needed = ", ".join(f"'{n}'" for n in GHL_STAGE_NAMES.values())
                raise CRMError(f"Stage '{stage_name}' missing in pipeline '{pipeline_name}'.\n"
                               f"  Stages found:  {found}\n  Stages needed: {needed}")
            stage_ids[key] = by_name[stage_name.lower()]
        return chosen["id"], stage_ids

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
        self.add_note(lead, f"Found on LinkedIn ({lead.source}).\nHeadline: {lead.headline}\n"
                            + (f"Why now: {lead.intent_signal}\n" if lead.intent_signal else "")
                            + f"AI score: {lead.score}/10 - {lead.score_reason}\n"
                            + (f"Angle: {lead.angle}\n" if lead.angle else "")
                            + f"Profile: {lead.profile_url}")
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
            "name": f"{lead.name} (LinkedIn)",
            "pipelineStageId": stage_id,
            "status": "open",
            "contactId": lead.ghl_contact_id,
        })
        lead.ghl_opportunity_id = (data.get("opportunity") or {}).get("id", "")

    def move_stage(self, lead: Lead):
        """Move the lead's card to the stage that matches lead.status."""
        if self._skip(f"move {lead.name} -> {lead.status}") or not lead.ghl_opportunity_id:
            return
        stage_id = (self.client.ghl_stage_ids or {}).get(STATUS_TO_STAGE.get(lead.status, ""))
        if not stage_id:
            return
        body = {"pipelineStageId": stage_id}
        if lead.status == "won":
            body["status"] = "won"
        elif lead.status in ("lost", "opted_out"):
            body["status"] = "lost"
        self._request("PUT", f"/opportunities/{lead.ghl_opportunity_id}", json=body)

    def add_note(self, lead: Lead, text: str):
        if self._skip(f"note on {lead.name}") or not lead.ghl_contact_id:
            return
        self._request("POST", f"/contacts/{lead.ghl_contact_id}/notes", json={"body": text[:5000]})

    def send_message(self, lead: Lead, text: str, channel: str, subject: str = "") -> str:
        """Reply on Instagram or email through GHL Conversations (the client's connected channels)."""
        if self._skip(f"send {channel} message to {lead.name}") or not lead.ghl_contact_id:
            return ""
        if channel == "email":
            body = {"type": "Email", "contactId": lead.ghl_contact_id, "subject": subject or "Re: your message",
                    "html": text.replace("\n", "<br>"), "message": text}
        else:
            body = {"type": "IG", "contactId": lead.ghl_contact_id, "message": text}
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
