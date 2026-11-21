---
updatedAt: 2026-11-04T09:32:47.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Retrieve chats & messages

Learn how to retrieve Instagram chats and messages with Unipile API.

# Get individual and group chats

All conversations are grouped into a single inbox. To fetch them, use the [List all Chats](https://developer.unipile.com/v2.0/reference/getchatslist) method.

You can apply filters such as archive status or unread status when they are relevant to your workflow.

```node
const { data, error } = await messagingApi.getChatsList({
  path: {
    account_id: "acc_123456789",
  },
  query: {
    limit: 20,
  },
});
```
```python
chats = messaging_api.get_chats_list(
    "acc_123456789",
    limit=20,
)
```

To get a single chat, use [Get a Chat](https://developer.unipile.com/v2.0/reference/getchat).

```node
const { data, error } = await messagingApi.getChat({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
  },
});
```
```python
chat = messaging_api.get_chat("chat_id", "acc_123456789")
```

# Get Messages

To list the messages of a chat, use [List all Chat Messages](https://developer.unipile.com/v2.0/reference/getmessageslist) and provide the chat ID.

```node
const { data, error } = await messagingApi.getMessagesList({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
  },
  query: {
    limit: 20,
  },
});
```
```python
messages = messaging_api.get_messages_list(
    "chat_id",
    "acc_123456789",
    limit=20,
)
```
```curl
curl --request GET \
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages \
     --header 'accept: application/json'
```

To retrieve a single message, use [Get a Message](https://developer.unipile.com/v2.0/reference/getmessage) and provide the chat ID together with the message ID.

```node
const { data, error } = await messagingApi.getMessage({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
    message_id: "message_id",
  },
});
```
```python
message = messaging_api.get_message(
    "chat_id",
    "message_id",
    "acc_123456789",
)
```
```curl
curl --request GET \
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages/message_id \
     --header 'accept: application/json'
```

# Download attachments

Use [Get a Message Attachment](https://developer.unipile.com/v2.0/reference/getattachment) to stream media returned by Instagram.

Unipile exposes the attachment metadata in message payloads, then proxies the download for you.

```node
const { data, error } = await messagingApi.getAttachment({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
    message_id: "message_id",
    attachment_id: "attachment_id",
  },
});
```
```python
attachment = messaging_api.get_attachment(
    "chat_id",
    "message_id",
    "attachment_id",
    "acc_123456789",
)
```
```curl
curl --request GET \
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages/message_id/attachments/attachment_id \
     --header 'accept: application/json'
```

<br />

# Realtime events

To receive messaging activity in real time, [configure a webhook](https://developer.unipile.com/v2.0/docs/configure-a-webhook) and listen to:

* `message.new`
* `message.update`
* `message.delete`
* `message.reaction.new`

This allows your integration to stay synchronized when messages are created, edited, deleted, or reacted to from other devices.

# Limitations

Instagram-specific unsupported messaging features are documented in [Unsupported features](https://developer.unipile.com/v2.0/docs/instagram-unsupported-features).