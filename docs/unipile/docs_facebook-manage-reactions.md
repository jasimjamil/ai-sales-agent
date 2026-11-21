---
updatedAt: 2026-10-30T17:15:29.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Manage reactions

Learn how to manage message reactions on Facebook using Unipile API.

Users can react to messages with emojis.

To react to posts and comments, see [Manage post reactions](https://developer.unipile.com/v2.0/docs/facebook-manage-post-reactions).

<br />

# List detailed reactions

To get details on who reacted with which emoji, use [List all Message's Reactions](https://developer.unipile.com/v2.0/reference/getmessagereactionslist).

```node
const { data } = await messagingApi.getMessageReactionsList({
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
     --url 'https://api.unipile.com/v2/acc_123456789/chats/chat_id/messages/message_id/reactions?limit=20' \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json'
```

<br />

# React to a message

To react to a message, use [Add a Message Reaction](https://developer.unipile.com/v2.0/reference/addmessagereaction) with the native emoji.

```node
const { data } = await messagingApi.addMessageReaction({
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
     --url https://api.unipile.com/v2/acc_123456789/chats/chat_id/messages/message_id/reactions \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '{"reaction":"🔥"}'
```

<br />

# Remove a reaction

To remove the account's reaction, use [Remove a Message Reaction](https://developer.unipile.com/v2.0/reference/removemessagereaction).

```node
const { data } = await messagingApi.removeMessageReaction({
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
     --url https://api.unipile.com/v2/acc_123456789/chats/chat_id/messages/message_id/reactions \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '{"reaction":"🔥"}'
```

<br />

# Be notified about reactions

To be notified when a reaction is added, set up a Webhook that listens for [message.reaction.new](https://developer.unipile.com/v2.0/reference/event-types-1#messagereactionnew) events.

The `message.reaction.delete` event is only sent for [encrypted chats](https://developer.unipile.com/v2.0/docs/facebook-encrypted-chats).