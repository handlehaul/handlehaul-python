<a href="https://handlehaul.com"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/handlehaul/handlehaul-python/main/.github/assets/logo-on-dark.png"><img src="https://raw.githubusercontent.com/handlehaul/handlehaul-python/main/.github/assets/logo.png" alt="HandleHaul" width="233" height="48"></picture></a>

# handlehaul

[![PyPI](https://img.shields.io/pypi/v/handlehaul.svg?color=0A0A0A)](https://pypi.org/project/handlehaul/)
[![Python](https://img.shields.io/pypi/pyversions/handlehaul.svg?color=0A0A0A)](https://pypi.org/project/handlehaul/)
[![CI](https://github.com/handlehaul/handlehaul-python/actions/workflows/ci.yml/badge.svg)](https://github.com/handlehaul/handlehaul-python/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-0A0A0A.svg)](LICENSE)

Official Python client for the [HandleHaul API](https://handlehaul.com), one API for public social media data: give it a handle, get public data back as clean JSON.

The API covers 14 platforms with 95 endpoints. Instagram (41) and TikTok (19) are generally available; YouTube, Reddit, X, Telegram, Bluesky, Pinterest, Threads, Twitch, Snapchat, Facebook, SoundCloud and Linktree are in beta. This package has typed methods for Instagram and TikTok; call the beta platforms with `hh.get()`, as shown in [Other platforms (beta)](#other-platforms-beta).

- **Instagram:** profiles, followers and following in real **newest-first** order, following search, posts, reels, long-form videos, tagged posts, stories, highlights, Add Yours, comments, likers, post insights, hashtags, places, audio, search, oEmbed and URL resolve.
- **TikTok:** profiles, videos and photo posts, reposts, liked videos, followers and following, playlists, stories, comments and replies, **transcripts**, music, hashtags and search.
- **Sync and async:** `HandleHaul` and `AsyncHandleHaul`, built on `httpx` (the only dependency). Python 3.9+.
- **Typed:** `py.typed`, `TypedDict` items, a fully annotated method for each of 63 routes (Instagram, TikTok, account and status), generated from the [OpenAPI spec](https://api.handlehaul.com/openapi.json).
- **Batteries included:** auto-pagination iterators, retries with backoff that honour `Retry-After`, timeouts, typed exceptions, and what every call cost in `meta`.

Public data only: private accounts answer `403 private_account`, and that call is free.

## Install

```bash
pip install handlehaul
# or: uv add handlehaul / poetry add handlehaul
```

Get an API key at [api.handlehaul.com/signup](https://api.handlehaul.com/signup) (email code or Google) and set it as `HANDLEHAUL_API_KEY` on your server. Sandbox keys (`hh_test_...`) return sample data at no cost.

## Quickstart

```python
from handlehaul import HandleHaul

hh = HandleHaul()  # reads the HANDLEHAUL_API_KEY environment variable
page = hh.instagram.following("natgeo")
print(page.data[0]["username"])  # the account @natgeo followed most recently
```

TikTok works the same way:

```python
videos = hh.tiktok.posts("tiktok").data          # newest first
transcript = hh.tiktok.transcript(videos[0]["id"]).data
print(transcript["text"])
```

## Instagram

Every Instagram method lives on `hh.instagram`. `user` is a numeric id (cheapest) or a username (`"natgeo"`, `"@natgeo"`).

```python
ig = hh.instagram

# Profiles
profile = ig.profile("natgeo").data          # includes the numeric id and counts
ig.profile_by_username("natgeo")
ig.profile_by_id("787132")
ig.account_details("natgeo")                  # joined, country, former username count

# Followers and following, newest first: position 1 = most recent
ig.followers("natgeo")                        # up to 25 a page
ig.following("natgeo")                        # up to about 200 a page
ig.search_following("natgeo", q="nasa")       # does @natgeo follow @nasa?

# Content
ig.posts("natgeo")
ig.reels("natgeo", sort="views")
ig.tagged("natgeo"); ig.reposts("natgeo")
ig.stories("natgeo"); ig.highlights("natgeo"); ig.highlight("17900000000000000")
ig.longform("natgeo")                         # long-form "Features" episodes
ig.related("natgeo", with_posts=True)         # similar accounts, each with recent_posts and social_context

# Posts, comments, likers
ig.post("https://www.instagram.com/p/C0abc123/")
ig.post_stats(["C0abc123", "C0def456"])       # 1 to 20 posts in one call
ig.post_insights("C0abc123")                  # likes, comments, created_at, boosted
ig.post_comments("C0abc123", sort="newest")   # or "top", "verified"
ig.post_likers("C0abc123")
likers = ig.post_likers_all("C0abc123")       # up to about 100 likers in one call
likers.meta["truncated"]                      # True = partial, False = complete, None = likes hidden
ig.embed("https://www.instagram.com/reel/C0abc123/")  # oEmbed data, or where an instagram.com/s/ link points
ig.comment_replies("17800000000000000", post="C0abc123")
ig.comment_likers("17800000000000000")

# Hashtags, places, audio, search
ig.hashtag("travel"); ig.hashtag_posts("travel")
ig.place("213385402"); ig.place_posts("213385402", sort="recent")
ig.audio("1000000000000000"); ig.audio_reels("1000000000000000"); ig.audio_trending()
ig.search_users("coffee"); ig.search_hashtags("coffee"); ig.search_audio("coffee"); ig.search_posts("coffee")
ig.search_places(q="cafe")                    # or lat=..., lng=...

# Add Yours stickers (template_id comes from a story's add_yours field)
ig.add_yours_template("18012345678901234")
joined = ig.add_yours_participants("18012345678901234").data
ig.add_yours_stories("18012345678901234", user_ids=[u["id"] for u in joined[:20]])  # or "1,2,3"

# Any instagram.com link to its type and ids (free)
ig.resolve("https://www.instagram.com/reel/C0abc123/")
```

Instagram does not share follow dates with anyone. To know *when* a follow happened, save the first page on a schedule and compare: see [`examples/new_followers_diff.py`](examples/new_followers_diff.py). An account missing from a single call is not an unfollow (a page can come back one row short); confirm over several calls before acting on it.

Want newest-first order on every call? Pass `strict_order=True` to `followers()` / `following()`: the API keeps asking for that order even when it is slow to get (followers can take about 10 seconds). It never causes an error, so still check `meta["order"]`, which every follow list carries.

## TikTok

Every TikTok method lives on `hh.tiktok`. `user` is a TikTok handle (with or without `@`), a numeric user id, or a `secUid` (an id or `secUid` never pays the handle lookup).

```python
tt = hh.tiktok

tt.profile("tiktok")                          # bio, flags, follower/following/like/video counts
tt.posts("tiktok")                            # videos and photo posts, newest first
tt.reposts("tiktok"); tt.liked("tiktok")      # liked only when the list is public
tt.followers("tiktok"); tt.following("tiktok")
tt.playlists("tiktok"); tt.stories("tiktok"); tt.suggested("tiktok")

tt.post("7300000000000000000")                # id or tiktok.com URL
tt.post_comments("7300000000000000000")
tt.comment_replies("7300000000000000001", post="7300000000000000000")
tt.transcript("7300000000000000000", lang="en")
tt.transcript_by_url(url="https://www.tiktok.com/@tiktok/video/7300000000000000000")

tt.music("6800000000000000000"); tt.music_posts("6800000000000000000")
tt.hashtag("fyp"); tt.hashtag_posts("fyp")
tt.search("coffee", type="videos", region="US")  # top | users | videos | photo | live | music
```

Every TikTok method also takes `raw=True` to get TikTok's own JSON in `data` instead of HandleHaul's fields (same price).

## Other platforms (beta)

YouTube (8 endpoints), Reddit (5), X (3), Telegram (1), Bluesky (3), Pinterest (2), Threads (5), Twitch (2), Snapchat (2), Facebook (2), SoundCloud (1) and Linktree (1) are in beta. They use the same API key, the same `data` / `pagination` / `meta` envelope and the same credits as Instagram and TikTok. Beta means the routes and fields are stable enough to build on, and fields may still be added. This package has no typed methods for them yet: `hh.get(path, params)` calls any `/v1` path with the same auth, retries, timeouts and exceptions, and returns the JSON body as a `dict`.

```python
from urllib.parse import quote

channel = hh.get("/youtube/channels/@nasa")["data"]
print(channel["title"], channel["counts"])

hh.get("/youtube/videos/dQw4w9WgXcQ/transcript", {"lang": "en"})
hh.get("/reddit/subreddits/python/posts", {"sort": "top", "time": "week", "limit": 50})
hh.get("/x/posts/" + quote("https://x.com/nasa/status/1234567890", safe=""))  # encode links in the path
hh.get("/telegram/channels/durov/posts")
hh.get("/threads/users/nasa/posts")  # the latest few posts, no cursor
hh.get("/facebook/search/pages", {"q": "nasa"})
hh.get("/twitch/channels/nasa/videos", {"sort": "views"})  # 20 a page, walk next_cursor as below

# Walk a cursor by hand: each page is one billed call
params = {"q": "espresso", "type": "video"}
for _ in range(2):
    body = hh.get("/youtube/search", params)
    for video in body["data"]:
        print(video["title"])
    cursor = body["pagination"]["next_cursor"]
    if not cursor:
        break
    params["cursor"] = cursor
```

A Threads or Facebook account that does not exist answers `502 upstream_unavailable` (a `ServerError`, retried like any 5xx before it is raised), and a missing Snapchat profile answers `404`; neither is charged.

`AsyncHandleHaul.get()` works the same way with `await`. Routes, parameters and fields per platform: [YouTube](https://api.handlehaul.com/docs/youtube-api), [Reddit](https://api.handlehaul.com/docs/reddit-api), [X](https://api.handlehaul.com/docs/x-api), [Telegram](https://api.handlehaul.com/docs/telegram-api), [Bluesky](https://api.handlehaul.com/docs/bluesky-api), [Pinterest](https://api.handlehaul.com/docs/pinterest-api), [Threads](https://api.handlehaul.com/docs/threads-api), [Twitch](https://api.handlehaul.com/docs/twitch-api), [Snapchat](https://api.handlehaul.com/docs/snapchat-api), [Facebook](https://api.handlehaul.com/docs/facebook-api), [SoundCloud](https://api.handlehaul.com/docs/soundcloud-api), [Linktree](https://api.handlehaul.com/docs/linktree-api).

## Async

```python
import asyncio
from handlehaul import AsyncHandleHaul

async def main() -> None:
    async with AsyncHandleHaul() as hh:
        profile, videos = await asyncio.gather(
            hh.instagram.profile("natgeo"),
            hh.tiktok.posts("tiktok"),
        )
        async for user in hh.instagram.followers.iterate("natgeo", limit=100):
            print(user["position"], user["username"])

asyncio.run(main())
```

In a web app (FastAPI and friends), create one `AsyncHandleHaul` for the app's lifetime, not one per request: see [`examples/fastapi_app.py`](examples/fastapi_app.py).

## Pagination

Every list method returns one `Page` (`data`, `pagination`, `meta`, plus `next_cursor` and `has_more`). To walk the cursor, use `.iterate()` for items or `.pages()` for whole pages. Both fetch lazily, so breaking out of the loop stops further (charged) calls.

```python
# The 500 most recent follows (3 pages of about 200)
for user in hh.instagram.following.iterate("natgeo", limit=500):
    print(user["position"], user["username"])

# Page by page, at most 4 pages
for page in hh.tiktok.followers.pages("tiktok", max_pages=4):
    print(len(page), page.meta["credits_charged"])

# Async
async for video in hh.tiktok.posts.iterate("tiktok", limit=50):
    ...

# Manual cursor
first = hh.instagram.posts("natgeo")
if first.has_more:
    second = hh.instagram.posts("natgeo", cursor=first.next_cursor)
```

Cursors are opaque and sealed: pass `next_cursor` back as-is, never build or edit one.

## Errors

Every failure raises a `HandleHaulError` subclass with `status`, `code`, `message`, `request_id`, `details`, `docs` and `retry_after`. Failed calls are never charged.

```python
from handlehaul import (
    HandleHaul, HandleHaulError, PrivateAccountError, UserNotFoundError,
    InsufficientCreditsError, RateLimitError,
)

hh = HandleHaul()
try:
    hh.instagram.following("someone")
except PrivateAccountError:
    ...  # public accounts only (free)
except UserNotFoundError:
    ...  # no such account
except InsufficientCreditsError:
    ...  # out of credits: buy a pack in the dashboard
except RateLimitError as e:
    ...  # still limited after the automatic retries; e.retry_after is in seconds
except HandleHaulError as e:
    print(e.status, e.code, e.message, e.request_id)
```

| Exception | HTTP | Codes |
|---|---|---|
| `InvalidRequestError` | 400 | `invalid_request`, `invalid_cursor` |
| `AuthenticationError` | 401 | `missing_api_key`, `invalid_api_key` |
| `InsufficientCreditsError` | 402 | `insufficient_credits`, `promo_limit` |
| `PermissionDeniedError` | 403 | `account_not_approved`, `account_suspended`, `account_closed`, `account_rejected`, `ip_not_allowed`, `purchase_locked` |
| `PrivateAccountError` | 403 | `private_account` (a `PermissionDeniedError`) |
| `NotFoundError` | 404 | `not_found` |
| `UserNotFoundError` | 404 | `user_not_found` (a `NotFoundError`) |
| `RateLimitError` | 429 | `rate_limited`, `promo_rate_limited`, `concurrency_limited`, `key_quota_exceeded`, `too_many_bad_keys` |
| `ServerError` | 5xx | `upstream_unavailable`, `upstream_timeout`, `service_busy`, `internal_error` |
| `OrderUnavailableError` | 503 | `order_unavailable` (a `ServerError`) |
| `PlatformDisabledError` | 503 | `platform_disabled` (a `ServerError`) |
| `HandleHaulConnectionError` | none | `connection_error` (network) |
| `HandleHaulTimeoutError` | none | `timeout` |

`handlehaul.ErrorCode` is a `Literal` of every code. Full list: [api.handlehaul.com/docs/errors](https://api.handlehaul.com/docs/errors).

## Retries and timeouts

`429`, `500`, `502`, `503`, `504`, network errors and timeouts are retried twice by default with exponential backoff and jitter. When the API sends `Retry-After`, the client waits exactly that long (up to `max_retry_after`, 30 s by default). Codes that waiting will not fix (`key_quota_exceeded`, `too_many_bad_keys`, `platform_disabled`) are not retried, and neither are 4xx errors.

```python
import os

hh = HandleHaul(
    api_key=os.environ["HANDLEHAUL_API_KEY"],  # default
    timeout=30.0,                              # seconds per attempt, default 60
    max_retries=3,                             # default 2
    max_retry_after=60.0,                      # default 30
)
hh.instagram.profile("natgeo", timeout=10.0)   # per call
```

Bring your own `httpx.Client` / `httpx.AsyncClient` (proxies, custom transports, test mocks) with `http_client=`. For a route this package has no method for (the beta platforms, or a newer route), `hh.get("/some/route", {"param": "value"})` returns the raw JSON body with the same auth, retries and errors.

## Credits, cache and meta

Every answer carries `meta`:

```python
page = hh.instagram.following("natgeo")
page.meta["credits_charged"]     # 1 (0 when cached)
page.meta["credits_remaining"]   # your balance
page.meta["cached"]              # True = served from cache, free
page.meta.get("lookup_credits")  # present when 1 credit paid for looking up a handle
page.meta.get("order")           # "newest_first" | "unspecified" (Instagram follow lists)
# post_likers_all() only: meta["truncated"] (True = partial, False = complete, None = like count hidden)
# and meta["like_count"]
page.meta["request_id"]          # quote it to support
```

Tip: profiles and list rows include the numeric `id`. Store it and pass the id instead of the username to skip the lookup credit. For an all-digit username write `"@12345"` or pass `by="username"`. Every data method accepts `fresh=True` to skip the cache (charged as a live call).

Check your balance and limits without being charged with `hh.account()`. `hh.status()` needs no key.

## Sandbox keys

Keys that start with `hh_test_` return realistic sample data in exactly the live schema, are free and never fetch anything live. Use them in development and CI. Special usernames test your error handling: `private_anything` (403), `ghost_anything` (404), `hidden_anything` (empty list with `meta["list_hidden"]`). Code written against a test key works unchanged with an `hh_live_` key.

## Keep your key on the server

The API key is a secret that spends your credits. Keep it in an environment variable or secret manager on your server, never in client-side code or the repository. If the API flags an unsafe integration (for example a live key sent from a browser), it adds `meta["warning"]`; the client surfaces it once as a `HandleHaulWarning` (or through your `on_warning` callback).

## All methods

Instagram (`hh.instagram`):

| Method | Endpoint | Returns |
|---|---|---|
| `profile(user, by=)` | `GET /v1/instagram/users/{user}` | `Response[Profile]` |
| `profile_by_username(username)` | `GET /v1/instagram/users/by-username/{username}` | `Response[Profile]` |
| `profile_by_id(user_id)` | `GET /v1/instagram/users/by-id/{id}` | `Response[Profile]` |
| `followers(user, by=, strict_order=)` | `GET /v1/instagram/users/{user}/followers` | `Page[FollowItem]`, newest first |
| `following(user, by=, strict_order=)` | `GET /v1/instagram/users/{user}/following` | `Page[FollowItem]`, newest first |
| `posts(user, by=)` | `GET /v1/instagram/users/{user}/posts` | `Page[Post]` |
| `reels(user, sort=, by=)` | `GET /v1/instagram/users/{user}/reels` | `Page[Media]` |
| `tagged(user, by=)` | `GET /v1/instagram/users/{user}/tagged` | `Page[Media]` |
| `reposts(user, by=)` | `GET /v1/instagram/users/{user}/reposts` | `Page[Media]` |
| `stories(user, by=)` | `GET /v1/instagram/users/{user}/stories` | `Page[Story]` |
| `highlights(user, by=)` | `GET /v1/instagram/users/{user}/highlights` | `Page[Highlight]` |
| `account_details(user, by=)` | `GET /v1/instagram/users/{user}/account-details` | `Response[AccountDetails]` |
| `search_following(user, q=, by=)` | `GET /v1/instagram/users/{user}/following/search` | `Page[User]` (accounts `user` follows that match `q`) |
| `longform(user, by=)` | `GET /v1/instagram/users/{user}/longform` | `Page[Longform]` |
| `related(user, with_posts=, by=)` | `GET /v1/instagram/users/{user}/related` | `Page[SuggestedUser]` (`recent_posts`, `social_context` with `with_posts=True`) |
| `search_users(q)` | `GET /v1/instagram/search/users` | `Page[User]` |
| `search_hashtags(q)` | `GET /v1/instagram/search/hashtags` | `Page[Hashtag]` |
| `search_places(q=, lat=, lng=)` | `GET /v1/instagram/search/places` | `Page[Place]` |
| `search_audio(q)` | `GET /v1/instagram/search/audio` | `Page[Audio]` |
| `search_posts(q)` | `GET /v1/instagram/search/posts` | `Page[Media]` |
| `post(post)` | `GET /v1/instagram/posts/{post}` | `Response[Media]` |
| `post_stats(ids)` | `GET /v1/instagram/posts/stats` | `Response[List[MediaStats]]` |
| `post_insights(post)` | `GET /v1/instagram/posts/{post}/insights` | `Response[PostInsights]` |
| `post_comments(post, sort=)` | `GET /v1/instagram/posts/{post}/comments` | `Page[Comment]` (`sort`: `top`, `newest`, `verified`) |
| `post_likers(post)` | `GET /v1/instagram/posts/{post}/likers` | `Page[User]` |
| `post_likers_all(post)` | `GET /v1/instagram/posts/{post}/likers/all` | `Page[User]`, one page of up to about 100 to 200 (`meta["truncated"]`, `meta["like_count"]`) |
| `embed(url)` | `GET /v1/instagram/oembed` | `Response[Embed]` |
| `comment_replies(comment_id, post=)` | `GET /v1/instagram/comments/{comment}/replies` | `Page[Comment]` |
| `comment_likers(comment_id)` | `GET /v1/instagram/comments/{comment}/likers` | `Page[User]` |
| `story(story_id)` | `GET /v1/instagram/stories/{story}` | `Response[Story]` |
| `highlight(highlight_id)` | `GET /v1/instagram/highlights/{highlight}` | `Page[Story]` |
| `hashtag(tag)` | `GET /v1/instagram/hashtags/{tag}` | `Response[Hashtag]` |
| `hashtag_posts(tag)` | `GET /v1/instagram/hashtags/{tag}/posts` | `Page[Media]` |
| `place(place_id)` | `GET /v1/instagram/places/{place}` | `Response[Place]` |
| `place_posts(place_id, sort=)` | `GET /v1/instagram/places/{place}/posts` | `Page[Media]` |
| `audio(audio_id)` | `GET /v1/instagram/audio/{audio}` | `Response[Audio]` |
| `audio_reels(audio_id)` | `GET /v1/instagram/audio/{audio}/reels` | `Page[Media]` |
| `audio_trending()` | `GET /v1/instagram/audio/trending` | `Page[Audio]` |
| `add_yours_template(template)` | `GET /v1/instagram/add-yours/{template}` | `Response[AddYoursTemplate]` |
| `add_yours_participants(template)` | `GET /v1/instagram/add-yours/{template}/participants` | `Page[User]` |
| `add_yours_stories(template, user_ids=)` | `GET /v1/instagram/add-yours/{template}/stories` | `Page[Story]` (1 to 20 user ids: a list or `"1,2"`) |
| `resolve(url)` | `GET /v1/instagram/resolve` | `Response[ResolveResult]` (free) |

TikTok (`hh.tiktok`):

| Method | Endpoint | Returns |
|---|---|---|
| `profile(user)` | `GET /v1/tiktok/users/{user}` | `Response[TikTokProfile]` |
| `posts(user)` | `GET /v1/tiktok/users/{user}/posts` | `Page[TikTokPost]`, newest first |
| `reposts(user)` | `GET /v1/tiktok/users/{user}/reposts` | `Page[TikTokPost]` |
| `liked(user)` | `GET /v1/tiktok/users/{user}/liked` | `Page[TikTokPost]` |
| `followers(user)` | `GET /v1/tiktok/users/{user}/followers` | `Page[TikTokUser]` |
| `following(user)` | `GET /v1/tiktok/users/{user}/following` | `Page[TikTokUser]` |
| `playlists(user)` | `GET /v1/tiktok/users/{user}/playlists` | `Page[TikTokPlaylist]` |
| `stories(user)` | `GET /v1/tiktok/users/{user}/stories` | `Page[TikTokPost]` |
| `suggested(user)` | `GET /v1/tiktok/users/{user}/suggested` | `Page[TikTokUser]` (one page) |
| `post(post)` | `GET /v1/tiktok/posts/{post}` | `Response[TikTokPost]` |
| `post_comments(post)` | `GET /v1/tiktok/posts/{post}/comments` | `Page[TikTokComment]` |
| `comment_replies(comment_id, post=)` | `GET /v1/tiktok/comments/{comment}/replies` | `Page[TikTokComment]` |
| `transcript(post, lang=)` | `GET /v1/tiktok/posts/{post}/transcript` | `Response[TikTokTranscript]` |
| `transcript_by_url(url=, id=, lang=)` | `GET /v1/tiktok/post/transcript` | `Response[TikTokTranscript]` |
| `music(music)` | `GET /v1/tiktok/music/{music}` | `Response[TikTokMusic]` |
| `music_posts(music)` | `GET /v1/tiktok/music/{music}/posts` | `Page[TikTokPost]` |
| `hashtag(tag)` | `GET /v1/tiktok/hashtags/{tag}` | `Response[TikTokHashtag]` |
| `hashtag_posts(tag)` | `GET /v1/tiktok/hashtags/{tag}/posts` | `Page[TikTokPost]` |
| `search(q, type=, region=)` | `GET /v1/tiktok/search` | `Page[TikTokSearchResult]` |

Account and service (on the client):

| Method | Endpoint | Returns |
|---|---|---|
| `account()` | `GET /v1/account` | `Response[Account]` (free) |
| `status()` | `GET /v1/status` | `Response[Status]` (no key) |
| `get(path, params)` | any `GET /v1/...`, including the beta platforms | raw JSON `dict` |

Every method that returns a `Page` and takes a cursor also has `.iterate()` and `.pages()`. All data methods accept `fresh=True` and a per-call `timeout=`.

## Pricing

1 credit per successful call on every platform, a following page included; +1 credit when a handle has to be looked up first (send numeric ids to skip it). Cache hits, failed calls and our own 429s are free, and every answer shows its cost in `meta["credits_charged"]`. Buy credits with a plan, or pay as you go from $20 at $2.50 per 1,000 calls with no plan needed ($2.00 per 1,000 for extra credits on a plan). Credits are kept until used. See [handlehaul.com/pricing](https://handlehaul.com/pricing).

## MCP server for AI assistants

Prefer asking in plain words? The hosted HandleHaul MCP server gives Claude, Cursor, VS Code Copilot, Codex and other assistants the same endpoints, beta platforms included, with the same key: [api.handlehaul.com/docs/mcp](https://api.handlehaul.com/docs/mcp).

## Development

```bash
pip install -e ".[dev]"
pytest                      # mocked transport, no network or key needed
ruff check . && mypy
```

`src/handlehaul/_client.py` is generated from [`scripts/openapi.json`](scripts/openapi.json), a snapshot of the live spec. To pick up new routes:

```bash
curl -s https://api.handlehaul.com/openapi.json -o scripts/openapi.json
python scripts/generate.py && ruff format src
```

## Links

- Website: [handlehaul.com](https://handlehaul.com)
- Docs: [api.handlehaul.com/docs](https://api.handlehaul.com/docs)
- OpenAPI 3.1 spec: [api.handlehaul.com/openapi.json](https://api.handlehaul.com/openapi.json)
- Pricing: [handlehaul.com/pricing](https://handlehaul.com/pricing)
- All docs for LLMs: [api.handlehaul.com/llms-full.txt](https://api.handlehaul.com/llms-full.txt)
- Notes for coding agents: [AGENTS.md](AGENTS.md)
- Support: [support@handlehaul.com](mailto:support@handlehaul.com)

## License

MIT © Oxynlabs, LLC. HandleHaul is operated by Oxynlabs, LLC and is not affiliated with Instagram, Meta, TikTok, YouTube, Google, Reddit, X, Telegram, Bluesky, Pinterest, Threads, Twitch, Snapchat, Facebook, SoundCloud or Linktree.
