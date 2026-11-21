---
updatedAt: 2026-11-13T16:58:30.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Manage reactions

Learn how to manage message reactions on Instagram using Unipile API.

Users can react to Messages. Instagram uses Emojis as message reactions.

<br />

# List detailed reactions

Each Message object has a reactions counter. But if you want details on who reacted with which emoji, use [List all Message's Reactions](https://developer.unipile.com/v2.0/reference/getmessagereactionslist) and provide the Message ID.

```node
const { data, error } = await messagingApi.getMessageReactionsList({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
    message_id: "message_id",
  },
  query: {
    limit: 20,
  },
});
```
```python
reactions = messaging_api.get_message_reactions_list(
    "chat_id",
    "message_id",
    "acc_123456789",
    limit=20,
)
```
```curl
curl --request GET \
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages/message_id/reactions \
     --header 'accept: application/json'
```

<br />

# React to a message

To react to a message, use [Add a Message Reaction](https://developer.unipile.com/v2.0/reference/addmessagereaction). Provide the message ID and the native Emoji.

> 📘 Good to know
>
> **Instagram allows only one reaction per user**. Adding a new reaction to a message will replace any existing reaction from the user.

```node
const { data, error } = await messagingApi.addMessageReaction({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
    message_id: "message_id",
  },
  body: {
    reaction: "🔥",
  },
});
```
```python
messaging_api.add_message_reaction(
    "chat_id",
    "message_id",
    "acc_123456789",
    {"reaction": "🔥"},
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages/message_id/reactions \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '{"reaction":"🔥"}'
```

<br />

# Remove a reaction

To remove a reaction from a message, use [Remove a Message Reaction](https://developer.unipile.com/v2.0/reference/removemessagereaction). Provide the message ID and the native Emoji to remove.

```node
const { data, error } = await messagingApi.removeMessageReaction({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
    message_id: "message_id",
  },
  body: {
    reaction: "🔥",
  },
});
```
```python
messaging_api.remove_message_reaction(
    "chat_id",
    "message_id",
    "acc_123456789",
    {"reaction": "🔥"},
)
```
```curl
curl --request DELETE \
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages/message_id/reactions \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '{"reaction":"🔥"}'
```

<br />

# Be notified about reactions

To be notified when a new reaction is added to any message, setup a Webhook that listen for [message.reaction.new](https://developer.unipile.com/v2.0/reference/event-types-1#messagereactionnew) events.