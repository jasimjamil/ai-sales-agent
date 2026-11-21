---
updatedAt: 2026-11-13T16:12:39.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Hosted Authentication

Learn how to let your users authenticate to their accounts from your application using the Hosted Auth wizard.

To let your users authenticate to their accounts from your applications:

1. Create a route that users will visit to link a new account.
2. Create a callback route where your users will be redirected after their authentication.

<br />

<Image align="center" border={true} src="https://files.readme.io/95a76dc53c066e9c83423a28ef59d15c2575b66a153402c7b96d21e1e1d7ee0e-hosted_auth4.png" className="border" />

<br />

<br />

***

# Create Auth Link and redirect

To configure and share a link manually before implementing this backend flow, use [Advanced Authentication](https://developer.unipile.com/v2.0/docs/advanced-authentication) in the Dashboard.

Create a new route that can accept GET requests. This is where users should go if they want to link or reconnect an account.

The request body has two distinct variants:

| Link a new account          | Reconnect an existing account |
| :-------------------------- | :---------------------------- |
| Include `providers`         | Include `account_id`          |
| Do not include `account_id` | Do not include `providers`    |

<Callout icon="⚠️" theme="warn">
  **Do not combine these fields:** `providers` and `account_id` belong to two different payload variants. Use `providers` when linking a new account, or `account_id` when reconnecting an existing one.
</Callout>

Use a future `expires_on` timestamp appropriate for your session when running the cURL examples. The SDK examples create a link that expires in ten minutes.

## Link a new account

In this example:

1. It calls <Anchor label="Create Auth Link" target="_blank" href="ref:createauthlink">Create Auth Link</Anchor> using the `@unipile/sdk` package. Keep the API key on your server. The required parameters are:
   * The `providers` allowed to be linked.
   * The link session `expires_on` date (links have a limited lifetime).
   * The `redirect_uri` where the user returns after authentication.
2. Your route redirects the user to `data.link`, the generated URL pointing to Unipile's Hosted Auth wizard. The later SDK examples reuse `hosted_auth` and `request_options` from this setup.

<br />

```typescript Node.js
import { UnipileHostedAuth } from '@unipile/sdk';

const hosted_auth = new UnipileHostedAuth();
const request_options = {
  baseUrl: 'https://api.unipile.com',
  headers: { 'X-API-KEY': 'YOUR_ACCOUNT_API_KEY' },
};

// In your server's /link-account route:
const { data } = await hosted_auth.createAuthLink({
  ...request_options,
  throwOnError: true,
  body: {
    providers: '*',
    expires_on: new Date(Date.now() + 10 * 60_000).toISOString(),
    redirect_uri: 'https://myapp.com/link-account/callback',
  },
});

// Redirect the browser to data.link using your web framework.
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/auth/link \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "providers": "*",
  "redirect_uri": "https://myapp.com/link-account/callback",
  "expires_on": "2027-01-01T00:00:00.000Z"
}
'
```

## Reconnect an existing account

To reconnect or reconfigure an Account, send its Unipile `account_id` and omit `providers`.

```typescript Node.js
const { data } = await hosted_auth.createAuthLink({
  ...request_options,
  throwOnError: true,
  body: {
    account_id: 'acc_123456789',
    expires_on: new Date(Date.now() + 10 * 60_000).toISOString(),
    redirect_uri: 'https://myapp.com/link-account/callback',
  },
});

// Redirect the browser to data.link.
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/auth/link \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "account_id": "acc_123456789",
  "redirect_uri": "https://myapp.com/link-account/callback",
  "expires_on": "2027-01-01T00:00:00.000Z"
}
'
```

## Choose providers for a new account

Provider values are case-sensitive. Individual provider names are **lowercase only**; historical uppercase values such as `LINKEDIN` or `WHATSAPP` are invalid in V2. Wildcard category selectors are exceptions and must use the exact uppercase suffix shown below.

| Value                                                                                            | Hosted Auth selection                  |
| :----------------------------------------------------------------------------------------------- | :------------------------------------- |
| `*`                                                                                              | All providers                          |
| `*:EMAILS`                                                                                       | Providers supporting the Emails API    |
| `*:CALENDAR`                                                                                     | Providers supporting the Calendar API  |
| `*:MESSAGING`                                                                                    | Providers supporting the Messaging API |
| `*:SOCIAL`                                                                                       | Providers supporting the Social APIs   |
| `linkedin`, `whatsapp`, `google`, `outlook`, `imap`, `telegram`, `instagram`, `facebook`, `mock` | One specific provider                  |

You can pass one selector as a string, or an array of lowercase provider names when you want to offer a specific set:

```json
{
  "providers": ["linkedin", "whatsapp"]
}
```

<br />

<br />

***

# Connect with UniLogin

UniLogin lets users connect the LinkedIn, Instagram or Facebook account already signed in to their browser, through the UniLogin browser extension. The user approves the connection without entering a password or cookies, and your application only receives the Unipile account ID. The user can disconnect the account at any time from the UniLogin extension.

<Image src="https://files.readme.io/3c7148cdbf56c3b4c45d61778b41ad5f4543f2023fbd1721fbe035b8e257dde4-unilogin-install-v2.png" align="center" />

UniLogin is offered by default for LinkedIn, Instagram and Facebook, next to the other authentication methods. It is controlled by the `allow_methods` field of each provider's configuration:

| Provider  | Default `allow_methods`              |
| :-------- | :----------------------------------- |
| LinkedIn  | `credentials`, `unilogin`            |
| Instagram | `credentials`, `unilogin`            |
| Facebook  | `credentials`, `cookies`, `unilogin` |

```json
{
  "providers": "linkedin",
  "config": {
    "linkedin": {
      "allow_methods": ["unilogin"]
    }
  }
}
```

* To offer UniLogin only, set `allow_methods` to `["unilogin"]`, as in the example above.
* To hide it, omit `unilogin` from `allow_methods`.

If the extension isn't installed yet, the wizard guides the user through installing it for their browser (Chrome, Edge, Firefox or Safari). Reconnection links work the same way. Accounts linked with UniLogin have `connection_method` set to `unilogin`.

The label of the UniLogin tab can be renamed in the Dashboard, under **Hosted Auth Settings → Browser session tab label**.

<br />

<br />

***

# Handle the callback

Create a route that accepts GET requests at the `redirect_uri` supplied when generating the link. In the example below, `callback_url` is the complete incoming callback URL supplied by your web framework. Reuse the server-side `request_options` from link creation, and associate the result with the user who started the flow.

<br />

```typescript Node.js
import { UnipileAccounts } from '@unipile/sdk';

const accounts = new UnipileAccounts();

// In your server's callback route, construct callback_url from the request URL.
const callback = new URL(callback_url);
const error_type = callback.searchParams.get('error_type');

if (error_type) {
  // Handle the failure in your application; do not treat it as a successful link.
  throw new Error(error_type);
}

const account_id = callback.searchParams.get('account_id');
if (!account_id) throw new Error('Missing account_id');

const { data: account } = await accounts.getAccount({
  ...request_options,
  throwOnError: true,
  path: { account_id },
});

// Persist account.id, account.user_id, account.provider, account.name,
// and account.status for the user associated with this authentication flow.
```

On success, treat the callback query as a pointer to the Account, not as the complete source of truth:

1. Read `account_id` from the callback query.
2. Call `GET /v2/accounts/{account_id}` ([Get an Account](https://developer.unipile.com/v2.0/reference/getaccount)) with the same API Key that created the Hosted Auth link.
3. Store `id`, `user_id`, `provider`, `name`, and `status` from the returned Account.

Fetching the Account directly avoids ambiguity from list pagination and from several authentication flows completing at the same time.

<br />

## Successful link

If the account was successfully linked, the following parameters are given in the query:

| key          | description                                            |
| :----------- | :----------------------------------------------------- |
| `account_id` | ID of the linked account                               |
| `provider`   | Provider of the linked account                         |
| `state?`     | (Optional) State given as parameter on link generation |

<br />

## Handle errors

Errors addressed to the Account owner like "Invalid credentials" are handled and displayed inside the Hosted Auth.

But if a critical error that requires the generation of a new link occur during the authentication process, the error is given as parameters in the query:

| key            | description                                                                                                                |
| :------------- | :------------------------------------------------------------------------------------------------------------------------- |
| `error_type`   | Type of the error. See <Anchor label="Error responses" target="_blank" href="ref:error-responses">Error responses</Anchor> |
| `error_title`  | Title of the error                                                                                                         |
| `error_detail` | Detail of the error                                                                                                        |

As mentioned in <Anchor label="Accounts Linking Limitations" target="_blank" href="https://developer.unipile.com/v2.0/docs/link-an-account#account-linking-limitations">Accounts Linking Limitations</Anchor>, you should handle **Duplicate and Restricted Accounts** errors here.

<br />

***

# Customise appearance & branding

The Hosted Auth Wizard is pretty neutral to accommodate every app, but you can customise its appearance from **Configuration → Hosted auth** in the Dashboard. See [Hosted Auth Settings](https://developer.unipile.com/v2.0/docs/hosted-auth-settings) for the branding fields, preview, informational consent scopes, and footer links. Consent scopes shown in the wizard do not restrict API access.

<Image align="center" width="700px" src="https://files.readme.io/423800914a9d3320f5aac2c5eb0d3bae8efa68d3f0e4757784ef9b0c7ea807d9-hosted_auth_brand.png" />

<br />

<br />

<br />

***

# Configure proxy & location

You can use a custom proxy or a custom country on an automatic proxy as mentioned in the [Proxy guide](https://developer.unipile.com/v2.0/docs/proxies) by giving an individual configuration for each provider. Automatic proxy protection currently applies to LinkedIn, WhatsApp, Instagram.

* `config.{provider}.custom_proxy` to specify the configuration of a proxy to be used for accounts of the given provider
* `config.{provider}.auto_proxy_config` to specify the configuration of the automatic proxy assigned for accounts of the given provider, if it support automatic protection.

<br />

```typescript Node.js
const { data } = await hosted_auth.createAuthLink({
  ...request_options,
  throwOnError: true,
  body: {
    providers: '*',
    expires_on: new Date(Date.now() + 10 * 60_000).toISOString(),
    redirect_uri: 'https://myapp.com/link-account/callback',
    config: {
      google: {
        custom_proxy: { host: '1.1.1.1', port: 5100, protocol: 'https' },
      },
    },
  },
});
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/auth/link \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "config": {
    "google": {
      "custom_proxy": {
        "protocol": "https",
        "host": "1.1.1.1",
        "port": 5100
      }
    }
  },
  "providers": "*",
  "redirect_uri": "https://myapp.com/link-account/callback",
  "expires_on": "2030-12-31T23:59:59.999Z"
}
'
```

<br />

<br />

You can also let users choose their connection location or proxy configuration directly in the Hosted Authentication flow by setting:

* `config.global.allow_user_proxy_override = true` → shows a proxy configuration form

<Image align="center" src="https://files.readme.io/5b2f7e721c84ce50cfc3e0ae1a158a259ad86063ef750c8dfe7cf5a0419ecc02-Screenshot_2025-08-25_at_10.13.38.png" />

* `config.global.allow_user_country_override = true` → shows a country selection list **for providers that use automatic proxies** such as LinkedIn, WhatsApp, Instagram, and Facebook.

<Image align="center" src="https://files.readme.io/d1105f8d7ceb8353348598023441f441c887f779f6e4731c21dc6a8b411ec35b-Screenshot_2025-08-25_at_10.13.30.png" />

<br />

If either option is enabled, the corresponding field will appear at the bottom of authentication wizards.

<Image align="center" src="https://files.readme.io/bc69740f1d995f67014e692e0b75fd3ec65d006e4c7d45ba00d5592d59334cea-Screenshot_2025-08-25_at_10.13.07.png" />

<br />

Request example to generate an hosted authentication session with both options enabled:

```typescript Node.js
const { data } = await hosted_auth.createAuthLink({
  ...request_options,
  throwOnError: true,
  body: {
    providers: '*',
    expires_on: new Date(Date.now() + 10 * 60_000).toISOString(),
    redirect_uri: 'https://myapp.com/link-account/callback',
    config: {
      global: {
        allow_user_proxy_override: true,
        allow_user_country_override: true,
      },
    },
  },
});
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/auth/link \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "config": {
    "global": {
      "allow_user_proxy_override": true,
      "allow_user_country_override": true
    }
  },
  "providers": "*",
  "redirect_uri": "https://myapp.com/link-account/callback",
  "expires_on": "2030-12-31T23:59:59.999Z"
}
'
```

<br />

<Callout icon="📘" theme="info">
  For more details on **custom proxies**, **automatic proxies**, and the **lookup order** used to determine which proxy is applied, see our [Proxy guide](https://developer.unipile.com/v2.0/docs/proxies).
</Callout>

<br />

***

# Wait for Initial sync

> This section only matters for providers that support initial sync.

By default, **Hosted Authentication** redirects users to your application as soon as the authentication flow completes, without waiting for the [Initial Sync](https://developer.unipile.com/v2.0/docs/initial-sync)￼ to finish.

If your application requires complete historical data to function correctly, you have two options, as mentioned in the Initial Sync guide:

* Track the initial sync using webhooks, or
* Delay the redirection from Hosted Auth until the initial sync is completed.

To delay the redirection, set `config.global.wait_initial_sync` to `true`. When enabled, users will remain on a “sync in progress” screen until the initial sync finishes.

```json
{
  "config": {
    "global": {
      "wait_initial_sync": true
    }
  }
}
```

<br />

***

# Setup a custom domain

By default, your users will be redirected to <https://auth.unipile.com>. Follow this guide if you want to use your own domain instead (e.g. <https://auth.yourapp.com>).

<br />

### 1. Configure and enable the domain

Follow [Custom Domains](https://developer.unipile.com/v2.0/docs/custom-domains) to:

* Create a CNAME such as `auth.yourapp.com` pointing to `auth.unipile.com`
* Verify the domain for your organization
* Enable the verified domain for the application creating the Hosted Auth link

### 2. Generate links with the custom domain

Now, when using <Anchor label="Create Auth Link" target="_blank" href="ref:createauthlink">Create Auth Link</Anchor>, specify `domain`.

```typescript Node.js
const { data } = await hosted_auth.createAuthLink({
  ...request_options,
  throwOnError: true,
  body: {
    expires_on: new Date(Date.now() + 10 * 60_000).toISOString(),
    redirect_uri: 'https://myapp.com/callback',
    providers: '*',
    domain: 'auth.yourapp.com',
  },
});
```
```python
response = hosted_auth_api.create_auth_link(
  {
    'expires_on': '2030-12-31T23:59:59.999Z',
    'redirect_uri': 'https://myapp.com/callback',
    'providers': '*',
    'domain': 'auth.yourapp.com'
  }
)
```