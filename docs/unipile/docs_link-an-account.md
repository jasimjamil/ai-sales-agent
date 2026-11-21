---
updatedAt: 2026-11-18T16:15:24.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Link an Account

To start using the API, the user must first authenticate with a provider. Once authenticated, the account is linked to Unipile, allowing you to interact with it through the API. There is a multiple way to link an account, let's review all of them to find which one is adapted to your use case.

# From Dashboard

For quick testing or manual setup, you can link accounts directly from the Dashboard — no coding required.

<br />

## Quick Authentication

Open **Accounts → Link Account → Quick Authentication**, choose a provider, and complete its authentication wizard. The quick link lasts 10 minutes. When started from the Accounts page, it returns you to that page after authentication.

This option is especially useful during development, when you need to:

* Quickly try out the API.
* Manually link accounts that are not tied to your users and don’t require special configuration.

<br />

## Advanced Authentication

Open **Accounts → Link Account → Advanced Authentication** to generate an authentication link with custom configuration. Follow [Advanced Authentication](https://developer.unipile.com/v2.0/docs/advanced-authentication) for the complete form, including providers, duration, return URL, Scope, proxy options, products, and permissions.

This is useful when you want to:

* Test more complex scenarios during development (e.g., proxies, provider-specific options, or custom OAuth settings) without writing code.
* Share a **one-time authentication link** with your users. If you do, you can redirect them to your app at the end of the flow.

<br />

<br />

***

# Programmatically

For integrating the linking process into your own product’s user experience. Authentication flows with providers are often complex. They can involve QR code scanning, 2FA (two-factor authentication), CAPTCHAs, browser cookies, and non-standard or undocumented APIs. This is notably the case for messaging providers such as WhatsApp and Telegram. To handle these workflows, Unipile provides two programmatic options.

<br />

## Hosted Authentication (Recommended)

This is the easiest and most robust option.

Unipile handles the entire authentication process—including login, 2FA, QR codes, and any provider-specific flows—through a **hosted interface**. This is the one you see when linking accounts from dashboard.

<br />

### How it works:

* Generate an **authentication link** via the API
* Redirect your user to that link
* Once the user completes authentication, their account is securely linked to Unipile and they are redirected to your application.

This approach is **secure, fast to implement**, and automatically handles edge cases and updates when provider flows change.

<Callout icon="📘" theme="info">
  To start implementing, read our [Hosted Authentication](https://developer.unipile.com/v2.0/docs/authenticate-with-hosted-auth) integration guide.
</Callout>

<br />

<br />

## Custom Authentication (Advanced)

Use this option if you want to embed the full authentication flow inside your app, with a custom UI and UX.

This flow is powered by **Auth Intents** and involves solving **checkpoints**—each representing a step in the authentication process (e.g. login, OTP, captcha, QR scan, etc.).

<br />

### How it works:

* Create an **Auth Intent** to start the flow
* You’ll receive checkpoint instructions from the API
* Guide the user through each checkpoint
* Once all checkpoints are solved, the account is linked

> This method gives you complete control over the flow, but requires more development effort and robust error handling.

<Callout icon="📘" theme="info">
  To start implementing, read our [Custom Authentication](https://developer.unipile.com/v2.0/docs/authenticate-with-custom-auth) integration guide.
</Callout>

<br />

<br />

***

# What Happens After Linking?

Open the account from the Dashboard Accounts list to inspect its status, history, metadata, proxy, and OAuth permissions. See [Manage Provider Accounts](https://developer.unipile.com/v2.0/docs/manage-provider-accounts).

Once an account is linked:

* It is immediately `running`: you can use API Methods and receive **real-time updates** without waiting for `account.status.running`.
* Subscribe to `account.add` to record the new account in your application. Read on [Realtime](https://developer.unipile.com/v2.0/docs/webhooks-introduction).
* If the connection is lost (e.g. expired session, password change), you’ll be notified and can prompt the user to re-authenticate. Read on [Connection Status](https://developer.unipile.com/v2.0/docs/status-lifecycle).
* If the provider is down, you'll be notified. Read on [Connection Status](https://developer.unipile.com/v2.0/docs/status-lifecycle).

<br />

> 📘 Successfully linking an account confirms that it is operational at that moment; it does not guarantee continuous provider connectivity. See [Building on third-party providers](https://developer.unipile.com/v2.0/docs/fundamentals#building-on-third-party-providers) for the expected failure model, and [Troubleshoot Connection Issues](https://developer.unipile.com/v2.0/docs/troubleshoot-connection-issues) when a linked account stops working.

<br />

<br />

***

# Account Linking Limitations

In some cases, Unipile may prevent an account from being linked at the end of the authentication process.

We recommend that your application **handles these cases gracefully** whether you're using a custom integration or Unipile's hosted authentication. This ensures a better user experience and allows you to manage edge cases appropriately across all scenarios.

<br />

## Duplicate Account

Within an [Application](https://developer.unipile.com/v2.0/docs/applications), Unipile checks for duplicate provider accounts **in the target [Scope](https://developer.unipile.com/v2.0/docs/scopes)**, or among unscoped accounts when no Scope is assigned:

| Linking context             | Accounts checked for a duplicate                                                                     |
| --------------------------- | ---------------------------------------------------------------------------------------------------- |
| Connecting to a Scope       | Accounts already connected in that same Scope                                                        |
| Connecting to another Scope | Accounts in the new target Scope; an existing connection in a different Scope does not block linking |
| Connecting without a Scope  | Other unscoped accounts in the Application; scoped accounts do not block linking                     |

The same provider account can therefore have separate connections in different Scopes, and a scoped connection can coexist with an unscoped connection. The check does not enforce uniqueness across the entire Application.

If a duplicate is found within the checked boundary, linking returns a 403 error with the type `api/already_exists` and the existing linked Account ID in `detail`.

**Response example**

```json
{
  "object": "Error",
  "title": "Account already exists",
  "type": "api/already_exists",
  "status": 403,
  "detail": "acc_1234567890",
  "req-id": 1
}
```

<br />

> 👍 How to handle this case
>
> This check is performed after the full authentication flow, once the provider identity has been verified. Before offering access to an existing connection, verify that the user is authorized to access it in your product. Provider authentication alone does not grant access to another tenant's connection. Keep each tenant's connection and access isolated.

### Enforcing One Tenant per Provider Identity

If your product requires a provider identity to belong to only one tenant across the Application, enforce that policy centrally in your backend. Scopes isolate access; they do not enforce this business rule.

Use the public Account fields returned by [Get an Account](https://developer.unipile.com/v2.0/reference/getaccount): `application_id`, `provider`, and `user_id` (the provider's user identifier). For example, maintain a server-side registry mapping that tuple to one tenant, with an atomic uniqueness check to handle concurrent linking attempts. The Unipile Account `id` identifies a connection, not the provider identity; do not use a display name as the identity key.

Keep any Service or global Account API Key used for Application-wide checks exclusively on your server. Never expose it to tenants or share an existing connection between tenants to resolve a conflict.

If your backend obtains the verified provider identity only after Hosted Auth completes, keep the new connection pending in your product until your ownership check passes. On conflict, reject it in your product and remove the newly created connection according to your policy. This is a check after linking: it does not prevent a duplicate connection from being created temporarily in Unipile.

<br />

## Account Limit Reached

Unipile prevents a new account from being linked when your organization has reached its account limit.
In this situation, the API returns a 409 error with the type `api/account_limit_reached`.

**Response example**

```json
{
  "object": "Error",
  "title": "Account limit reached",
  "type": "api/account_limit_reached",
  "status": 409,
  "detail": "Remove an existing account or increase the account limit in Billing & Usage before linking another account.",
  "req-id": 1
}
```

<br />

> 👍 How to handle this case
>
> **Remove an existing account or increase your account limit in Billing & Usage**, then retry linking the account.

<br />

## Restricted Account

Unipile may also restrict certain accounts from being linked — for example, in cases of **free trial abuse** or **policy violations**.
In this situation, the API returns a 403 error with the type `api/account_restricted` and detail as the reason and Provider ID.

**Response example**

```json
{
  "object": "Error",
  "title": "Account restricted",
  "type": "api/account_restricted",
  "status": 403,
  "detail": "reason",
  "req-id": 1
}
```

<br />

> 👍 How to handle this case
>
> When this occurs, it is recommended to **inform the user that the account cannot be linked** and optionally **guide them to support**. You may also choose to **notify your internal team for further review**. *Share with Unipile support the provider ID of concerned account to know more about the cause.*