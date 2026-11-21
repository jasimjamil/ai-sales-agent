---
updatedAt: 2026-11-13T16:57:23.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# List user posts

Learn how to get the posts and activity of a Facebook user or Page with Unipile API.

<Callout icon="📘" theme="info">
  A Facebook post ID has the form <code>&lt;author id&gt;_&lt;post id&gt;</code>. For endpoints requiring a post ID, use the identifiers returned by Unipile.
</Callout>

# List posts

To get a list of posts, use the [List all User's Posts](https://developer.unipile.com/v2.0/reference/getpostslist) endpoint, specifying whose posts you want to retrieve in `user_id`:

* `me` for the account's own posts.
* The Page ID for one of the account's [activated Pages](https://developer.unipile.com/v2.0/docs/facebook-pages).
* The ID or vanity name of any other person or Page.

```node
const { data } = await usersApi.getPostsList({
  path: {
    account_id: "acc_123456789",
    user_id: "me",
  },
});
```
```python
posts = users_api.get_posts_list("me", "acc_123456789")
```
```curl
curl --request GET \
     --url https://api.unipile.com/v2/acc_123456789/users/me/posts \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json'
```

> 🚧 Page size
>
> Facebook sets the page size: each page holds up to 3 posts whatever the `limit`. Use `next_cursor` to get more. Pagination with `offset` is not supported.

<br />

# Get a post

To get a single post, use the [Get a Post](https://developer.unipile.com/v2.0/reference/getpost) endpoint.

```node
const { data } = await postsApi.getPost({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
  },
});
```
```python
post = posts_api.get_post("post_id", "acc_123456789")
```
```curl
curl --request GET \
     --url https://api.unipile.com/v2/acc_123456789/posts/post_id \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json'
```

<br />

# Retrieve user activity

Use [List all User's Comments](https://developer.unipile.com/v2.0/reference/getusercommentslist) or [List all User's Reactions](https://developer.unipile.com/v2.0/reference/getuserreactionslist) to retrieve what a user commented or reacted to.

On Facebook, these endpoints read the activity log, so `user_id` must be `me` or one of the account's activated Pages. Each page holds at most 25 results.

```node
const { data } = await postsApi.getUserCommentsList({
  path: {
    account_id: "acc_123456789",
    user_id: "me",
  },
  query: {
    limit: 25,
  },
});
```
```python
data = posts_api.get_user_comments_list(
    "me",
    "acc_123456789",
    limit=25,
)
```
```curl
curl --request GET \
     --url 'https://api.unipile.com/v2/acc_123456789/users/me/comments?limit=25' \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json'
```