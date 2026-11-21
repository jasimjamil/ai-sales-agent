---
updatedAt: 2026-11-18T16:15:24.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Introduction to webhooks

Use webhooks to notify your application about realtime events in connected accounts.

# What is a webhook ?

Unipile uses webhooks to push real-time notifications about any event that occur on connected accounts.

Webhooks uses HTTPS POST requests to the URL of your choice, delivering a JSON Payload containing data about the event.

You can use webhooks to do things like :

* **Ingest** new content and resources updates (Messages, Posts, Comments, Reactions, Emails, Folders, ...)
* **Warn your users** if their account get disconnected
* **Track** opened and clicked sent emails

<br />

Provider-derived events depend on the provider connection. If that connection is interrupted, those events can pause until connectivity is restored. Listen for account status events, read [Building on third-party providers](https://developer.unipile.com/v2.0/docs/fundamentals#building-on-third-party-providers) when designing synchronization, and use [Troubleshoot Connection Issues](https://developer.unipile.com/v2.0/docs/troubleshoot-connection-issues) when events stop unexpectedly.

<br />

> 📘 Event types
>
> Find all supported event types in [Features Availability](https://developer.unipile.com/v2.0/docs/list-provider-features) and [Event types](https://developer.unipile.com/v2.0/reference/event-types-1).

<br />

***

# Terminology

A Webhook is made of three components:

* **Webhook Endpoints**, which are the URLs where data is sent
* **Events**, which are the provider events that triggers webhooks. Read more about [Event types](https://developer.unipile.com/v2.0/reference/event-types-1).
* **Webhook Conversations**, which are the delivery attempt of the event payload to the endpoint. You can [monitor logs](https://developer.unipile.com/v2.0/docs/configure-a-webhook#debugging) of conversations from the dashboard.