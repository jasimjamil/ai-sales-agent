---
updatedAt: 2026-10-30T17:15:29.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Retrieve chats & messages

Learn how to retrieve Facebook chats and messages with Unipile API.

# List inboxes

A Facebook account organizes its conversations in several inboxes. To list them, use [List all Inboxes](https://developer.unipile.com/v2.0/reference/getinboxeslist).

| Inbox ID               | Description                                               |
| :--------------------- | :-------------------------------------------------------- |
| `INBOX`                | Primary inbox                                             |
| `PENDING`              | Message requests                                          |
| `OTHER`                | Other inbox                                               |
| `SPAM`                 | Spam conversations                                        |
| `ARCHIVED`             | Archived conversations                                    |
| `HIDDEN`               | Hidden conversations                                      |
| `PAGE_<page_id>_INBOX` | Inbox of an activated [Facebook Page](https://developer.unipile.com/v2.0/docs/facebook-pages) |

<br />

# List chats

To list the chats of the personal account, use [List all Chats](https://developer.unipile.com/v2.0/reference/getchatslist). It does not include the chats of Pages. Up to 100 chats can be retrieved per page.

```node
const { data } = await messagingApi.getChatsList({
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
```curl
curl --request GET \
     --url 'https://api.unipile.com/v2/acc_123456789/chats?limit=20' \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json'
```

To list the chats of a single inbox, use [List inbox Chats](https://developer.unipile.com/v2.0/reference/getinboxchatslist).

```node
const { data } = await messagingApi.getInboxChatsList({
  path: {
    account_id: "acc_123456789",
    inbox_id: "PENDING",
  },
});
```
```python
chats = messaging_api.get_inbox_chats_list("PENDING", "acc_123456789")
```
```curl
curl --request GET \
     --url https://api.unipile.com/v2/acc_123456789/inboxes/PENDING/chats \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json'
```

To get a single chat, use [Get a Chat](https://developer.unipile.com/v2.0/reference/getchat). To find the existing chat with a person, use [Find Chats by User](https://developer.unipile.com/v2.0/reference/getuserchat): it returns an empty list if there is none.

<br />

# List messages

To list the messages of a chat, newest first, use [List all Chat Messages](https://developer.unipile.com/v2.0/reference/getmessageslist). Up to 100 messages can be retrieved per page.

```node
const { data } = await messagingApi.getMessagesList({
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
     --url 'https://api.unipile.com/v2/acc_123456789/chats/chat_id/messages?limit=20' \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json'
```

To download a file from a message, use [Get a Message Attachment](https://developer.unipile.com/v2.0/reference/getattachment).

> 📘 Past messages of encrypted chats
>
> Personal chats are end-to-end encrypted. Their past messages and files can only be read if the history was unlocked when the account was linked. See [Encrypted chats](https://developer.unipile.com/v2.0/docs/facebook-encrypted-chats).

<br />

# List contacts

[List all Contacts](https://developer.unipile.com/v2.0/reference/getcontactslist) returns the contacts Messenger ranks on the right column of the Facebook home page, up to `limit`. This list has no pagination, and it is empty for accounts Facebook does not show contacts to.

<br />

# Be notified about new messages

To be notified about new messages, set up a Webhook that listens for [message.new](https://developer.unipile.com/v2.0/reference/event-types-1#messagenew) events.

> 🚧 Matching webhooks with chats
>
> For the same conversation, the `chat_id` returned by the API can differ from the one carried by a webhook event. Take this into account if you use it to match events with your stored chats.