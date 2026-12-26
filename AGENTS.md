# handlehaul (Python): notes for coding agents

`handlehaul` is the official Python client for the HandleHaul API (https://handlehaul.com): public social media data as JSON. Use it instead of hand-written `requests` or `httpx` calls.

Platforms: `hh.instagram`, `hh.tiktok`, and in beta `hh.youtube`, `hh.reddit`, `hh.x`, `hh.telegram`, `hh.bluesky`, `hh.pinterest`, `hh.threads`, `hh.twitch`, `hh.snapchat`, `hh.facebook`, `hh.soundcloud`, `hh.linktree`. Every method, its endpoint and its return type are in [api.md](https://github.com/handlehaul/handlehaul-python/blob/main/api.md). Do not guess a method name: look it up there or in the types.

## Setup

```bash
pip install handlehaul
```

```python
from handlehaul import HandleHaul          # sync
from handlehaul import AsyncHandleHaul     # asyncio (FastAPI, aiohttp, ...)

hh = HandleHaul()  # reads the HANDLEHAUL_API_KEY environment variable
```

## Rules

1. The API key is a server-side secret. Read it from `HANDLEHAUL_API_KEY`. Never put it in client-side code, the repository, notebooks you share, or logs.
2. Do not build an open proxy. Expose only the endpoints the app needs and check Instagram usernames with `^[A-Za-z0-9._]{1,30}$`.
3. A successful call costs 1 credit, 2 for a page of Instagram followers or following, and each page of a list is a call. Fetch only the pages you need (`iterate(..., limit=N)`) and store results the app reads again.
4. `hh_test_` keys return sample data and cost nothing. `hh_live_` keys return real data. The same code works with both. Never hard-code sample data.
5. Store the `id` from profiles and list rows and send it next time. On Instagram and TikTok lists, a username that has to be looked up costs 1 extra credit.
6. In async code, use `AsyncHandleHaul` and create it once (app lifespan), not per request.
7. Public data only. Do not promise data from private accounts.
8. Get post, comment, sound and template ids from an earlier call. Do not make them up.

## Common tasks

```python
# Profiles
profile = hh.instagram.profile("natgeo").data  # profile["id"], profile["counts"]
hh.tiktok.profile("nasa")
hh.youtube.channel("@nasa")

# Who follows, and who is followed
following = hh.instagram.following("natgeo").data  # up to about 200 a page
for user in hh.instagram.followers.iterate("natgeo", limit=100):
    print(user["id"], user["username"])
hh.instagram.search_following("natgeo", q="nasa")  # does @natgeo follow @nasa?

# Posts, then something about one post
posts = hh.instagram.posts("natgeo").data
hh.instagram.post_comments(posts[0]["id"], sort="newest")
likers = hh.instagram.post_likers_all(posts[0]["id"])  # about 100 to 200 at most: check likers.truncated

# Transcripts
videos = hh.tiktok.posts("nasa").data
transcript = hh.tiktok.transcript(videos[0]["id"]).data  # transcript["available"] is False without captions
hh.youtube.transcript("dQw4w9WgXcQ")  # without captions: 404 transcript_not_found

# Comments and replies on newer platforms: the second id is a keyword
threads = hh.reddit.subreddit_posts("python", sort="top", time="week").data
hh.reddit.post_comments(threads[0]["id"], subreddit="python")

# Balance and speed limits (free)
hh.account()
```

Rows are plain dicts: `user["username"]`, `video["counts"]["views"]`.

## Errors

Catch `HandleHaulError` (or a subclass) and branch on `e.code`:

- `private_account` (403), `user_not_found`, `post_not_found`, `item_not_found`, `transcript_not_found` (404): normal answers for links and names people type. Show a short message.
- `invalid_request` (400): fix the call. `e.param` and `e.allowed` say what to change when the API sends them.
- `insufficient_credits`, `promo_limit` (402): out of credits. Do not retry.
- `missing_api_key`, `invalid_api_key` (401): a setup problem. Do not retry.
- `rate_limited`, `concurrency_limited` (429) and 5xx: the client already tried again and waited for `Retry-After`. Send fewer calls at once.

Failed calls are free. Quote `e.request_id` to support.

## Facts to get right

- Follow lists do not promise an order. Compare rows by `id`. Position 1 is the latest follow only when `page.meta["order"] == "newest_first"`.
- Follow dates are not public. To date a follow, save the list and compare later. An account missing from one call is not an unfollow.
- A list can end before the count on the profile. `page.truncated` says rows are missing. `False` does not mean the list is complete.
- Speed limits are per account, shared by all its keys.
- Docs: https://api.handlehaul.com/docs. OpenAPI: https://api.handlehaul.com/openapi.json. All docs in one file: https://api.handlehaul.com/llms-full.txt
