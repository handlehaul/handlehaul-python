<a href="https://handlehaul.com"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/handlehaul/handlehaul-python/main/.github/assets/logo-on-dark.png"><img src="https://raw.githubusercontent.com/handlehaul/handlehaul-python/main/.github/assets/logo.png" alt="HandleHaul" width="233" height="48"></picture></a>

The official Python client for the [HandleHaul API](https://handlehaul.com): public social media data as JSON, from 14 platforms.

```bash
pip install handlehaul
```

```python
from handlehaul import HandleHaul

hh = HandleHaul()  # reads HANDLEHAUL_API_KEY
profile = hh.instagram.profile("natgeo")
print(profile.data["username"], profile.data["counts"])
# natgeo {'followers': 34026, 'following': 426, 'posts': 56}  (sample data, from a test key)
```

Every method returns the JSON the API sends: `data`, `meta`, and `pagination` on lists.

```json
{
  "data": { "id": "87873026", "username": "natgeo", "is_private": false, "counts": { "followers": 34026, "following": 426, "posts": 56 } },
  "meta": { "request_id": "req_...", "credits_charged": 0 }
}
```

(Shortened. The types list every field.) `data` holds plain dicts, typed with `TypedDict`. `raw` has the whole answer. Python 3.9+, built on [httpx](https://www.python-httpx.org/).

## API key

Create a key at [api.handlehaul.com/signup](https://api.handlehaul.com/signup) and set it as `HANDLEHAUL_API_KEY`, or pass it: `HandleHaul(api_key=...)`.

The key spends your credits, so keep it on your server. Never put it in client-side code or in a notebook you share.

## Errors

A failed call raises a `HandleHaulError`. Failed calls are free.

```python
from handlehaul import HandleHaulError, NotFoundError, PrivateAccountError

try:
    hh.instagram.followers("someone")
except PrivateAccountError:
    print("This account is private.")
except NotFoundError:
    print("No such account.")
except HandleHaulError as e:
    print(e.status, e.code, e.message, e.request_id)
```

| Class | HTTP | What to do |
|---|---|---|
| `InvalidRequestError` | 400 | Fix the request. `e.param` and `e.allowed` name the parameter and its values when the API sends them |
| `AuthenticationError` | 401 | Check the key |
| `InsufficientCreditsError` | 402 | Add credits in the dashboard |
| `PermissionDeniedError` | 403 | Read `e.code`: the account, the key or the item does not allow it |
| `PrivateAccountError` | 403 | Public accounts only. A subclass of `PermissionDeniedError` |
| `NotFoundError` | 404 | The account, post or item is not there. `UserNotFoundError` is a subclass |
| `RateLimitError` | 429 | Slow down. `e.retry_after` is in seconds |
| `ServerError` | 5xx | Try again later. Also raised when a 502, 503 or 504 has no JSON body |
| `HandleHaulConnectionError`, `HandleHaulTimeoutError` | none | The network failed, or the call took too long |

Every error has `status`, `code`, `message`, `request_id`, `details` and `docs`. `doc_url`, `retryable`, `param` and `allowed` are set when the API sends them. Branch on `code`, not on `message`: [all codes](https://api.handlehaul.com/docs/errors).

## Retries and timeouts

`429`, `500`, `502`, `503`, `504`, network errors and timeouts are tried again twice, with a growing delay. When the API sends `Retry-After`, the client waits that long. If it asks for more than `max_retry_after` (30 seconds), the error is raised at once. No other 4xx is retried.

```python
hh = HandleHaul(timeout=30, max_retries=3)  # defaults: 60 seconds, 2
hh.tiktok.profile("nasa", timeout=10)  # for one call
```

Speed limits are per account, shared by all its keys. `hh.account()` returns yours, with your balance, and is free.

## Paging

A list method returns one `Page`. `.iterate()` walks the rows and `.pages()` walks the pages. Both fetch a page only when you need it, and each page is one billed call.

```python
for user in hh.instagram.followers.iterate("natgeo", limit=100):
    print(user["id"], user["username"])

for page in hh.tiktok.posts.pages("nasa", max_pages=3):
    print(len(page), page.meta["credits_charged"])
```

- A list can end early. `limit` is a maximum, and `page.truncated` is `True` when the API knows that rows are missing. For totals, read `counts` on the profile.
- Follow lists do not promise an order. Compare rows by `id`. `page.meta["order"]` says how each page is sorted.
- To page by hand, send `page.next_cursor` back as `cursor`, unchanged.

## Platforms

`hh.instagram`, `hh.tiktok`, and in beta `hh.youtube`, `hh.reddit`, `hh.x`, `hh.telegram`, `hh.bluesky`, `hh.pinterest`, `hh.threads`, `hh.twitch`, `hh.snapchat`, `hh.facebook`, `hh.soundcloud` and `hh.linktree`. Beta platforms may get new fields.

```python
hh.youtube.transcript("dQw4w9WgXcQ")
hh.reddit.subreddit_posts("python", sort="top", time="week")
hh.x.posts("nasa")

videos = hh.tiktok.posts("nasa")
hh.tiktok.transcript(videos.data[0]["id"])
```

[All methods](https://github.com/handlehaul/handlehaul-python/blob/main/api.md). For a route that is newer than your version, use `hh.get("/path", params)`.

Accounts can be named by handle or id. On Instagram and TikTok lists, a username we have to look up costs 1 extra credit, so store the `id` and send it next time. `meta["credits_charged"]` has the cost of every call. [Prices](https://handlehaul.com/pricing).

## Async

`AsyncHandleHaul` has the same methods.

```python
import asyncio
from handlehaul import AsyncHandleHaul

async def main() -> None:
    async with AsyncHandleHaul() as hh:
        profile = await hh.instagram.profile("natgeo")
        print(profile.data["counts"])
        async for user in hh.instagram.followers.iterate("natgeo", limit=100):
            print(user["username"])

asyncio.run(main())
```

In a web app, create one client for the lifetime of the app: see [`examples/fastapi_app.py`](https://github.com/handlehaul/handlehaul-python/blob/main/examples/fastapi_app.py).

## Test keys

Keys that start with `hh_test_` return sample data and cost nothing. On Instagram and TikTok, `private_name`, `ghost_name` and `hidden_name` answer like a private account, a missing account and a hidden list.

## Links

- [API docs](https://api.handlehaul.com/docs) and [OpenAPI document](https://api.handlehaul.com/openapi.json)
- [JavaScript SDK and CLI](https://github.com/handlehaul/handlehaul-js), [MCP server](https://github.com/handlehaul/handlehaul-mcp) and [agent skill](https://github.com/handlehaul/handlehaul-skill)
- [Examples](https://github.com/handlehaul/handlehaul-python/tree/main/examples), [changelog](https://github.com/handlehaul/handlehaul-python/blob/main/CHANGELOG.md) and [notes for coding agents](https://github.com/handlehaul/handlehaul-python/blob/main/AGENTS.md)
- Support: [support@handlehaul.com](mailto:support@handlehaul.com)

To work on this package: `pip install -e ".[dev]"`, then `pytest` (no network, no key), `mypy` and `ruff check src tests examples scripts`. `python scripts/pull_spec.py` and `python scripts/generate.py` update the generated code from the live API, and `python scripts/pull_spec.py --check` fails when a route is missing.

HandleHaul is operated by Oxynlabs, LLC and is not affiliated with Instagram, Meta, TikTok, YouTube, Google, Reddit, X, Telegram, Bluesky, Pinterest, Threads, Twitch, Snapchat, Facebook, SoundCloud or Linktree.

MIT © Oxynlabs, LLC
