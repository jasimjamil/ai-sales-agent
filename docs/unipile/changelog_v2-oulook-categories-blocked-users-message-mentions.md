---
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# v2.20261104.1 - Oulook categories, Blocked users, Message mentions

## ⭐️ New features & Improvements

<br />

### Methods

* *Instagram* — List inboxes and message requests, accept requests, rename chats, and change activity status.
* *LinkedIn, Instagram, Telegram, WhatsApp* — Block and unblock users with `blockUser` and `unblockUser`. User profiles also expose `is_blocked` where supported.
* *Microsoft* — List, create, and delete Outlook email categories; assign them to emails; and find emails by category.
* *WhatsApp* — Send native contact cards using vCard attachments.
* *WhatsApp* — Improved phone number resolution for contacts identified by WhatsApp LIDs.
* Message responses now include a `mentions` array. On supported providers, you can mention a participant using `@` followed by their user ID.

### Webhooks

* *LinkedIn, Instagram, Telegram, WhatsApp* — Subscribe to `blocked.new` events for changes to blocked users.
* *Microsoft* — Subscribe to `email.update` events when Outlook email categories change.

<br />

***

## 🐞 Bug fixes

<br />

### Authentication

* *Facebook, Instagram* — Fixed account connection and checkpoint handling in several login flows.
* *Google, Microsoft* — Improved recovery from temporary token refresh failures and insufficient permissions during reconnection.

### Methods

* *Google* — Fixed the `any_email` filter so it matches any specified address across sender and recipient fields.
* *Google* — Fixed errors when updating labels on sent Gmail messages.
* *IMAP* — Fixed folder creation and renaming responses, and respected `meta_only` when retrieving emails and threads.
* *IMAP* — Preserved sender and recipient display names when sending emails and saving drafts.
* *Instagram* — Fixed chat identifiers, reactions, and follower-list lookup for supported user identifiers.
* *LinkedIn* — Fixed incomplete Recruiter profiles, company follower counts, and the response for missing profiles.
* *WhatsApp* — Fixed the mapping of Business templates sent as interactive messages.

### Webhooks

* Fixed filtering and date formatting when listing webhook conversations.