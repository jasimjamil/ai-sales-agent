---
updatedAt: 2026-11-18T16:15:24.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Configure a webhook

Learn how to configure a new webhook and start receiving events in your app.

<Callout icon="📘" theme="info">
  This guide covers the programmatic integration approach. If you are using **n8n**, **Make.com** or **Zappier**, refer to the guide specific to your platform in [Automation tools](https://developer.unipile.com/v2.0/docs/automation-tools).
</Callout>

<br />

To start receiving webhook events in your app, create and register a webhook endpoint:

1. Create a webhook endpoint handler to receive event data POST requests.
2. Register your endpoint within Unipile using the Dashboard or the API
3. Test that your webhook endpoint is working properly
4. Secure your webhook endpoint to avoid malicious requests
5. [Debug and replay event deliveries](https://developer.unipile.com/v2.0/docs/test-debug-webhooks) using the Dashboard
6. Deploy your webhook endpoint to production
7. Register a new endpoint within Unipile with the production URL

<br />

***

# Create a handler

In your local application, create a new route that can accept POST requests. This endpoint function must be setup to:

* Handles POST requests with a JSON payload containing an Event object
* Returns a successful status code (`2xx`) in less than 5 seconds, before any complex logic that could cause a timeout.

If the endpoint does not return a successful status code (`2xx`) within 5 seconds—either because it returns an error or times out—the delivery is considered failed. Unipile retries the delivery after 2 seconds, then again after 12 seconds.

<br />

**Example endpoint**

```javascript Node.js + Express
// This example uses Express to receive webhooks
const express = require('express');
const app = express();

app.post('/endpoint', (request, response) => {
  const event = request.body;

  // Handle the event
  switch (event.type) {
    case 'message.new':
      const message = event.payload;
      // Then define and call a method to handle the ingestion of new messages.
      // handleNewMessage(message);
      break;
    default:
      console.log(`Unhandled event type ${event.type}`);
  }

  // Return a response to acknowledge receipt of the event
  response.json({ received: true });
});

app.listen(8000, () => console.log('Running on port 8000'));
```

<br />

***

# Register your endpoint

Register your endpoint within Unipile using the Dashboard.

<br />

## Forward events to a local endpoint

If you want to test an endpoint present on your local application, giving an URL with a `localhost` domain won't work. You must create a tunnel from a publicly available domain to your `localhost` server using a tool like [Ngrok](https://ngrok.com/download).\
For exemple : `https://8507-176-168-183-166.ngrok-free.app/endpoint`

<br />

## Register using the Dashboard

To register a new webhook endpoint :

1. Open the Webhooks tab in Dashboard.
2. Click **Add endpoint**.
3. Provide the **Endpoint URL** for Unipile to send events to. Use the domain provided by [Ngrok](https://ngrok.com/download) for local testing or your production application domain.
4. (Optional) Describe the purpose of the webhook endpoint.
5. (Optional) By default, events from all linked accounts are sent to your endpoint. You can restrict this by selecting a specific set of accounts that should emit events. This requires the accounts to be linked before creating the endpoint. You can later update this list using [Update a Webhook Endpoint](https://developer.unipile.com/v2.0/reference/updatewebhookendpoint).
6. Select [Event types](https://developer.unipile.com/v2.0/reference/event-types-1) that you want to send to the webhook endpoint.
7. Click **Add endpoint**.

<br />

<Image align="center" src="https://files.readme.io/1c145c201bc2d30d25d33b294f6347cd548b3008f326634a54fc407386c4a450-Screenshot_2026-03-17_at_17.10.56.png" />

<br />

***

# Secure your endpoint

To make sure an incoming webhook was sent by Unipile and was not modified in transit, verify the `unipile-signature` header using your webhook secret.

You can find the secret for each webhook endpoint in the Unipile dashboard. It is also returned by the webhook endpoint API.

<br />

## Signature header

Unipile sends a signature in the `unipile-signature` HTTP header:

```http
unipile-signature: t=1710662400,v0=0123456789abcdef...
```

The header contains:

* `t`: Unix timestamp in seconds;
* `v0`: HMAC SHA-256 signature encoded as a hexadecimal string.

<br />

## How to verify the signature

Compute the expected signature with HMAC SHA-256 using this format:

```text
signed_payload = `${timestamp}.${raw_body}`
signature = HMAC_SHA256(endpoint_secret, signed_payload).hex()
```

The value sent by Unipile is:

```text
t=${timestamp},v0=${signature}
```

<br />

## Verification flow

1. Read the `unipile-signature` header.
2. Extract `t` and `v0`.
3. Read the raw HTTP request body exactly as received.
4. Recompute `HMAC_SHA256(secret, "${t}.${rawBody}")`.
5. Compare your computed signature with `v0` using a constant-time comparison.
6. Reject the request if the signatures do not match.
7. Optionally reject requests whose timestamp is too old.

<br />

## Use the raw request body

You must verify the signature against the raw request body, not against a parsed JSON object serialized again.

These changes can break verification:

* changing whitespace;
* reordering JSON keys;
* changing escaping;
* parsing and reserializing the body before verification.

Recommended flow:

1. capture the raw body;
2. verify the signature;
3. parse the JSON only after the signature is valid.

<br />

```javascript Node.js + Express
const crypto = require('crypto');
const express = require('express');

const app = express();
// Secret from dashboard
const endpointSecret = process.env.UNIPILE_WEBHOOK_SECRET;

app.post('/endpoint', express.raw({ type: 'application/json' }), (request, response) => {
  const signatureHeader = request.get('unipile-signature');

  if (!endpointSecret || !signatureHeader) {
    return response.status(400).send('Missing secret or signature header');
  }

  const parts = Object.fromEntries(
    signatureHeader.split(',').map((part) => {
      const [key, value] = part.split('=');
      return [key, value];
    }),
  );

  const timestamp = parts.t;
  const receivedSignature = parts.v0;

  if (!timestamp || !receivedSignature) {
    return response.status(400).send('Invalid signature header');
  }

  const rawBody = request.body.toString('utf8');
  const signedPayload = `${timestamp}.${rawBody}`;
  const expectedSignature = crypto.createHmac('sha256', endpointSecret).update(signedPayload).digest('hex');

  const isValidSignature =
    receivedSignature.length === expectedSignature.length &&
    crypto.timingSafeEqual(Buffer.from(receivedSignature), Buffer.from(expectedSignature));

  if (!isValidSignature) {
    return response.status(400).send('Invalid signature');
  }

  const maxAgeInSeconds = 300;
  const ageInSeconds = Math.abs(Math.floor(Date.now() / 1000) - Number(timestamp));

  if (!Number.isFinite(Number(timestamp)) || ageInSeconds > maxAgeInSeconds) {
    return response.status(400).send('Expired signature');
  }

  const event = JSON.parse(rawBody);

  switch (event.type) {
    case 'message.new': {
      const message = event.payload;
      // handleNewMessage(message);
      break;
    }
    default:
      console.log(`Unhandled event type ${event.type}`);
  }

  response.json({ received: true });
});

app.listen(8000, () => console.log('Running on port 8000'));
```

<br />

***

# Deploy to production

When everything is working, push your handler code to production. Then, register a new endpoint, select the same events, but provide your production app endpoint URL.

# Manage an existing endpoint

Open **Webhooks**, select the endpoint, and use its actions menu to update its URL, description, account selection, or event subscriptions. With the default all-accounts selection, new accounts in the application are included. An explicit account selection targets only those selected accounts; update it when you want to add more.

You can also enable, disable, or delete an endpoint from its menu. See [Test and Debug Webhooks](https://developer.unipile.com/v2.0/docs/test-debug-webhooks) for those actions, delivery searches, timing measurements, retention, and replay.