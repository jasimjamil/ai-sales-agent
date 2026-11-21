---
updatedAt: 2026-11-13T16:58:07.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Manage post comments

Learn how to list, add, and delete Instagram post comments with Unipile API.

<Callout icon="📘" theme="info">
  For endpoints requiring a post ID or comment ID, use identifiers returned by Unipile. Native Instagram app identifiers are not guaranteed to work.
</Callout>

# List comments

To retrieve the comments of a post, use [List all Post's Comments](https://developer.unipile.com/v2.0/reference/getpostcommentslist).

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
     --url https://api.unipile.com/v2/account_id/posts/post_id/comments \
     --header 'accept: application/json'
```

# Add a comment

To comment on a post, use [Add Comment to a Post](https://developer.unipile.com/v2.0/reference/addpostcomment) and provide the comment text.

```node
const { data } = await postsApi.addPostComment({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
  },
  body: {
    text: "Nice post!",
  },
});
```
```python
comment = posts_api.add_post_comment(
    "post_id",
    "acc_123456789",
    {"text": "Nice post!"},
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/account_id/posts/post_id/comments \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "text": "Nice post!"
}
'
```

# Delete a comment

To delete one of your comments, use [Delete Comment from a Post](https://developer.unipile.com/v2.0/reference/deletepostcomment).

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
     --url https://api.unipile.com/v2/account_id/posts/post_id/comments/comment_id \
     --header 'accept: application/json'
```