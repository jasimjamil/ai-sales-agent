import os
import sys
from pathlib import Path

# Test settings must be set before closer.config is imported.
os.environ.update({
    "DRY_RUN": "true",
    "FAKE_AI": "true",
    "IGNORE_HOURS": "true",
    "RUN_SCHEDULER": "false",
    "UNIPILE_API_KEY": "",
    "ANTHROPIC_API_KEY": "",
    "WEBHOOK_SECRET": "test-secret",
    "ADMIN_API_KEY": "test-admin",
    "PUBLIC_BASE_URL": "https://closer.test",
})
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest  # noqa: E402

from closer import db  # noqa: E402
from closer.config import get_settings  # noqa: E402
from closer.engine import Engine  # noqa: E402
from closer.models import Client  # noqa: E402


class FakeCRM:
    """Records GHL calls instead of making them."""

    calls: list = []

    def __init__(self, client):
        self.client = client

    def ensure_contact(self, lead):
        if not lead.ghl_contact_id:
            lead.ghl_contact_id = f"ghl-{lead.id}"
            lead.ghl_opportunity_id = f"opp-{lead.id}"
            FakeCRM.calls.append(("contact", lead.name))
        return lead.ghl_contact_id

    def move_stage(self, lead):
        FakeCRM.calls.append(("stage", lead.name, lead.status))

    def add_note(self, lead, text):
        FakeCRM.calls.append(("note", lead.name, text))

    def add_tags(self, lead, tags):
        FakeCRM.calls.append(("tags", lead.name, tuple(tags)))


@pytest.fixture(autouse=True)
def fresh_db(tmp_path):
    s = get_settings()
    s.dry_run, s.fake_ai, s.ignore_hours = True, True, True
    s.client_config_file = ""  # don't apply the real config/clients.json to test databases
    db.reset_engine(f"sqlite:///{tmp_path / 'test.db'}")
    db.init_db()
    FakeCRM.calls = []
    yield


@pytest.fixture
def client_id():
    with db.session_scope() as s:
        c = Client(name="Sara Ahmed", active=True, offer="AI course", price="$497",
                   checkout_url="https://pay.example.com/ai", ideal_buyer="managers learning AI",
                   search_keywords="AI manager, learning AI", unipile_account_id="acc-1",
                   linkedin_provider_id="sara-self", timezone="UTC")
        s.add(c)
        s.flush()
        return c.id


@pytest.fixture
def engine():
    return Engine(crm_factory=FakeCRM, sleep=lambda _: None)
