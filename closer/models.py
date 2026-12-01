"""Database tables.

Client  = a DCL customer (e.g. Sara, who sells an AI course)
Lead    = a LinkedIn person the AI found for that client (e.g. Ali)
Message = every message in or out, plus connection invites
Report  = weekly report history
"""

import secrets
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base, utcnow

# Lead statuses, in pipeline order. Each maps to a GHL pipeline stage.
NEW = "new"                    # found + scored, not contacted yet
INVITED = "invited"            # connection request (with note) sent, waiting for accept
CONTACTED = "contacted"        # first message delivered in a chat
REPLIED = "replied"            # they wrote back
INTERESTED = "interested"      # they asked about price/details
LINK_SENT = "link_sent"        # checkout link sent
WON = "won"                    # bought
LOST = "lost"                  # said no / sequence finished without reply
OPTED_OUT = "opted_out"        # asked us to stop - never contact again
DISQUALIFIED = "disqualified"  # AI score too low

ACTIVE_CONVERSATION = {REPLIED, INTERESTED, LINK_SENT}
CLOSED = {WON, LOST, OPTED_OUT, DISQUALIFIED}

# GHL stage key for each status (stage ids live in Client.ghl_stage_ids)
STATUS_TO_STAGE = {
    NEW: "new_lead",
    INVITED: "contacted",
    CONTACTED: "contacted",
    REPLIED: "replied",
    INTERESTED: "interested",
    LINK_SENT: "link_sent",
    WON: "won",
    LOST: "lost",
    OPTED_OUT: "lost",
}

# Stage names to create in GHL (used to auto-detect stage ids)
GHL_STAGE_NAMES = {
    "new_lead": "New Lead",
    "contacted": "Contacted",
    "replied": "Replied",
    "interested": "Interested",
    "link_sent": "Link Sent",
    "won": "Won",
    "lost": "Lost",
}


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(200), default="")          # weekly report goes here
    active: Mapped[bool] = mapped_column(Boolean, default=False)
    live_since: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # first activation (guarantee)

    public_token: Mapped[str] = mapped_column(String(32), unique=True, default=lambda: secrets.token_urlsafe(16))

    # What they sell
    program_name: Mapped[str] = mapped_column(Text, default="")
    program_url: Mapped[str] = mapped_column(String(500), default="")
    offer: Mapped[str] = mapped_column(Text, default="")                 # description of the program/service
    price: Mapped[str] = mapped_column(Text, default="")                 # e.g. "$497" or a full sentence
    checkout_url: Mapped[str] = mapped_column(String(500), default="")
    ideal_buyer: Mapped[str] = mapped_column(Text, default="")           # who should buy
    # --- Lead finding ---
    search_keywords: Mapped[str] = mapped_column(Text, default="")       # comma separated: people + post searches
    search_urls: Mapped[str] = mapped_column(Text, default="")           # LinkedIn / Sales Navigator search URLs (one per line)
    topic_post_urls: Mapped[str] = mapped_column(Text, default="")       # specific posts whose engagers are leads
    creators: Mapped[str] = mapped_column(Text, default="")              # LinkedIn creators their buyers follow (URLs)
    exclude_keywords: Mapped[str] = mapped_column(Text, default="")      # skip headlines with these words (competitors...)
    # Only leads based here, comma separated LinkedIn location names (e.g. "United States, United Kingdom").
    # Used as LinkedIn's location filter in people searches; the AI also rejects profiles located elsewhere.
    target_locations: Mapped[str] = mapped_column(Text, default="", server_default="")
    linkedin_search_api: Mapped[str] = mapped_column(String(32), default="classic")  # or "sales_navigator"
    search_state: Mapped[dict] = mapped_column(JSON, default=dict)       # pagination cursors + used posts
    voice_samples: Mapped[str] = mapped_column(Text, default="")         # posts/messages written by the client
    extra_rules: Mapped[str] = mapped_column(Text, default="")           # anything the AI must/mustn't say
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")

    # Day-1 Buyer List ($47 add-on)
    buyer_list_ordered: Mapped[bool] = mapped_column(Boolean, default=False)
    buyer_list_done_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Other channels (replies via GHL Conversations)
    instagram_handle: Mapped[str] = mapped_column(String(200), default="")
    dcl_contact_id: Mapped[str] = mapped_column(String(200), default="")  # the client's contact in DCL's own GHL

    # LinkedIn (Unipile)
    unipile_account_id: Mapped[str] = mapped_column(String(200), default="")
    linkedin_status: Mapped[str] = mapped_column(String(32), default="unknown")  # ok | disconnected | unknown
    linkedin_status_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    linkedin_connected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # warm-up starts here
    linkedin_provider_id: Mapped[str] = mapped_column(String(200), default="")  # client's own LinkedIn id

    # GoHighLevel sub-account
    ghl_location_id: Mapped[str] = mapped_column(String(200), default="")
    ghl_token: Mapped[str] = mapped_column(String(500), default="")
    ghl_pipeline_name: Mapped[str] = mapped_column(String(200), default="DCL AI Closer")  # any pipeline works
    ghl_pipeline_id: Mapped[str] = mapped_column(String(200), default="")
    ghl_stage_ids: Mapped[dict] = mapped_column(JSON, default=dict)

    # Conversation flow: "sales" = the AI sells freely up to the checkout link; "script" = the client's fixed
    # message script (closer/script.py: note -> A -> B -> C video -> D, YES/NO hand-over, no payment links)
    flow: Mapped[str] = mapped_column(String(16), default="sales", server_default="sales")
    # Lead finding: "engaged" = buyers who engage with posts about the topic (commenters/likers - the default);
    # "sellers" = the buyers sell something themselves (e.g. course creators): profile searches first, post
    # AUTHORS only (no likers), and interest is scored from their active offer, not from engagement.
    lead_mode: Mapped[str] = mapped_column(String(16), default="engaged", server_default="engaged")
    script: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=dict)           # per-step templates; {} = default script
    demo_video_url: Mapped[str] = mapped_column(Text, default="", server_default="")  # video sent at step C

    # Warm-up length for this client's LinkedIn in days (None = WARMUP_DAYS; 0 = full daily limit from day 1,
    # when the client accepts that risk)
    warmup_days: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Optional per-client overrides of the global caps (0 = use global)
    daily_invite_cap: Mapped[int] = mapped_column(Integer, default=0)
    daily_message_cap: Mapped[int] = mapped_column(Integer, default=0)

    last_error: Mapped[str] = mapped_column(Text, default="")
    last_error_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    leads: Mapped[list["Lead"]] = relationship(back_populates="client")


class Lead(Base):
    __tablename__ = "leads"
    __table_args__ = (UniqueConstraint("client_id", "provider_id", name="uq_lead_client_provider"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
    token: Mapped[str] = mapped_column(String(32), unique=True, default=lambda: secrets.token_urlsafe(12))

    channel: Mapped[str] = mapped_column(String(16), default="linkedin")  # linkedin | instagram | facebook | email
    provider_id: Mapped[str] = mapped_column(String(200))                # LinkedIn member id, or "ghl:<contact id>"
    public_identifier: Mapped[str] = mapped_column(String(200), default="")
    name: Mapped[str] = mapped_column(String(200), default="")
    headline: Mapped[str] = mapped_column(Text, default="")
    location: Mapped[str] = mapped_column(Text, default="")
    profile_url: Mapped[str] = mapped_column(String(500), default="")
    source: Mapped[str] = mapped_column(Text, default="")                # "search: ai course", "commented on ..."
    source_type: Mapped[str] = mapped_column(String(32), default="")     # keyword_search | search_url | post_author |
                                                                         # post_comment | post_reaction | inbound
    on_buyer_list: Mapped[bool] = mapped_column(Boolean, default=False)  # found by the Day-1 Buyer List build
    intent_signal: Mapped[str] = mapped_column(Text, default="")         # what they wrote/did that shows interest
    about: Mapped[str] = mapped_column(Text, default="")                 # profile summary / current role
    angle: Mapped[str] = mapped_column(Text, default="")                 # AI's personal hook for the first message
    is_connected: Mapped[bool] = mapped_column(Boolean, default=False)   # 1st-degree connection

    score: Mapped[int] = mapped_column(Integer, default=0)
    score_reason: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default=NEW, index=True)
    paused: Mapped[bool] = mapped_column(Boolean, default=False)         # client took over manually
    is_test: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())  # owner's test lead:
                                                                         # real messages even while DRY_RUN=true
    needs_reply: Mapped[bool] = mapped_column(Boolean, default=False)    # inbound message waiting for an answer
    needs_human: Mapped[bool] = mapped_column(Boolean, default=False)    # AI escalated to the client

    chat_id: Mapped[str] = mapped_column(String(200), default="")
    followup_step: Mapped[int] = mapped_column(Integer, default=0)       # how many cold follow-ups sent
    warm_nudges: Mapped[int] = mapped_column(Integer, default=0)
    first_contact_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    connected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # Script flow: last step sent (note | A | B | C | D) and when
    script_step: Mapped[str] = mapped_column(String(8), default="", server_default="")
    script_step_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_outbound_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_inbound_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    link_clicks: Mapped[int] = mapped_column(Integer, default=0)

    ghl_contact_id: Mapped[str] = mapped_column(String(200), default="")
    ghl_opportunity_id: Mapped[str] = mapped_column(String(200), default="")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    client: Mapped[Client] = relationship(back_populates="leads")
    messages: Mapped[list["Message"]] = relationship(back_populates="lead", order_by="Message.id")


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id"), index=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
    direction: Mapped[str] = mapped_column(String(8))     # "out" or "in"
    # out: invite | opener | followup | nudge | reply | manual    in: inbound
    kind: Mapped[str] = mapped_column(String(16))
    text: Mapped[str] = mapped_column(Text)
    external_id: Mapped[str | None] = mapped_column(String(200), unique=True, nullable=True)  # webhook dedupe
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)

    lead: Mapped[Lead] = relationship(back_populates="messages")


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
    period_start: Mapped[datetime] = mapped_column(DateTime)
    period_end: Mapped[datetime] = mapped_column(DateTime)
    stats: Mapped[dict] = mapped_column(JSON, default=dict)
    summary: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Alert(Base):
    """Remembers when an alert was last sent, so the same problem doesn't email every 5 minutes."""

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(300), unique=True)
    last_sent_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    count: Mapped[int] = mapped_column(Integer, default=1)
