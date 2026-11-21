---
updatedAt: 2026-11-18T16:15:24.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Provider Accounts

Accounts & Providers are a fundamental part of Unipile, here is the starting point to learn everything about them.

<br />

<Image align="center" border={false} src="https://files.readme.io/f519bcb66a4662a90a0c85965b9b5af236b4235c4f6e9cd1a1afa505a8bd7ffc-providers.png" />

<br />

# Overview

A **Provider Account** (or simply "Account") is a user account from a provider platform (like LinkedIn, Gmail, WhatsApp, etc.) that has been linked to Unipile. Once linked, you can interact with that account through Unipile's unified API to access messages, emails, posts, calendar events, and other resources.

Provider Accounts are the foundation of Unipile—before you can use any API methods or receive real-time events, you need to link at least one account.

You can view and manage linked accounts from the [Dashboard](https://developer.unipile.com/v2.0/docs/manage-provider-accounts) or using the [Accounts API](https://developer.unipile.com/v2.0/reference/listaccounts).

<br />

## How it works

1. **Link an account**: Your users authenticate with their provider through Unipile's authentication flows
2. **Account is connected**: Once authenticated, the account is linked to your Application and becomes available via the API
3. **Use the API**: You can now call API methods to read, write, and update resources from that account
4. **Receive real-time updates**: Configure webhooks to receive notifications when events occur on the account

<br />

> 📘 A connection is a dynamic state, not a permanent guarantee. Read [Building on third-party providers](https://developer.unipile.com/v2.0/docs/fundamentals#building-on-third-party-providers) before designing your account lifecycle and recovery experience.

<br />

***

# Next Steps

The following guides walk you through linking accounts, managing authentication, and handling account lifecycle:

<Cards columns={2}>
  <Card title="Link an Account" href="https://developer.unipile.com/v2.0/docs/link-an-account" icon="fa-user-lock" iconColor="#3bb98b">
    Find the best option to link an account
  </Card>

  <Card title="Connection Status" href="https://developer.unipile.com/v2.0/docs/status-lifecycle" icon="fa-wifi" iconColor="#3bb98b">
    Monitor connection and session status
  </Card>

  <Card title="Troubleshoot Connection Issues" href="https://developer.unipile.com/v2.0/docs/troubleshoot-connection-issues" icon="fa-screwdriver-wrench" iconColor="#3bb98b">
    Diagnose unavailable accounts, failed operations, and interrupted events
  </Card>

  <Card title="Proxies" href="https://developer.unipile.com/v2.0/docs/proxies" icon="fa-shield-check" iconColor="#3bb98b">
    Configure custom proxies and locations
  </Card>

  <Card title="Initial Sync" href="https://developer.unipile.com/v2.0/docs/initial-sync" icon="fa-arrows-rotate" iconColor="#3bb98b">
    Ensure provider data is fully synced
  </Card>
  <Card title="Advanced Authentication" href="https://developer.unipile.com/v2.0/docs/advanced-authentication" icon="fa-sliders" iconColor="#3bb98b">
    Generate customized connection and reconnection links
  </Card>

  <Card title="Manage Provider Accounts" href="https://developer.unipile.com/v2.0/docs/manage-provider-accounts" icon="fa-gear" iconColor="#3bb98b">
    Use account details, history, metadata, Scopes, and proxy controls
  </Card>
</Cards>

<br />

<br />