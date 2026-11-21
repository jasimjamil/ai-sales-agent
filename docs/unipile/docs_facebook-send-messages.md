---
updatedAt: 2026-10-30T17:15:29.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Send messages

Learn how to send, edit, forward, and delete messages on Facebook using Unipile API.

> 👍 Recommendations
>
> Incorporate realistic delays between outbound messages to mimic human behavior and reduce provider-side anti-spam triggers.

> 📘 A successful response does not prove delivery
>
> A `200` response means that the message was accepted, not that Facebook delivered it. To confirm delivery, wait for the matching [message.new](https://developer.unipile.com/v2.0/reference/event-types-1#messagenew) webhook event.

<br />

# Start a new conversation

To start a conversation, use [Start a Chat](https://developer.unipile.com/v2.0/reference/startchat) and pass the ID of a person or a Page in `users_ids`.

```node
const { data } = await messagingApi.startChat({
  path: {
    account_id: "acc_123456789",
  },
  body: {
    users_ids: "100001234567890",
    text: "This is the first message in the chat",
  },
});
```
```python
chat = messaging_api.start_chat(
    "acc_123456789",
    {
        "users_ids": "100001234567890",
        "text": "This is the first message in the chat",
    },
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/acc_123456789/chats/send \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "users_ids": "100001234567890",
  "text": "This is the first message in the chat"
}
'
```

If Facebook does not allow the account to message this person, the request fails with `provider/access_restricted`.

A [Facebook Page](https://developer.unipile.com/v2.0/docs/facebook-pages) can't start a conversation: it can only reply in its existing chats.

<br />

# Send a message in a conversation

To send a message in an existing chat, use [Send a Message](https://developer.unipile.com/v2.0/reference/sendmessage). See [Retrieve chats & messages](https://developer.unipile.com/v2.0/docs/facebook-retrieve-chats-messages) to find chat IDs. Use the `PAGE_<page_id>_<thread_key>` ID of a chat to reply as a Page.

```node
const { data } = await messagingApi.sendMessage({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
  },
  body: {
    text: "Hello, world!",
  },
});
```
```python
message = messaging_api.send_message(
    "chat_id",
    "acc_123456789",
    {"text": "Hello, world!"},
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/acc_123456789/chats/chat_id/messages/send \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "text": "Hello, world!"
}
'
```

<br />

# Send attachments

To send files, include them in the `attachments` array of [Send a Message](https://developer.unipile.com/v2.0/reference/sendmessage). For large files, prefer [multipart](https://developer.unipile.com/v2.0/reference/api-usage#sending-files).

On encrypted chats, each file is sent as a separate message, and the response gives the ID of the last one.

```node
const imageFile = await readFile("image.png");

const { data } = await messagingApi.sendMessage({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
  },
  body: {
    text: "",
    attachments: [
      {
        content: imageFile.toString("base64"),
        content_type: "image/png",
        filename: "image.png",
      },
    ],
  },
});
```
```python
import base64

with open("image.png", "rb") as f:
    image_file = base64.b64encode(f.read()).decode("utf-8")

message = messaging_api.send_message(
    "chat_id",
    "acc_123456789",
    {
        "text": "",
        "attachments": [
            {
                "content": image_file,
                "content_type": "image/png",
                "filename": "image.png",
            },
        ],
    },
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/acc_123456789/chats/chat_id/messages/send \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "text": "",
  "attachments": [
    {
      "content": "base64",
      "content_type": "image/png",
      "filename": "image.png"
    }
  ]
}
'
```

<br />

# Edit a message

To edit a message, use [Modify a Message](https://developer.unipile.com/v2.0/reference/modifymessage).

```node
const { data } = await messagingApi.modifyMessage({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
    message_id: "message_id",
  },
  body: {
    text: "Updated message text",
  },
});
```
```python
message = messaging_api.modify_message(
    "chat_id",
    "message_id",
    "acc_123456789",
    {"text": "Updated message text"},
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/acc_123456789/chats/chat_id/messages/message_id/modify \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "text": "Updated message text"
}
'
```

<br />

# Forward a message

To forward a message, use [Forward a Message](https://developer.unipile.com/v2.0/reference/forwardmessage) and provide the destination chat in `chat_id`.

Forwarding a message with attachments or without text from an unencrypted chat to an encrypted one returns `501 api/not_implemented`.

```node
const { data } = await messagingApi.forwardMessage({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
    message_id: "message_id",
  },
  body: {
    chat_id: "destination_chat_id",
  },
});
```
```python
message = messaging_api.forward_message(
    "chat_id",
    "message_id",
    "acc_123456789",
    {"chat_id": "destination_chat_id"},
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/acc_123456789/chats/chat_id/messages/message_id/forward \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "chat_id": "destination_chat_id"
}
'
```

<br />

# Delete a message

To delete a message, use [Delete a Message](https://developer.unipile.com/v2.0/reference/deletemessage). A Facebook Page can't delete its messages.

```node
await messagingApi.deleteMessage({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
    message_id: "message_id",
  },
});
```
```python
messaging_api.delete_message(
    "chat_id",
    "message_id",
    "acc_123456789",
)
```
```curl
curl --request DELETE \
     --url https://api.unipile.com/v2/acc_123456789/chats/chat_id/messages/message_id \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json'
```

<br />

# Be notified about edited and deleted messages

To be notified, set up a Webhook that listens for [message.update](https://developer.unipile.com/v2.0/reference/event-types-1#messageupdate) and [message.delete](https://developer.unipile.com/v2.0/reference/event-types-1#messagedelete) events.