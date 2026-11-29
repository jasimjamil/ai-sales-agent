"""All settings come from environment variables (or a .env file).

Copy .env.example to .env and fill it in. Every setting has a safe default,
so the system runs in test mode (DRY_RUN + FAKE_AI) with no keys at all.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Safety switches -------------------------------------------------
    # DRY_RUN=true: nothing is sent on LinkedIn (no invites, no messages); actions are only logged.
    dry_run: bool = True
    # GHL_DRY_RUN=true: also don't write to GoHighLevel. Default false, so in test mode you can
    # already see real leads appear in GHL while nothing is sent to anyone on LinkedIn.
    ghl_dry_run: bool = False
    # FAKE_AI=true: use canned AI answers instead of calling Claude (no API key needed).
    fake_ai: bool = False
    # IGNORE_HOURS=true: skip working/quiet hours (only for testing and demos!)
    ignore_hours: bool = False

    # --- Database --------------------------------------------------------
    # SQLite for local testing. In production use Postgres, e.g.
    # postgresql+psycopg://user:pass@host:5432/dbname
    database_url: str = "sqlite:///./closer.db"

    # --- Claude (Anthropic) ---------------------------------------------
    anthropic_api_key: str = ""
    claude_model: str = "claude-opus-5-5"

    # --- Unipile (LinkedIn) ---------------------------------------------
    # The API address shown in your Unipile dashboard, e.g. "https://api.unipile.com/v2/"
    # (older accounts show a DSN like "api8.unipile.com:13851" - both work)
    unipile_dsn: str = ""
    unipile_api_key: str = ""
    # Unipile "Service Key" (dashboard: API Keys > Service Keys). Only needed to register the webhook
    # (closer.cli unipile-webhook); account API keys are refused there. Keep it on your Mac only.
    unipile_service_key: str = ""
    # Optional: the signing secret Unipile shows for the webhook endpoint (extra check on every delivery)
    unipile_webhook_secret: str = ""

    # --- Public URL of this server (for tracking links and webhooks) ----
    public_base_url: str = "http://localhost:8000"
    # Shared secret that every incoming webhook must carry (?secret=... or X-Webhook-Secret header)
    webhook_secret: str = "change-me"
    # Secret for the admin API (X-Admin-Key header)
    admin_api_key: str = "change-me-too"

    # --- DCL's own GHL account (where the onboarding form lives) -------
    # Optional: used to add the client's "Connect LinkedIn" link as a note on their contact.
    dcl_ghl_token: str = ""
    dcl_ghl_location_id: str = ""

    # --- Email (weekly reports, connect links) via Resend ----------------
    resend_api_key: str = ""
    alert_email: str = ""            # DCL's email: problems (LinkedIn disconnected, job errors) are sent here
    # WhatsApp alerts to DCL's owner (YES leads, daily report, problems) via CallMeBot (free, for your own number):
    # phone with country code (e.g. +40712345678) and the API key CallMeBot sends you on WhatsApp.
    whatsapp_alert_phone: str = ""
    callmebot_api_key: str = ""
    report_from_email: str = "DCL AI Closer <reports@example.com>"

    # --- LinkedIn safety limits (per LinkedIn account, per day) ---------
    daily_invite_cap: int = 20
    weekly_invite_cap: int = 100     # LinkedIn watches weekly invitations too (rolling 7 days)
    # 0 = spread the day's requests/messages over the whole working day (safest).
    # N = send the day's quota within about N hours after work starts (outreach runs every 15 min).
    # The daily/weekly caps and the random 45-180 s pauses between sends stay the same.
    outreach_hours: int = 0
    daily_message_cap: int = 50      # cold messages: openers + follow-ups
    daily_reply_cap: int = 150       # replies to people who wrote back
    # Warm-up: a newly connected LinkedIn account starts low and reaches the full caps after WARMUP_DAYS
    warmup_days: int = 28
    daily_report_hour: int = 20
    # Client settings applied on every server start (see closer/client_config.py); "" = off
    client_config_file: str = "config/clients.json"      # script-flow clients get a daily numbers email at this local hour
    warmup_start_invites: int = 5
    warmup_start_messages: int = 10
    work_start_hour: int = 8         # local time of the client
    work_end_hour: int = 19
    work_days: str = "0,1,2,3,4"     # Monday=0 ... Sunday=6
    # Replies to people who wrote to us go out 24/7 (the sales page promises it).
    # Set REPLY_24_7=false to hold replies during the quiet hours below.
    reply_24_7: bool = True
    quiet_start_hour: int = 23       # only used when REPLY_24_7=false

    quiet_end_hour: int = 7
    reply_delay_min_seconds: int = 20
    reply_delay_max_seconds: int = 55

    # --- Lead finding -----------------------------------------------------
    # Send the first message inside the connection request note (needs LinkedIn Premium for
    # unlimited notes). If false: plain invite, first message is sent after they accept.
    invite_with_note: bool = True
    # LinkedIn's limit for a connection-request note: 200 characters on normal accounts (300 with Premium)
    invite_note_max_chars: int = 200
    min_lead_score: int = 7          # 1-10; leads below this are skipped
    leads_to_score_per_day: int = 60 # per client, keeps AI cost under control
    search_page_size: int = 25       # profiles per people search page
    posts_per_keyword: int = 5       # recent topic posts to mine per keyword per day
    use_post_search: bool = True     # find people who post/comment about the topic (strongest signal)
    use_reactions: bool = True       # also collect people who liked topic posts
    enrich_profiles_per_day: int = 15  # read full profiles of the best candidates before scoring (paced)
    backlog_days: int = 3            # stop searching when this many days of leads are already waiting
    creator_posts_per_day: int = 3   # recent posts per creator the client's buyers follow
    buyer_list_size: int = 300       # the $47 Day-1 Buyer List add-on
    buyer_list_max_rounds: int = 12  # search rounds while building the list
    # Headlines containing these words are skipped before any AI call (comma separated)
    global_exclude_keywords: str = "recruiter,talent acquisition,looking for work,open to work,seeking opportunities,student,intern"
    followup_days: str = "2,4,7,10,14"
    warm_nudge_after_days: int = 3   # nudge people who replied and then went quiet
    max_warm_nudges: int = 2

    @property
    def followup_schedule(self) -> list[int]:
        return [int(x) for x in self.followup_days.split(",") if x.strip()]

    @property
    def work_day_list(self) -> list[int]:
        return [int(x) for x in self.work_days.split(",") if x.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
