---
updatedAt: 2026-10-30T17:15:29.000Z
agentTools:
  projectIndex: https://developer.unipile.com/v2.0/llms.txt
---

# Manage post reactions

Learn how to list, add, and remove reactions on Facebook posts and comments with Unipile API.

Facebook posts and comments use the following reaction types:

| `reaction` value | Reaction |
| :--------------- | :------- |
| `facebook_like`  | Like     |
| `facebook_love`  | Love     |
| `facebook_care`  | Care     |
| `facebook_haha`  | Haha     |
| `facebook_wow`   | Wow      |
| `facebook_sad`   | Sad      |
| `facebook_angry` | Angry    |

<br />

# List reactions

## On a post

To list the reactions on a post, use [List all Post's Reactions](https://developer.unipile.com/v2.0/reference/getpostreactionslist).

```node
const { data } = await postsApi.getPostReactionsList({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
  },
});
```
```python
reactions = posts_api.get_post_reactions_list("post_id", "acc_123456789")
```
```curl
curl --request GET \
     --url https://api.unipile.com/v2/acc_123456789/posts/post_id/reactions \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json'
```

> 🚧 Partial lists
>
> Each page holds at most 10 reactions: a higher `limit` returns 10. Use `next_cursor` to get more.
>
> Some posts, often from very large Pages, only show the account's friends among the people who reacted. The list can then be partial or empty, while the post's reaction counters are not.

## On a comment

To list the reactions on a comment, use [List all Comment's Reactions](https://developer.unipile.com/v2.0/reference/getpostcommentreactionslist). Each page holds at most 10 reactions.

```node
const { data } = await postsApi.getPostCommentReactionsList({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
    comment_id: "comment_id",
  },
});
```
```python
reactions = posts_api.get_post_comment_reactions_list(
    "post_id",
    "comment_id",
    "acc_123456789",
)
```
```curl
curl --request GET \
     --url https://api.unipile.com/v2/acc_123456789/posts/post_id/comments/comment_id/reactions \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json'
```

<br />

# Add a reaction

To react as a Page, set `react_as` to its Page ID. The Page must be [activated on the account](https://developer.unipile.com/v2.0/docs/facebook-pages).

## To a post

To react to a post, use [Add Reaction to a Post](https://developer.unipile.com/v2.0/reference/addpostreaction).

```node
await postsApi.addPostReaction({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
  },
  body: {
    reaction: "facebook_love",
    react_as: "1357020157484056",
  },
});
```
```python
posts_api.add_post_reaction(
    "post_id",
    "acc_123456789",
    {
        "reaction": "facebook_love",
        "react_as": "1357020157484056",
    },
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/acc_123456789/posts/post_id/reactions \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "reaction": "facebook_love",
  "react_as": "1357020157484056"
}
'
```

## To a comment

To react to a comment, use [Add Reaction to a Comment](https://developer.unipile.com/v2.0/reference/addpostcommentreaction).

```node
await postsApi.addPostCommentReaction({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
    comment_id: "comment_id",
  },
  body: {
    reaction: "facebook_like",
  },
});
```
```python
posts_api.add_post_comment_reaction(
    "post_id",
    "comment_id",
    "acc_123456789",
    {"reaction": "facebook_like"},
)
```
```curl
curl --request POST \
     --url https://api.unipile.com/v2/acc_123456789/posts/post_id/comments/comment_id/reactions \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "reaction": "facebook_like"
}
'
```

<br />

# Remove a reaction

If the reaction was added as a Page, set `react_as` to the same Page ID.

## From a post

To remove a reaction from a post, use [Remove Reaction from a Post](https://developer.unipile.com/v2.0/reference/removepostreaction).

```node
await postsApi.removePostReaction({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
  },
  body: {
    reaction: "facebook_love",
    react_as: "1357020157484056",
  },
});
```
```python
posts_api.remove_post_reaction(
    "post_id",
    "acc_123456789",
    {
        "reaction": "facebook_love",
        "react_as": "1357020157484056",
    },
)
```
```curl
curl --request DELETE \
     --url https://api.unipile.com/v2/acc_123456789/posts/post_id/reactions \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "reaction": "facebook_love",
  "react_as": "1357020157484056"
}
'
```

## From a comment

To remove a reaction from a comment, use [Remove Reaction from a Comment](https://developer.unipile.com/v2.0/reference/removepostcommentreaction).

```node
await postsApi.removePostCommentReaction({
  path: {
    account_id: "acc_123456789",
    post_id: "post_id",
    comment_id: "comment_id",
  },
  body: {
    reaction: "facebook_like",
  },
});
```
```python
posts_api.remove_post_comment_reaction(
    "post_id",
    "comment_id",
    "acc_123456789",
    {"reaction": "facebook_like"},
)
```
```curl
curl --request DELETE \
     --url https://api.unipile.com/v2/acc_123456789/posts/post_id/comments/comment_id/reactions \
     --header 'X-API-KEY: api-key' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "reaction": "facebook_like"
}
'
```