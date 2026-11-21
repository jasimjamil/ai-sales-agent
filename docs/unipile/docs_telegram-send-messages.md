---
updatedAt: 2026-11-13T16:51:22.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Send messages

Learn how to send messages on Telegram using Unipile API.

There is two scenarios where you want to send messages:

* You don't have yet a conversation with the recipient(s), so you create a new chat and send the first message using [Start a Chat](https://developer.unipile.com/v2.0/reference/startchat).
* You already have a conversation with the recipient(s), so you send a message in an existing chat using [Send a Message](https://developer.unipile.com/v2.0/reference/sendmessage).

<br />

<Callout icon="🚧" theme="warn">
  ### Spam detection

  If you initiate **too many new conversations without receiving responses** or if there are a high number of **signals of spam/block**, it may temporarily restrict your account.

  Incorporate realistic delays between messages to mimic human behavior. Avoid sending messages with intervals shorter than 10-20 seconds to align with natural conversation patterns. Learn more about spam and account restrictions in the <Anchor target="_blank" href="https://telegram.org/faq_spam">Telegram Spam FAQ</Anchor>.
</Callout>

<br />

# Start a new conversation

## Start an individual chat

To initiate a conversation with another user, use the [Start a Chat](https://developer.unipile.com/v2.0/reference/startchat) method and provide the recipient’s User ID.

Telegram **allows only one individual chat per user**. Attempting to start a chat with a user who already has an existing conversation will simply send a message in that existing chat.

```node
const { data, error } = await messagingApi.startChat({
  path: {
    account_id: "acc_123456789",
  },
  body: {
    users_ids: "0123456789",
    text: "This is the first message in the chat",
  },
});
```
```python
chat = messaging_api.start_chat(
    "acc_123456789",
    {
        "users_ids": "0123456789",
        "text": "This is the first message in the chat",
    },
)
```

<Callout icon="📘" theme="info">
  ### Note about chat ids

  You may notice that the `chat_id` returned in the response is the same as the recipient’s user ID.<br />This is expected behavior: for individual chats, Telegram uses the recipient’s ID as the chat identifier.
</Callout>

<br />

## Start a group chat

To create a new group chat, use the [Start a Chat](https://developer.unipile.com/v2.0/reference/startchat) endpoint and provide a list of members in `users_ids`.

The Unipile API performs two actions in one request:

* It creates the group by inviting all members.
* It sends the first message to the group.

If you want to create the group without sending a message, simply set the text field to an empty string.<br />You can then send a message later using the [Send a Message](https://developer.unipile.com/v2.0/reference/sendmessage) method.

You may optionally specify a group `name`. If not provided, the group name will be automatically generated from the names of the initial members.

```node
const { data, error } = await messagingApi.startChat({
  path: {
    account_id: "acc_123456789",
  },
  body: {
    users_ids: ["0123456789", "1234567890"],
    text: "This is the first message in the chat",
    name: "Group Chat Name",
  },
});
```
```python
chat = messaging_api.start_chat(
    "acc_123456789",
    {
        "users_ids": ["0123456789", "1234567890"],
        "text": "This is the first message in the chat",
        "name": "Group Chat Name",
    },
)
```

<Callout icon="📘" theme="info">
  ### Note about chat ids

  For group chats (including supergroups), the `chat_id` is always a negative number, which allows Telegram to distinguish them from private chats.
</Callout>

<br />

# Send a message in a conversation

To send a message in an existing chat, use the [Send a Message](https://developer.unipile.com/v2.0/reference/sendmessage) method and provide the ID of the Chat to send the message in. See [Retrieve chats & messages](https://developer.unipile.com/v2.0/docs/whatsapp-retrieve-chats-messages) to find chat IDs.

```node
const { data, error } = await messagingApi.sendMessage({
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
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages/send \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "text": "Hello, World!"
}
'
```

<br />

# Format text messages

Unipile supports only Markdown annotations for Telegram. For more details on how formatting, see Telegram’s [formatting feature](https://core.telegram.org/api/entities).

<br />

# Send attachments

The following examples use [Send a Message](https://developer.unipile.com/v2.0/reference/sendmessage) but you can send attachments with [Start a Chat](https://developer.unipile.com/v2.0/reference/startchat) as well.

<Callout icon="📘" theme="info">
  ### Note about attachements

  Telegram does not allow sending document files together with video or photo files in the same message. When this limitation is encountered, files must are separated and sent in multiple messages
</Callout>

## Send Images & Videos

To send an image or video **with an inline preview**, call the [Send a Message](https://developer.unipile.com/v2.0/reference/sendmessage) method and include files in the `attachments` array.

Any file with a MIME type starting with `image/` or `video/` will be sent as media with an inline preview in the chat.

```node
const imageFile = await readFile('image.png');
const videoFile = await readFile('video.mp4');

const { data, error } = await messagingApi.sendMessage({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
  },
  body: {
    text: '',
    attachments: [
      {
        content: imageFile.toString('base64'),
        content_type: 'image/png',
        filename: 'image.png',
      },
			{
        content: videoFile.toString('base64'),
        content_type: 'video/mp4',
        filename: 'video.mp4',
      },
    ],
  },
});
```
```python
import base64

with open("image.png", "rb") as f:
    image_file = base64.b64encode(f.read()).decode("utf-8")
with open("video.mp4", "rb") as f:
    video_file = base64.b64encode(f.read()).decode("utf-8")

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
            {
                "content": video_file,
                "content_type": "video/mp4",
                "filename": "video.mp4",
            },
        ],
    },
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages/send \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "attachments": [
    {
      "content": "base64",
      "content_type": "image/png",
      "filename": "image.png",
    },
    {
      "content": "base64",
      "content_type": "video/mp4",
      "filename": "video.mp4",
    }

  ]
}
'
```

<br />

## Send Documents

To send a document, use the [Send a Message](https://developer.unipile.com/v2.0/reference/sendmessage) method and provide the file as an attachment.

Images and videos are sent as media with inline previews. Sending them as documents without a preview is not supported.

```node
const file = await readFile('document.pdf');

const { data, error } = await messagingApi.sendMessage({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
  },
  body: {
    text: '',
    attachments: [
      {
        content: file.toString('base64'),
        content_type: 'application/pdf',
        filename: 'document.pdf',
				send_mode: 'file'
      },
    ],
  },
});
```
```python
import base64

with open("document.pdf", "rb") as f:
    file = base64.b64encode(f.read()).decode("utf-8")

message = messaging_api.send_message(
    "chat_id",
    "acc_123456789",
    {
        "text": "",
        "attachments": [
            {
                "content": file,
                "content_type": "application/pdf",
                "filename": "document.pdf",
                "send_mode": "file",
            }
        ],
    },
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages/send \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "attachments": [
    {
      "content": "base64",
      "content_type": "application/pdf",
      "filename": "document.pdf",
    }
  ]
}
'
```

<br />

## Send a voice message

To send a voice message, call the [Send a Message](https://developer.unipile.com/v2.0/reference/sendmessage) method and attach the audio file with the `voice_note` property set to `true` so the audio will appear in the chat as an inline, playable voice message.

```node
const file = await readFile('voice.mp3');

const { data, error } = await messagingApi.sendMessage({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
  },
  body: {
    text: '',
    attachments: [
      {
        content: file.toString('base64'),
        content_type: 'audio/mpeg',
        filename: 'voice.mp3',
        send_mode: 'native',
      },
    ],
  },
});
```
```python
import base64

with open("voice.mp3", "rb") as f:
    file = base64.b64encode(f.read()).decode("utf-8")

message = messaging_api.send_message(
    "chat_id",
    "acc_123456789",
    {
        "text": "",
        "attachments": [
            {
                "content": file,
                "content_type": "audio/mpeg",
                "filename": "voice.mp3",
                "send_mode": "native",
            }
        ],
    },
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages/send \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "attachments": [
    {
      "content": "base64",
      "content_type": "audio/mpeg",
      "filename": "voice.mp3",
      "voice_note": true
    }
  ]
}
'
```

<br />

# Reply to a specific message

To send a message as a reply to a specific message (to see the replied message embedded), use the [Send a Message](https://developer.unipile.com/v2.0/reference/sendmessage) method and provide the ID of the message to reply to as `quote_id`.

```node
const { data, error } = await messagingApi.sendMessage({
  path: {
    account_id: "acc_123456789",
    chat_id: "chat_id",
  },
  body: {
    text: "This is a reply to a message",
    quote_id: "message_id",
  },
});
```
```python
message = messaging_api.send_message(
    "chat_id",
    "acc_123456789",
    {
        "text": "This is a reply to a message",
        "quote_id": "message_id",
    },
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages/send \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "quote_id": "message_id",
  "text": "This is a reply to a message"
}
'
```

<br />

# Forward a message to another Chat

To forward a message into another chat, use the [Forward a Message](https://developer.unipile.com/v2.0/reference/forwardmessage) method and provider the ID of the chat to forward the message to.

In Telegram, forwarded messages are not embedded into another one, but they are sent as a new message flagged as forwarded, so filling the `text` field has no effect.

```node
const { data, error } = await messagingApi.forwardMessage({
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
messaging_api.forward_message(
    "chat_id",
    "message_id",
    "acc_123456789",
    {"chat_id": "destination_chat_id"},
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/account_id/chats/chat_id/messages/message_id/forward \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "chat_id": "destination_chat_id",
}
'
```

<br />

# Be notified about read messages

To be notified when a sent message is read by someone in the conversations, [Configure a webhook](https://developer.unipile.com/v2.0/docs/configure-a-webhook) that listen for `message.receipt.read` events.

<br />