---
updatedAt: 2026-11-13T16:57:45.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Manage post comments

Learn how to list, add, reply to, edit, and delete Facebook post comments with Unipile API.

<Callout icon="📘" theme="info">
  For endpoints requiring a post ID or comment ID, use the identifiers returned by Unipile.
</Callout>

# List comments

To retrieve the comments of a post, use [List all Post's Comments](https://developer.unipile.com/v2.0/reference/getpostcommentslist). Facebook sets the page size: each page holds up to 10 comments whatever the `limit`. Use `next_cursor` to get more.

```node
const { data } = await postsApi.getPostCommentsList({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
  },
});
```
```python
comments = posts_api.get_post_comments_list("post_id", "acc_123456789")
```
```curl
curl --request GET \
     --url https://api.unipile.com/v2/acc_123456789/posts/post_id/comments \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json'
```

<br />

# List replies

To retrieve the replies to a comment, use [List all Comment Replies](https://developer.unipile.com/v2.0/reference/getpostcommentreplieslist). Each page holds up to 10 replies whatever the `limit`.

```node
const { data } = await postsApi.getPostCommentRepliesList({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
    comment_id: "comment_id",
  },
});
```
```python
replies = posts_api.get_post_comment_replies_list(
    "post_id",
    "comment_id",
    "acc_123456789",
)
```
```curl
curl --request GET \
     --url https://api.unipile.com/v2/acc_123456789/posts/post_id/comments/comment_id/replies \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json'
```

<br />

# Add a comment

To comment on a post, use [Add Comment to a Post](https://developer.unipile.com/v2.0/reference/addpostcomment). To comment as a Page, set `comment_as` to its Page ID. The Page must be [activated on the account](https://developer.unipile.com/v2.0/docs/facebook-pages).

```node
const { data } = await postsApi.addPostComment({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
  },
  body: {
    text: "Nice post!",
    comment_as: "1357020157484056",
  },
});
```
```python
comment = posts_api.add_post_comment(
    "post_id",
    "acc_123456789",
    {
        "text": "Nice post!",
        "comment_as": "1357020157484056",
    },
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/acc_123456789/posts/post_id/comments \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "text": "Nice post!",
  "comment_as": "1357020157484056"
}
'
```

A comment takes one image, in `attachments`, and can then have an empty `text`. An animated GIF file is published as a still image.

<br />

# Reply to a comment

To reply to a comment, use [Reply to a Comment](https://developer.unipile.com/v2.0/reference/replytocomment). It accepts the same fields as a comment.

```node
const { data } = await postsApi.replyToComment({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
    comment_id: "comment_id",
  },
  body: {
    text: "Thanks for your comment!",
  },
});
```
```python
reply = posts_api.reply_to_comment(
    "post_id",
    "comment_id",
    "acc_123456789",
    {"text": "Thanks for your comment!"},
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/acc_123456789/posts/post_id/comments/comment_id \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "text": "Thanks for your comment!"
}
'
```

<br />

# Edit a comment

To edit a comment, use [Update a Comment](https://developer.unipile.com/v2.0/reference/updatepostcomment). A comment written by one of the account's Pages is edited by that Page.

```node
const { data } = await postsApi.updatePostComment({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
    comment_id: "comment_id",
  },
  body: {
    text: "Edited comment",
  },
});
```
```python
comment = posts_api.update_post_comment(
    "post_id",
    "comment_id",
    "acc_123456789",
    {"text": "Edited comment"},
)
```
```curl
curl --request PATCH \
     --url https://api.unipile.com/v2/acc_123456789/posts/post_id/comments/comment_id \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "text": "Edited comment"
}
'
```

<br />

# Delete a comment

To delete a comment, use [Delete Comment from a Post](https://developer.unipile.com/v2.0/reference/deletepostcomment). A comment written by one of the account's Pages is deleted by that Page, and a Page can delete what others wrote under its own posts.

```node
await postsApi.deletePostComment({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
    comment_id: "comment_id",
  },
});
```
```python
posts_api.delete_post_comment(
    "post_id",
    "comment_id",
    "acc_123456789",
)
```
```curl
curl --request DELETE \
     --url https://api.unipile.com/v2/acc_123456789/posts/post_id/comments/comment_id \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json'
```