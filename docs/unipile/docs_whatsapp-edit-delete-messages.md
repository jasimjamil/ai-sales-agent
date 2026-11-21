---
updatedAt: 2026-11-13T16:50:39.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Edit & Delete messages

Learn how to edit and delete WhatsApp messages using Unipile API.

# Edit a message

To edit a message, use [Modify a Message](https://developer.unipile.com/v2.0/reference/modifymessage) method. Provide the ID of the message to edit along the new text content.

> 🚧 Good to know
>
> Be aware of **time** and **role** [limitations imposed by WhatsApp](https://faq.whatsapp.com/6614640168569481/?helpref=uf_share) when editing messages. Otherwise, the request may succeed without the message being edited.

```node
const { data, error } = await messagingApi.modifyMessage({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
    message_id: "message_id",
  },
  body: {
    text: "Updated message content",
  },
});
```
```python
messaging_api.modify_message(
    "chat_id",
    "message_id",
    "acc_123456789",
    {"text": "Updated message content"},
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages/message_id/modify \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "text": "Updated message content"
}
'
```

<br />

# Delete a message

In WhatsApp applications, you can delete messages **for everyone** or **for yourself**.

To delete a message **for everyone**, use [Delete a Message](https://developer.unipile.com/v2.0/reference/deletemessage) method and provide the ID of the message to delete.

* Delete a message **for yourself** is not supported.
* Delete a message **from another user as a group admin** is not supported.

> 🚧 Good to know
>
> Be aware of **time** and **role** [limitations imposed by WhatsApp](https://faq.whatsapp.com/1370476507114859/?helpref=uf_share) when deleting messages for everyone. Otherwise, the request may succeed without the message being deleted.

```node
const { error } = await messagingApi.deleteMessage({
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
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages/message_id
```

<br />

To be notified when a message is deleted from a chat, setup a Webhook that listen for [message.delete](https://developer.unipile.com/v2.0/reference/event-types-1#messagedelete)  events. It works for **messages deleted for yourself from other devices**, and any **messages deleted for everyone**.\
It won't be sent for messages deleted due to a deleted chat.

<br />

# Be notified about a delete and edited message

[Configure a webhook](https://developer.unipile.com/v2.0/docs/configure-a-webhook) that listen for `message.delete` and `message.update` to receive events of delete /edited messages.