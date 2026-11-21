---
updatedAt: 2026-09-17T13:53:49.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Link accounts

Learn how to link an Instagram account with Unipile API.

# How does it work ?

To link an Instagram account with Unipile, you can offer users two authentication methods:

* **Using credentials** (username & password) - A dedicated Instagram session is created for Unipile. If Instagram invalidates the session or requires authentication again, the account status changes to `disconnected` (🟡 Authentication required).
* **Using cookies** (`sessionid`) - The session is shared from an existing browser session where the cookie was collected. If the user logs out from that browser or the cookie expires, the account will become `disconnected` (🟡 Authentication required).

<br />

# Link with Hosted Authentication

To link Instagram accounts using Hosted Authentication, follow the [Authenticate with Hosted Auth](https://developer.unipile.com/v2.0/docs/authenticate-with-hosted-auth) guide.

At the **Create Auth Link** step:

* Set `instagram` as the `providers`.
* By default, Hosted Authentication only displays the credentials method. To also allow the cookies method, include it in the `allow_methods` field of the Instagram configuration.

**Server code**

```node Node.js
// ...

const response = await unipile
  .hostedAuth
  .createAuthLink({
    providers: "instagram",
    expires_on: dayjs().add(10, 'minutes').toISOString()
    redirect_uri: "https://myapp.com/link-account/callback",
    config: {
      instagram: {
        allow_methods: ["credentials", "cookies"],
      }
    }
  });

// ...
```
```python Python
# ...

response = hosted_auth_api.create_auth_link(
    {
        "providers": "instagram",
        "expires_on": "2025-05-05T00:00:00.000Z",
        "redirect_uri": "https://myapp.com/link-account/callback",
        "config": {
            "instagram": {
                "allow_methods": ["credentials", "cookies"],
            }
        },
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
  "providers": "instagram",
  "redirect_uri": "https://myapp.com/link-account/callback",
  "expires_on": "2025-05-05T00:00:00.000Z",
  "config": {
    "instagram": {
      "allow_methods": ["credentials", "cookies"]
    }
  }
}
'
```

<br />

# Link with Custom Authentication

To build a custom authentication wizard for Instagram accounts, follow the [Credentials Flow](https://developer.unipile.com/v2.0/docs/credentials-flow) guide.

**Client code**

```typescript
const data = await startAuthIntent({
  provider: "instagram",
  credentials: {
    username,
    password,
  },
});
```

To let users authenticate with cookies, create a form that takes the `sessionid` cookie. Then, forward that value instead of the username and password.

**Client code**

```typescript
const data = await startAuthIntent({
  provider: "instagram",
  credentials: {
    sessionid,
  },
});
```