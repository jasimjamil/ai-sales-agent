"""GHL pipelines: any pipeline name, any stage names, client edits."""

import pytest

from closer.crm import CRMError, GHLClient, auto_map_stages
from closer.models import Client, Lead

DCL = [{"id": i, "name": n} for i, n in [("s1", "New Lead"), ("s2", "Contacted"), ("s3", "Replied"),
                                          ("s4", "Interested"), ("s5", "Link Sent"), ("s6", "Won"), ("s7", "Lost")]]
MARKETING = [{"id": i, "name": n} for i, n in [("m1", "New Lead"), ("m2", "Contacted"), ("m3", "Qualified"),
                                                ("m4", "Proposal Sent"), ("m5", "Negotiation")]]


def test_dcl_pipeline_maps_exactly():
    ids, _ = auto_map_stages(DCL)
    assert ids == {"new_lead": "s1", "contacted": "s2", "replied": "s3", "interested": "s4",
                   "link_sent": "s5", "won": "s6", "lost": "s7"}


def test_clients_own_marketing_pipeline_works():
    ids, report = auto_map_stages(MARKETING)
    assert ids["new_lead"] == "m1" and ids["contacted"] == "m2"
    assert ids["replied"] == "m2"          # no "Replied" stage: card stays in Contacted
    assert ids["interested"] == "m3"       # Qualified
    assert ids["link_sent"] == "m4"        # Proposal Sent
    assert "won" not in ids and "lost" not in ids  # handled by the card status instead
    assert any("no stage: card status" in line for line in report)


def test_manual_override_and_bad_override():
    ids, _ = auto_map_stages(MARKETING, {"interested": "Negotiation"})
    assert ids["interested"] == "m5"
    with pytest.raises(CRMError):
        auto_map_stages(MARKETING, {"link_sent": "Does Not Exist"})


def test_spaces_and_capitals_ignored():
    ids, _ = auto_map_stages([{"id": "x", "name": "  new   LEAD "}, {"id": "y", "name": "LINK sent"}])
    assert ids["new_lead"] == "x" and ids["link_sent"] == "y"


class RecordingGHL(GHLClient):
    def __init__(self, client, fail_first=False):
        super().__init__(client)
        self.dry_run = False
        self.calls = []
        self.fail_first = fail_first

    def _request(self, method, path, **kwargs):
        self.calls.append((method, path, kwargs.get("json")))
        if method == "PUT" and self.fail_first:
            self.fail_first = False
            raise CRMError("GHL PUT -> 400: pipelineStageId invalid")
        if path.startswith("/opportunities/pipelines"):
            return {"pipelines": [{"id": "pipe-2", "name": "Marketing Pipeline", "stages": MARKETING}]}
        return {}


def make(stage_ids):
    c = Client(id=1, ghl_token="t", ghl_location_id="loc", ghl_pipeline_id="pipe-2",
               ghl_pipeline_name="Marketing Pipeline", ghl_stage_ids=stage_ids)
    lead = Lead(name="Ali", ghl_contact_id="c1", ghl_opportunity_id="o1", status="won")
    return c, lead


def test_won_without_won_stage_sets_card_status():
    c, lead = make(auto_map_stages(MARKETING)[0])
    ghl = RecordingGHL(c)
    ghl.move_stage(lead)
    assert ghl.calls[-1] == ("PUT", "/opportunities/o1", {"status": "won"})


def test_stage_renamed_by_client_is_re_read_and_retried():
    c, lead = make({"interested": "old-deleted-stage"})
    lead.status = "interested"
    ghl = RecordingGHL(c, fail_first=True)
    ghl.move_stage(lead)
    assert c.ghl_stage_ids["interested"] == "m3"  # re-read from GHL
    assert ghl.calls[-1] == ("PUT", "/opportunities/o1", {"pipelineStageId": "m3"})


def test_notes_have_a_clear_header():
    c, lead = make({})
    ghl = RecordingGHL(c)
    ghl.add_note(lead, "AI sent first message")
    body = ghl.calls[-1][2]["body"]
    assert body.startswith("🤖 DCL AI Closer ·") and body.endswith("AI sent first message")
