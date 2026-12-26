# Methods

Generated from the [OpenAPI document](https://api.handlehaul.com/openapi.json) by `scripts/generate.py`. Do not edit.

- `AsyncHandleHaul` has the same methods: `await` them.
- `name=` is required, `name=None` is optional. Every method also takes `timeout=`. Data methods take `fresh=True`, and TikTok methods (except transcripts) `raw=True`.
- Methods marked "iterable" take `cursor=` and have `.iterate()` and `.pages()`. The other lists answer in one page.
- Beta platforms may get new fields.

## Account

| Method | Endpoint | Returns |
|---|---|---|
| `status()` | `GET /v1/status` | `Response[Status]` |
| `account()` | `GET /v1/account` | `Response[Account]` |

## Instagram

| Method | Endpoint | Returns |
|---|---|---|
| `instagram.profile_by_username(username)` | `GET /v1/instagram/users/by-username/{username}` | `Response[Profile]` |
| `instagram.profile_by_id(user_id)` | `GET /v1/instagram/users/by-id/{id}` | `Response[Profile]` |
| `instagram.profile(user, by=None)` | `GET /v1/instagram/users/{user}` | `Response[Profile]` |
| `instagram.followers(user, by=None, strict_order=None)` | `GET /v1/instagram/users/{user}/followers` | `Page[FollowItem]` (iterable) |
| `instagram.following(user, by=None, strict_order=None)` | `GET /v1/instagram/users/{user}/following` | `Page[FollowItem]` (iterable) |
| `instagram.posts(user, by=None)` | `GET /v1/instagram/users/{user}/posts` | `Page[Post]` (iterable) |
| `instagram.search_users(q)` | `GET /v1/instagram/search/users` | `Page[User]` (iterable) |
| `instagram.reels(user, sort=None, by=None)` | `GET /v1/instagram/users/{user}/reels` | `Page[Media]` (iterable) |
| `instagram.tagged(user, by=None)` | `GET /v1/instagram/users/{user}/tagged` | `Page[Media]` (iterable) |
| `instagram.reposts(user, by=None)` | `GET /v1/instagram/users/{user}/reposts` | `Page[Media]` (iterable) |
| `instagram.stories(user, by=None)` | `GET /v1/instagram/users/{user}/stories` | `Page[Story]` (iterable) |
| `instagram.highlights(user, by=None)` | `GET /v1/instagram/users/{user}/highlights` | `Page[Highlight]` (iterable) |
| `instagram.account_details(user, by=None)` | `GET /v1/instagram/users/{user}/account-details` | `Response[AccountDetails]` |
| `instagram.related(user, with_posts=None, by=None)` | `GET /v1/instagram/users/{user}/related` | `Page[SuggestedUser]` (iterable) |
| `instagram.post_stats(ids)` | `GET /v1/instagram/posts/stats` | `Response[List[MediaStats]]` |
| `instagram.post(post)` | `GET /v1/instagram/posts/{post}` | `Response[Media]` |
| `instagram.post_comments(post, sort=None)` | `GET /v1/instagram/posts/{post}/comments` | `Page[Comment]` (iterable) |
| `instagram.post_likers(post)` | `GET /v1/instagram/posts/{post}/likers` | `Page[User]` (iterable) |
| `instagram.comment_replies(comment_id, post=)` | `GET /v1/instagram/comments/{comment}/replies` | `Page[Comment]` (iterable) |
| `instagram.comment_likers(comment_id)` | `GET /v1/instagram/comments/{comment}/likers` | `Page[User]` (iterable) |
| `instagram.story(story_id)` | `GET /v1/instagram/stories/{story}` | `Response[Story]` |
| `instagram.highlight(highlight_id)` | `GET /v1/instagram/highlights/{highlight}` | `Page[Story]` (iterable) |
| `instagram.search_hashtags(q)` | `GET /v1/instagram/search/hashtags` | `Page[Hashtag]` (iterable) |
| `instagram.search_places(q=None, lat=None, lng=None)` | `GET /v1/instagram/search/places` | `Page[Place]` (iterable) |
| `instagram.search_audio(q)` | `GET /v1/instagram/search/audio` | `Page[Audio]` (iterable) |
| `instagram.hashtag(tag)` | `GET /v1/instagram/hashtags/{tag}` | `Response[Hashtag]` |
| `instagram.hashtag_posts(tag)` | `GET /v1/instagram/hashtags/{tag}/posts` | `Page[Media]` (iterable) |
| `instagram.place(place_id)` | `GET /v1/instagram/places/{place}` | `Response[Place]` |
| `instagram.place_posts(place_id, sort=None)` | `GET /v1/instagram/places/{place}/posts` | `Page[Media]` (iterable) |
| `instagram.audio_trending()` | `GET /v1/instagram/audio/trending` | `Page[Audio]` (iterable) |
| `instagram.audio(audio_id)` | `GET /v1/instagram/audio/{audio}` | `Response[Audio]` |
| `instagram.audio_reels(audio_id)` | `GET /v1/instagram/audio/{audio}/reels` | `Page[Media]` (iterable) |
| `instagram.search_following(user, q=, by=None)` | `GET /v1/instagram/users/{user}/following/search` | `Page[User]` (iterable) |
| `instagram.post_likers_all(post)` | `GET /v1/instagram/posts/{post}/likers/all` | `Page[User]` (iterable) |
| `instagram.search_posts(q)` | `GET /v1/instagram/search/posts` | `Page[Media]` (iterable) |
| `instagram.embed(url)` | `GET /v1/instagram/oembed` | `Response[Embed]` |
| `instagram.longform(user, by=None)` | `GET /v1/instagram/users/{user}/longform` | `Page[Longform]` (iterable) |
| `instagram.post_insights(post)` | `GET /v1/instagram/posts/{post}/insights` | `Response[PostInsights]` |
| `instagram.add_yours_template(template)` | `GET /v1/instagram/add-yours/{template}` | `Response[AddYoursTemplate]` |
| `instagram.add_yours_participants(template)` | `GET /v1/instagram/add-yours/{template}/participants` | `Page[User]` (iterable) |
| `instagram.add_yours_stories(template, user_ids=)` | `GET /v1/instagram/add-yours/{template}/stories` | `Page[Story]` (iterable) |
| `instagram.resolve(url)` | `GET /v1/instagram/resolve` | `Response[ResolveResult]` |

## TikTok

| Method | Endpoint | Returns |
|---|---|---|
| `tiktok.profile(user)` | `GET /v1/tiktok/users/{user}` | `Response[TikTokProfile]` |
| `tiktok.posts(user)` | `GET /v1/tiktok/users/{user}/posts` | `Page[TikTokPost]` (iterable) |
| `tiktok.reposts(user)` | `GET /v1/tiktok/users/{user}/reposts` | `Page[TikTokPost]` (iterable) |
| `tiktok.liked(user)` | `GET /v1/tiktok/users/{user}/liked` | `Page[TikTokPost]` (iterable) |
| `tiktok.followers(user)` | `GET /v1/tiktok/users/{user}/followers` | `Page[TikTokUser]` (iterable) |
| `tiktok.following(user)` | `GET /v1/tiktok/users/{user}/following` | `Page[TikTokUser]` (iterable) |
| `tiktok.playlists(user)` | `GET /v1/tiktok/users/{user}/playlists` | `Page[TikTokPlaylist]` (iterable) |
| `tiktok.stories(user)` | `GET /v1/tiktok/users/{user}/stories` | `Page[TikTokPost]` (iterable) |
| `tiktok.suggested(user)` | `GET /v1/tiktok/users/{user}/suggested` | `Page[TikTokUser]` |
| `tiktok.post(post)` | `GET /v1/tiktok/posts/{post}` | `Response[TikTokPost]` |
| `tiktok.post_comments(post)` | `GET /v1/tiktok/posts/{post}/comments` | `Page[TikTokComment]` (iterable) |
| `tiktok.transcript(post, lang=None)` | `GET /v1/tiktok/posts/{post}/transcript` | `Response[TikTokTranscript]` |
| `tiktok.comment_replies(comment_id, post=)` | `GET /v1/tiktok/comments/{comment}/replies` | `Page[TikTokComment]` (iterable) |
| `tiktok.music(music)` | `GET /v1/tiktok/music/{music}` | `Response[TikTokMusic]` |
| `tiktok.music_posts(music)` | `GET /v1/tiktok/music/{music}/posts` | `Page[TikTokPost]` (iterable) |
| `tiktok.hashtag(tag)` | `GET /v1/tiktok/hashtags/{tag}` | `Response[TikTokHashtag]` |
| `tiktok.hashtag_posts(tag)` | `GET /v1/tiktok/hashtags/{tag}/posts` | `Page[TikTokPost]` (iterable) |
| `tiktok.search(q, type=None, region=None)` | `GET /v1/tiktok/search` | `Page[TikTokSearchResult]` (iterable) |
| `tiktok.transcript_by_url(url=None, id=None, lang=None)` | `GET /v1/tiktok/post/transcript` | `Response[TikTokTranscript]` |

## YouTube (beta)

| Method | Endpoint | Returns |
|---|---|---|
| `youtube.channel(channel)` | `GET /v1/youtube/channels/{channel}` | `Response[YouTubeChannel]` |
| `youtube.channel_videos(channel, type=None)` | `GET /v1/youtube/channels/{channel}/videos` | `Page[YouTubeVideo]` |
| `youtube.playlist(playlist)` | `GET /v1/youtube/playlists/{playlist}` | `Page[YouTubeVideo]` |
| `youtube.video(video)` | `GET /v1/youtube/videos/{video}` | `Response[YouTubeVideo]` |
| `youtube.video_comments(video, sort=None)` | `GET /v1/youtube/videos/{video}/comments` | `Page[YouTubeComment]` (iterable) |
| `youtube.comment_replies(comment_id, video=)` | `GET /v1/youtube/videos/{video}/comments/{comment}/replies` | `Page[YouTubeComment]` (iterable) |
| `youtube.transcript(video, lang=None)` | `GET /v1/youtube/videos/{video}/transcript` | `Response[YouTubeTranscript]` |
| `youtube.search(q, type=None)` | `GET /v1/youtube/search` | `Page[YouTubeSearchResult]` (iterable) |

## Reddit (beta)

| Method | Endpoint | Returns |
|---|---|---|
| `reddit.subreddit(subreddit)` | `GET /v1/reddit/subreddits/{subreddit}` | `Response[RedditSubreddit]` |
| `reddit.subreddit_posts(subreddit, sort=None, time=None, limit=None)` | `GET /v1/reddit/subreddits/{subreddit}/posts` | `Page[RedditPost]` |
| `reddit.post_comments(post, subreddit=, limit=None)` | `GET /v1/reddit/subreddits/{subreddit}/posts/{post}/comments` | `Page[RedditComment]` |
| `reddit.profile(username)` | `GET /v1/reddit/users/{username}` | `Response[RedditUser]` |
| `reddit.search(q, limit=None)` | `GET /v1/reddit/search` | `Page[RedditSearchResult]` |

## X (beta)

| Method | Endpoint | Returns |
|---|---|---|
| `x.profile(username)` | `GET /v1/x/users/{username}` | `Response[XUser]` |
| `x.posts(username)` | `GET /v1/x/users/{username}/posts` | `Page[XPost]` (iterable) |
| `x.post(post)` | `GET /v1/x/posts/{post}` | `Response[XPost]` |

## Telegram (beta)

| Method | Endpoint | Returns |
|---|---|---|
| `telegram.channel_posts(channel)` | `GET /v1/telegram/channels/{channel}/posts` | `Page[TelegramPost]` (iterable) |

## Bluesky (beta)

| Method | Endpoint | Returns |
|---|---|---|
| `bluesky.profile(user)` | `GET /v1/bluesky/users/{user}` | `Response[BlueskyUser]` |
| `bluesky.posts(user)` | `GET /v1/bluesky/users/{user}/posts` | `Page[BlueskyPost]` (iterable) |
| `bluesky.followers(user)` | `GET /v1/bluesky/users/{user}/followers` | `Page[BlueskyUser]` (iterable) |

## Pinterest (beta)

| Method | Endpoint | Returns |
|---|---|---|
| `pinterest.profile(username)` | `GET /v1/pinterest/users/{username}` | `Response[PinterestUser]` |
| `pinterest.search(q)` | `GET /v1/pinterest/search` | `Page[PinterestPin]` (iterable) |

## Threads (beta)

| Method | Endpoint | Returns |
|---|---|---|
| `threads.profile(username)` | `GET /v1/threads/users/{username}` | `Response[ThreadsUser]` |
| `threads.posts(username)` | `GET /v1/threads/users/{username}/posts` | `Page[ThreadsPost]` |
| `threads.post(post)` | `GET /v1/threads/posts/{post}` | `Response[ThreadsPostThread]` |
| `threads.search(q)` | `GET /v1/threads/search` | `Page[ThreadsPost]` |
| `threads.search_users(q)` | `GET /v1/threads/search/users` | `Page[ThreadsUserResult]` |

## Twitch (beta)

| Method | Endpoint | Returns |
|---|---|---|
| `twitch.channel(channel)` | `GET /v1/twitch/channels/{channel}` | `Response[TwitchChannel]` |
| `twitch.channel_videos(channel, sort=None, type=None)` | `GET /v1/twitch/channels/{channel}/videos` | `Page[TwitchVideo]` (iterable) |

## Snapchat (beta)

| Method | Endpoint | Returns |
|---|---|---|
| `snapchat.profile(username)` | `GET /v1/snapchat/users/{username}` | `Response[SnapchatUser]` |
| `snapchat.spotlight(spotlight)` | `GET /v1/snapchat/spotlight/{spotlight}` | `Response[SnapchatSpotlight]` |

## Facebook (beta)

| Method | Endpoint | Returns |
|---|---|---|
| `facebook.profile(profile)` | `GET /v1/facebook/profiles/{profile}` | `Response[FacebookProfile]` |
| `facebook.search_pages(q)` | `GET /v1/facebook/search/pages` | `Page[FacebookPage]` |

## SoundCloud (beta)

| Method | Endpoint | Returns |
|---|---|---|
| `soundcloud.profile(username)` | `GET /v1/soundcloud/users/{username}` | `Response[SoundCloudUser]` |

## Linktree (beta)

| Method | Endpoint | Returns |
|---|---|---|
| `linktree.profile(username)` | `GET /v1/linktree/users/{username}` | `Response[LinktreeUser]` |
