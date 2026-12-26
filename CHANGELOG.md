# Changelog

All notable changes to this package are documented here. This project follows [Semantic Versioning](https://semver.org/).

## Unreleased

- Pricing notes updated: a page of Instagram followers or following costs 2 credits. Accounts that paid before December 26, 2026 keep 1.

## 0.3.0 (2026-12-26)

Typed methods for all 14 platforms. Nothing was removed or renamed.

- New: `hh.youtube`, `hh.reddit`, `hh.x`, `hh.telegram`, `hh.bluesky`, `hh.pinterest`, `hh.threads`, `hh.twitch`, `hh.snapchat`, `hh.facebook`, `hh.soundcloud` and `hh.linktree` (beta), sync and async, with a `TypedDict` for every answer. The client covers all 98 routes of the API. See [api.md](api.md).
- Errors have `doc_url`, `retryable`, `param` and `allowed` when the API sends them. `retryable` False stops the automatic retries.
- A 502, 503 or 504 without a JSON body raises a `ServerError` with a clear message and the code `upstream_unavailable`, `service_busy` or `upstream_timeout`. Before, the code was `internal_error`.
- Paging stops when a page returns the cursor it was asked for. New: `page.truncated`.
- New error codes in `ErrorCode`: `post_not_found`, `item_not_found`, `transcript_not_found`, `video_unavailable` and `geo_restricted`.
- New fields: `FollowItem.latest_reel_media`, `Audio.reel_count_exact` and `TikTokPost.is_pinned`.
- `Status["sources"]` is deprecated.
- Shorter README. Samples no longer use ids that do not exist.

## 0.2.2 (2026-12-23)

- Docs only, no code changes: Instagram followers and following no longer promise an order. Compare rows by `id`; `meta.order` says what order each page came in, and newest-first access is on request ([contact us](https://handlehaul.com/contact)). `strict_order` keeps working.
- The new-followers example now compares the whole list by `id`.
- Pricing notes updated: 1 credit per successful call, prepaid credits last 6 months from purchase, unused plan credits roll over one month.

## 0.2.1 (2026-12-18)

- Docs only, no code changes: README, AGENTS.md, llms.txt and the pyproject description now cover 14 platforms and 95 endpoints. The 6 new beta platforms, Threads (5 endpoints), Twitch (2), Snapchat (2), Facebook (2), SoundCloud (1) and Linktree (1), have no typed methods: call them with `hh.get()` like the other beta platforms. README links each platform's docs page and updates the not-affiliated line.

## 0.2.0 (2026-12-17)

Nine new Instagram methods; the client now covers all 63 Instagram, TikTok and account routes of the HandleHaul API v1 (42 on `hh.instagram` including `resolve()`, 19 on `hh.tiktok`, plus `account()` and `status()`).

- `instagram.search_following(user, q=)`: search inside the accounts a user follows (does A follow B?).
- `instagram.post_likers_all(post)`: a post's likers in one call. Instagram returns at most about 100 (up to about 200 on some posts), so this is not every liker: `meta["truncated"]` is True when the list is partial, False when it is complete, None when the post hides its like count, and `meta["like_count"]` is the post's count.
- `instagram.search_posts(q)`: posts and reels for a keyword.
- `instagram.embed(url)`: oEmbed data for a post or reel URL, or what an instagram.com/s/ share link points to (`Embed`).
- `instagram.longform(user)`: an account's long-form videos (the profile's Features episodes), typed `Longform`.
- `instagram.post_insights(post)`: likes, comments, type, creation time and whether the post ran as a boosted ad (`PostInsights`).
- `instagram.add_yours_template(template)`, `instagram.add_yours_participants(template)` and `instagram.add_yours_stories(template, user_ids=...)` (1 to 20 ids, a list or one comma-separated string) for Add Yours stickers. `Story` gains `add_yours` (`template_id`, `text`, `participant_count`).
- `instagram.related(user, with_posts=True)`: up to 30 similar accounts, each with `recent_posts` and `social_context` (same price). Rows are typed `SuggestedUser`.
- `CommentsSort` gains `"verified"`; `ListMeta` gains `truncated` and `like_count`; `Account["plan"]` is `payg`, `starter`, `growth` or `pro`.
- `strict_order=True` on followers and following no longer answers `order_unavailable`: it asks for newest-first order even when that is slow. Check `meta["order"]`.
- The beta platforms (YouTube, Reddit, X, Telegram, Bluesky, Pinterest) have no typed methods yet: reach them with `hh.get()`. The generator skips their routes, so pulling a newer spec does not break.
- The live-key warning under Pyodide now also fires for `hh_live_` keys (HandleHaul's key prefix); older `kd_live_` keys still trigger it.
- README, AGENTS.md and llms.txt: the API now covers 8 platforms. Instagram and TikTok keep their typed methods; YouTube, Reddit, X, Telegram, Bluesky and Pinterest (beta) are called with `hh.get()`. Sandbox keys are `hh_test_`, and pricing points to handlehaul.com/pricing.
- Generated docstrings no longer repeat the summary.
- Every successful call costs 1 credit (+1 when a username must be looked up on a user list); `hh_test_` keys return sample data for free; private accounts answer `403 private_account` (free).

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
