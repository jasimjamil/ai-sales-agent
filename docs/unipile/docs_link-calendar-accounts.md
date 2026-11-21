---
updatedAt: 2026-11-13T16:23:32.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Link calendar accounts

Learn how to link calendar accounts with Unipile API.

Unipile supports **Google** and **Outlook** calendars. Based on the provider, the following account should be linked:

* Google Calendar : **Google** Account
* Outlook: **Microsoft Outlook** Account

<br />

# How does it work ?

Unipile offers a secure and user-friendly authentication flow via **OAuth**. Users are redirected to the official Google or Microsoft login pages, where they can grant your app permission to access their data.

This requires setting up OAuth in your app with the proper permission scopes. While configuring it for production takes some effort, the end result is a trusted flow where users can authenticate in just a few clicks.

Once you’ve completed account linking setup, we recommend [configuring OAuth for production](https://developer.unipile.com/v2.0/docs/configure-oauth).

> 📘 Unipile's Google OAuth application is included in the price
>
> **Using Unipile's Google OAuth application is included in the per-account price, with no extra fees.** You don't need to create your own Google Cloud project or go through Google's verification process to connect Gmail and Google Calendar accounts in production. Registering your own application is optional: it only replaces Unipile's name and logo on the consent screen with yours.

> 📘 **Note on email capabilities**
>
> If you want to use email capabilities, you can do so with the same linked account. There is no need to link it separately for email and for calendar. The **available capabilities depend on the permission scopes granted**, as described in the OAuth guides.

<br />

# Link with Hosted Authentication

To link calendar accounts using Hosted Authentication, follow the [Authenticate with Hosted Auth](https://developer.unipile.com/v2.0/docs/authenticate-with-hosted-auth) guide and specify `*:CALENDAR` as the `providers` when calling [Create Auth Link](https://developer.unipile.com/v2.0/reference/createauthlink).

**Server code**

```node Node.js
// ...

const response = await unipile
  .hostedAuth
  .createAuthLink({
    providers: "*:CALENDAR",
    expires_on: dayjs().add(10, 'minutes').toISOString()
    redirect_uri: "https://myapp.com/link-account/callback",
  });

// ...
```
```python Python
# ...

response = hosted_auth_api.create_auth_link(
    {
        "providers": "*:CALENDAR",
        "expires_on": "2025-05-05T00:00:00.000Z",
        "redirect_uri": "https://myapp.com/link-account/callback",
    }
)

# ...
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/auth/link \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "providers": "*:CALENDAR",
  "redirect_uri": "https://myapp.com/link-account/callback",
  "expires_on": "2025-05-05T00:00:00.000Z"
}
'
```

This will present users with the option to connect a calendar account through Google or Microsoft Outlook. Other Unipile-supported providers without calendars capabilities are hidden.

<br />

# Link with Custom Authentication

To build a custom authentication form for Google & Outlook Accounts, they must follow the [OAuth Flow](https://developer.unipile.com/v2.0/docs/oauth-flow).