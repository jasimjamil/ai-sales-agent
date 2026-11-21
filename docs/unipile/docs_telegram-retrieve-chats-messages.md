---
updatedAt: 2026-09-16T13:33:21.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Retrieve chats & messages

Learn how to retrieve chats, groups and messages on Telegram using Unipile API.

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

## Download user profile pictures

A Telegram `User` may expose a `private_picture_download_url` instead of a `public_picture_url`. The private URL points to the authenticated [Get a User Picture](https://developer.unipile.com/v2.0/reference/getuserpicture) endpoint; it is not a public image URL.

Request the URL with your API key in the `X-API-KEY` header to download the image:

```node
const { data: picture } = await usersApi.getUserPicture({
  path: {
    account_id: "acc_123456789",
    user_id: "user_id",
  },
});
```
```python
picture = users_api.get_user_picture(
    "user_id",
    "acc_123456789",
)
```
```curl
curl --request GET \
     --url 'https://api.unipile.com/v2/acc_123456789/users/user_id/picture' \
     --header 'X-API-KEY: your-api-key' \
     --output profile-picture
```

Do not use `private_picture_download_url` directly as an image source in a browser: the request would be unauthenticated, and exposing an API key in client-side code is unsafe. Fetch the picture from your backend instead. See [Private download URLs](https://developer.unipile.com/v2.0/reference/api-usage#private-download-urls) for the general behavior.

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