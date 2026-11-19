"""Checks the exact request ClaudeBrain sends, without calling the API."""

from types import SimpleNamespace

import pytest

from closer.brain import BrainError, ClaudeBrain, ReplyDecision
from closer.models import Client, Lead


class FakeMessages:
    def __init__(self, response):
        self.response = response
        self.kwargs = None

    def parse(self, **kwargs):
        self.kwargs = kwargs
        return self.response


def make_brain(response):
    brain = ClaudeBrain.__new__(ClaudeBrain)
    import anthropic
    brain._anthropic = anthropic
    brain.model = "claude-opus-5-5"
    fake = FakeMessages(response)
    brain.client = SimpleNamespace(beta=SimpleNamespace(messages=fake))
    return brain, fake


def test_reply_request_shape():
    decision = ReplyDecision(intent="question", reply="Hi!", include_checkout_link=False, needs_human=False, human_reason="")
    brain, fake = make_brain(SimpleNamespace(stop_reason="end_turn", parsed_output=decision))
    client = Client(name="Sara", offer="AI course", voice_samples="hello")
    lead = Lead(name="Ali", headline="HR", status="replied")
    lead.messages = []
    assert brain.decide_reply(client, lead).reply == "Hi!"
    k = fake.kwargs
    assert k["model"] == "claude-opus-5-5"
    assert k["fallbacks"] == "default" and "server-side-fallback-2026-07-01" in k["betas"]
    assert k["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert "Sara" in k["system"][0]["text"]
    assert k["output_format"] is ReplyDecision
    assert "thinking" not in k  # Opus 5.5: thinking is always on; effort controls depth


def test_refusal_raises():
    brain, _ = make_brain(SimpleNamespace(stop_reason="refusal", parsed_output=None))
    lead = Lead(name="Ali", headline="HR", status="replied")
    lead.messages = []
    with pytest.raises(BrainError):
        brain.decide_reply(Client(name="Sara"), lead)
