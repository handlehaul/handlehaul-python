# Changelog

All notable changes to this package are documented here. This project follows [Semantic Versioning](https://semver.org/).

## Unreleased

- The live-key warning under Pyodide now also fires for `hh_live_` keys (HandleHaul's key prefix); older `kd_live_` keys still trigger it.
- README, AGENTS.md and llms.txt: the API now covers 8 platforms. Instagram and TikTok keep their typed methods; YouTube, Reddit, X, Telegram, Bluesky and Pinterest (beta) are called with `hh.get()`. Sandbox keys are `hh_test_`, and pricing points to handlehaul.com/pricing.

## 0.1.1 (2026-12-02)

- `hh.instagram` methods now call the platform-prefixed paths `/v1/instagram/...` (for example `/v1/instagram/users/{user}/followers`), matching `/v1/tiktok/...`. Method names are unchanged, and the old unprefixed paths keep working on the API.

## 0.1.0 (2026-12-01)

First release.

- `HandleHaul` (sync) and `AsyncHandleHaul` (async) clients for all 54 HandleHaul API v1 routes, generated from the OpenAPI spec.
- `hh.instagram`: profiles, newest-first followers and following, posts, reels, tagged, reposts, stories, highlights, account details, related accounts, posts and post stats, comments and replies, likers, hashtags, places, audio, search (users, hashtags, places, audio) and URL resolve.
- `hh.tiktok`: profiles, posts, reposts, liked, followers, following, playlists, stories, suggested accounts, posts, comments and replies, transcripts (by post or URL), music, hashtags and search.
- `account()`, `status()` and `get()` for any v1 route.
- `.iterate()` and `.pages()` on every paginated method (lazy iterators that follow `next_cursor`, with `limit` and `max_pages`).
- Typed exceptions (`HandleHaulError` and subclasses, including `PrivateAccountError` and `UserNotFoundError`) with `status`, `code`, `request_id`, `retry_after`; `ErrorCode` literal of every API error code.
- Retries with exponential backoff and jitter on 429/5xx/network errors, honouring `Retry-After`.
- Per-client and per-call `timeout`; bring your own `httpx` client.
- `meta.warning` surfaced as `HandleHaulWarning` (or `on_warning`).
- `py.typed`, `TypedDict` response items. Python 3.9+.
