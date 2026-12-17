# handlehaul (Python): notes for coding agents

`handlehaul` is the official Python client for the HandleHaul API (https://api.handlehaul.com), one API for public social media data. Use it instead of hand-written `requests`/`httpx` calls when a project needs Instagram or TikTok data from Python.

The package has typed methods for Instagram and TikTok only. YouTube, Reddit, X, Telegram, Bluesky and Pinterest are beta platforms of the same API (same key, envelope and credits): call them with `hh.get(path, params)`, for example `hh.get("/youtube/videos/dQw4w9WgXcQ/transcript")`. Do not invent methods like `hh.youtube.*`; they do not exist in this version. Routes: https://api.handlehaul.com/openapi.json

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
2. Do not build an open proxy: expose only the endpoints the app needs and validate Instagram usernames with `^[A-Za-z0-9._]{1,30}$`.
3. Every successful call costs 1 credit (+1 when a handle has to be looked up). Fetch only the pages you need (`iterate(..., limit=N)`), and cache results in your own storage.
4. `hh_test_` keys return sample data and are free; `hh_live_` keys return real data. The code must work the same with both. Never hard-code sample data.
5. Store the numeric `id` from any profile or list row and pass it instead of the username next time: it skips the lookup credit. On TikTok, `sec_uid` works too.
6. In async code (FastAPI, etc.) use `AsyncHandleHaul` and create it once (app lifespan), not per request.
7. Public data only. Do not describe the API as able to read private accounts.

## Common tasks

```python
# Instagram: who did @user follow most recently? position 1 = newest
page = hh.instagram.following("natgeo")
newest = page.data[:20]

# Newest followers (25 a page)
followers = hh.instagram.followers("natgeo").data

# Walk pages lazily (stops fetching when you stop iterating)
for user in hh.instagram.following.iterate("natgeo", limit=500):
    ...

# Profile (includes numeric id and counts), posts, reels, stories
hh.instagram.profile("natgeo").data
hh.instagram.posts("natgeo"); hh.instagram.reels("natgeo", sort="views"); hh.instagram.stories("natgeo")

# TikTok
hh.tiktok.profile("tiktok")
hh.tiktok.posts("tiktok")                       # newest first
hh.tiktok.transcript("7300000000000000000")     # text + timed segments
hh.tiktok.search("coffee", type="users")

# Balance check (free)
hh.account()
```

Items are plain dicts (`TypedDict`): `user["username"]`, `video["counts"]["views"]`.

## Errors

Catch `HandleHaulError` (or a subclass) and branch on `e.code`:

- `PrivateAccountError` (403 `private_account`), `UserNotFoundError` (404 `user_not_found`): show a friendly message.
- `InsufficientCreditsError` (402 `insufficient_credits`, `promo_limit`): out of credits; do not retry.
- `AuthenticationError` (401 `missing_api_key` / `invalid_api_key`): configuration problem; do not retry.
- `RateLimitError` (429 `rate_limited`, `concurrency_limited`) and `ServerError` (5xx): the client already retried with backoff and `Retry-After`; keep requests sequential or in a small queue.

## Facts to get right

- Instagram follow lists are newest first (`page.meta["order"] == "newest_first"`). Instagram shares no follow dates: to date follows, snapshot and compare.
- An account missing from one call is not an unfollow; confirm over several calls.
- Public accounts only.
- Docs: https://api.handlehaul.com/docs · OpenAPI: https://api.handlehaul.com/openapi.json · All docs for LLMs: https://api.handlehaul.com/llms-full.txt
