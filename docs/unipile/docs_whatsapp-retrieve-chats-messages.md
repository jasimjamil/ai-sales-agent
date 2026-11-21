---
updatedAt: 2026-11-04T09:32:47.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Retrieve chats & messages

Learn how to retrieve chats, groups and messages on WhatsApp using Unipile API.

# Get individual and group chats

All chats are grouped into a single inbox. To fetch them, use the [List all Chats](https://developer.unipile.com/v2.0/reference/getchatslist) method.\
You can apply filters such as archive status, unread status, or chat type (individual or group).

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

<br />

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

<br />

## WhatsApp user and chat IDs

WhatsApp may return a user's primary ID as an LID ending in `@lid`, rather than as a phone-number JID ending in `@s.whatsapp.net`. This is expected: use the `id` values returned by Unipile unchanged in subsequent requests, including `chat_id` and `user_id`.

When the phone number is available, it is exposed separately as `public_identifier`. For a new conversation where you only know the phone number, continue to use the `number@s.whatsapp.net` format. Do not derive or replace an ID from its other form yourself; Unipile resolves the LID/phone-number mapping when needed.

<br />

# Get Messages

To list messages of a Chat, use [List all Chat Messages](https://developer.unipile.com/v2.0/reference/getmessageslist) method and provide the chat ID.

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

<br />

To get a single Message, use [Get a Message](https://developer.unipile.com/v2.0/reference/getmessage) method and provide the chat ID with the message ID.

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

<br />

# Be notified about new messages

To **receive new upserted messages**, setup a Webhook that listen for `message.new` events.

You'll be notified about any **received message**, but **also any sent messages**. This can be useful for your application to be aware of messages sent by the account owner from other devices. To ignore those messages, filter events on the `is_sender` value of the Message object.

# Find a conversation with a user

Use [Find Chats by User](https://developer.unipile.com/v2.0/reference/getuserchat) with a provider user ID when you already know the contact and need their conversation. This avoids scanning every page of the chat list.

```node
const { data } = await messagingApi.getUserChat({
  path: {
    account_id: "acc_123456789",
    user_id: "user_id",
  },
});
```
```python
data = messaging_api.get_user_chat(
    account_id='acc_123456789',
    user_id='user_id',
)
```
```curl
curl --request GET \
  --url "https://api.unipile.com/v2/acc_123456789/users/user_id/chat" \
  --header 'X-API-KEY: YOUR_API_KEY'
```

# Retrieve contacts

Use [List all Contacts](https://developer.unipile.com/v2.0/reference/getcontactslist) to retrieve contacts exposed by the connected WhatsApp account. Keep the returned provider identifiers for profile and conversation methods; a contact result does not guarantee that a conversation already exists.

```node
const { data } = await messagingApi.getContactsList({
  path: {
    account_id: "acc_123456789",
  },
});
```
```python
import requests

response = requests.get(
    "https://api.unipile.com/v2/acc_123456789/contacts",
    headers={"X-API-KEY": "YOUR_API_KEY"},
    timeout=30,
)
response.raise_for_status()
data = response.json()
```
```curl
curl --request GET \
  --url "https://api.unipile.com/v2/acc_123456789/contacts" \
  --header 'X-API-KEY: YOUR_API_KEY'
```

# Delete a conversation

[Delete a Chat](https://developer.unipile.com/v2.0/reference/deletechat) removes the selected chat. This is separate from [Delete a Message](https://developer.unipile.com/v2.0/reference/deletemessage), which targets one message. Choose the operation matching the user's intended action.

```node
const { data } = await messagingApi.deleteChat({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
  },
});
```
```python
data = messaging_api.delete_chat(
    account_id='acc_123456789',
    chat_id='chat_id',
)
```
```curl
curl --request DELETE \
  --url "https://api.unipile.com/v2/acc_123456789/chats/chat_id" \
  --header 'X-API-KEY: YOUR_API_KEY'
```