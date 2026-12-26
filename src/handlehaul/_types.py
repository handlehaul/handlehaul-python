"""Response types for the HandleHaul API (https://api.handlehaul.com/openapi.json, OpenAPI 3.1).

Items are plain dicts typed with ``TypedDict``; field names match the JSON the API
sends (snake_case).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Generic, Iterator, List, Literal, Optional, TypedDict, TypeVar

__all__ = [
    # Instagram
    "User",
    "FollowItem",
    "Profile",
    "ProfileCounts",
    "Counts",
    "Post",
    "Media",
    "MediaStats",
    "Story",
    "Highlight",
    "Comment",
    "Hashtag",
    "Place",
    "Audio",
    "AccountDetails",
    "ResolveResult",
    "SuggestedUser",
    "SuggestedPost",
    "Longform",
    "PostInsights",
    "PostInsightsCounts",
    "AddYoursSticker",
    "AddYoursTemplate",
    "Embed",
    "EmbedAuthor",
    # TikTok
    "TikTokCounts",
    "TikTokUser",
    "TikTokProfile",
    "TikTokPostCounts",
    "TikTokMusic",
    "TikTokPost",
    "TikTokComment",
    "TikTokHashtag",
    "TikTokPlaylist",
    "TikTokLive",
    "TikTokSearchResult",
    "TikTokTranscriptSegment",
    "TikTokTranscript",
    # Account and envelopes
    "Account",
    "Status",
    "Pagination",
    "Meta",
    "ListMeta",
    "Page",
    "Response",
    # Parameter values
    "UserBy",
    "ReelsSort",
    "CommentsSort",
    "PlacePostsSort",
    "TikTokSearchType",
]

T = TypeVar("T")

UserBy = Literal["username", "id"]
ReelsSort = Literal["recent", "views"]
CommentsSort = Literal["top", "newest", "verified"]
PlacePostsSort = Literal["top", "recent"]
TikTokSearchType = Literal["top", "users", "videos", "photo", "live", "music"]


# ---------------------------------------------------------------- Instagram


class User(TypedDict):
    """An Instagram account as it appears in lists and search results."""

    id: str  #: Instagram user id. A string because it can exceed 2^53.
    username: str
    full_name: str
    is_private: bool
    is_verified: bool
    profile_pic_url: str


class SuggestedPost(TypedDict, total=False):
    id: str
    shortcode: str
    url: str
    thumbnail_url: str


class SuggestedUser(User, total=False):
    """A row of ``instagram.related()``. ``with_posts=True`` adds ``recent_posts`` and ``social_context``."""

    social_context: Optional[str]  #: Why Instagram suggests it, e.g. "Popular".
    recent_posts: List[SuggestedPost]


class _FollowItemRequired(User):
    position: int  #: Row number, counting across pages. Follow order only when meta.order is newest_first.


class FollowItem(_FollowItemRequired, total=False):
    """A row of a followers or following list."""

    #: Time of the account's latest story as a Unix timestamp. 0 when it has no current story, None when not known.
    latest_reel_media: Optional[int]


class ProfileCounts(TypedDict):
    followers: int
    following: int
    posts: int


class Profile(User):
    """The full public Instagram profile."""

    biography: str
    external_url: Optional[str]
    category: Optional[str]
    is_business: bool
    profile_pic_url_hd: str
    counts: ProfileCounts


class Counts(TypedDict):
    likes: Optional[int]
    comments: Optional[int]
    views: Optional[int]


class Post(TypedDict):
    """A post from ``instagram.posts()``."""

    id: str
    shortcode: str
    url: str
    taken_at: Optional[str]  #: ISO 8601 date-time.
    media_type: Literal["photo", "video", "carousel"]
    caption: str
    counts: Counts
    thumbnail_url: str


class Media(TypedDict, total=False):
    """A post, reel or carousel (reels, tagged, reposts, hashtag, place and audio feeds, single posts)."""

    id: str
    shortcode: str
    url: str
    taken_at: Optional[str]
    media_type: Literal["photo", "video", "carousel", "reel"]
    caption: str
    counts: Counts
    thumbnail_url: str
    video_url: Optional[str]
    duration_seconds: Optional[float]
    owner: Optional[User]
    location: Optional[Dict[str, Any]]
    audio: Optional[Dict[str, Any]]
    carousel: Optional[List[Dict[str, Any]]]


class Longform(Media, total=False):
    """A long-form "Features" episode (``instagram.longform()``; media_type is always "video")."""

    title: str  #: Episode title.


class PostInsightsCounts(TypedDict, total=False):
    likes: Optional[int]
    comments: Optional[int]


class PostInsights(TypedDict, total=False):
    """Public insights for a post (``instagram.post_insights()``)."""

    id: str
    shortcode: str
    media_type: Optional[Literal["photo", "video", "carousel"]]
    created_at: Optional[str]  #: ISO 8601 date-time.
    counts: PostInsightsCounts
    boosted: bool  #: True when the post has run as a boosted ad.


class MediaStats(TypedDict, total=False):
    id: str
    shortcode: str
    counts: Counts


class AddYoursSticker(TypedDict, total=False):
    template_id: str  #: Opens ``instagram.add_yours_template()`` and its participants and stories.
    text: str
    participant_count: Optional[int]


class Story(TypedDict, total=False):
    id: str
    taken_at: Optional[str]
    expires_at: Optional[str]
    media_type: Literal["photo", "video"]
    thumbnail_url: str
    video_url: Optional[str]
    duration_seconds: Optional[float]
    owner: Optional[User]
    add_yours: AddYoursSticker  #: Only on a story with an Add Yours sticker.


class AddYoursTemplate(TypedDict, total=False):
    """An Add Yours template (``instagram.add_yours_template()``)."""

    id: str
    text: str  #: The prompt text (can be empty).
    created_at: Optional[str]  #: ISO 8601 date-time.
    author: Optional[User]  #: Who started the template.


class Highlight(TypedDict, total=False):
    id: str
    title: str
    item_count: Optional[int]
    cover_url: str


class Comment(TypedDict, total=False):
    id: str
    text: str
    created_at: Optional[str]
    like_count: Optional[int]
    reply_count: Optional[int]
    author: Optional[User]


class Hashtag(TypedDict, total=False):
    id: str
    name: str
    post_count: Optional[int]


class Place(TypedDict, total=False):
    id: str
    name: str
    category: Optional[str]
    address: Optional[str]
    city: Optional[str]
    lat: Optional[float]
    lng: Optional[float]
    phone: Optional[str]
    website: Optional[str]


class Audio(TypedDict, total=False):
    id: str
    title: str
    artist: str
    is_original: bool
    duration_seconds: Optional[float]
    reel_count: Optional[int]
    reel_count_exact: bool  #: False when reel_count is a rounded figure.
    cover_url: str


class AccountDetails(TypedDict, total=False):
    joined: Optional[str]  #: Month and year, e.g. "June 2017".
    country: Optional[str]
    is_verified: bool
    former_username_count: Optional[int]


class ResolveResult(TypedDict, total=False):
    """What an Instagram URL points at (``instagram.resolve()``, free)."""

    type: Literal["user", "post", "story", "highlight", "hashtag", "place", "audio"]
    id: Optional[str]
    shortcode: str
    shortcode_from_id: str
    username: str
    name: str
    api: str  #: The API path to fetch it, e.g. "/v1/instagram/users/natgeo".


class EmbedAuthor(TypedDict, total=False):
    id: Optional[str]
    username: str
    url: str


class Embed(TypedDict, total=False):
    """oEmbed data for a post or reel URL, or what an instagram.com/s/ share link points to (``instagram.embed()``)."""

    type: Literal["post", "share_link"]
    media_id: Optional[str]
    shortcode: Optional[str]
    url: Optional[str]
    title: str
    author: EmbedAuthor
    highlight_id: Optional[str]  #: Set when a share link points at a story highlight.
    thumbnail_url: str
    thumbnail_width: Optional[int]
    thumbnail_height: Optional[int]
    width: Optional[int]
    html: str  #: Instagram's own embed markup (a blockquote plus instagram.com/embed.js).


# ---------------------------------------------------------------- TikTok


class TikTokCounts(TypedDict, total=False):
    followers: Optional[int]
    following: Optional[int]
    likes: Optional[int]
    videos: Optional[int]


class TikTokUser(TypedDict):
    """A TikTok account as it appears in lists, posts and search results."""

    id: str  #: Numeric TikTok user id. A string because it can exceed 2^53.
    sec_uid: Optional[str]  #: TikTok's stable account key; the fastest identifier for the list routes.
    handle: str
    nickname: str
    avatar_url: Optional[str]
    is_verified: bool
    is_private: bool
    url: str
    counts: Optional[TikTokCounts]  #: Present when TikTok includes them (follow lists, posts, user search).


class TikTokProfile(TikTokUser, total=False):
    """The full public TikTok profile."""

    bio: str
    bio_link: Optional[str]
    region: Optional[str]
    language: Optional[str]
    created_at: Optional[str]  #: ISO 8601 date-time.


class TikTokPostCounts(TypedDict, total=False):
    views: Optional[int]
    likes: Optional[int]
    comments: Optional[int]
    shares: Optional[int]
    saves: Optional[int]


class TikTokMusic(TypedDict, total=False):
    """A TikTok sound."""

    id: str
    title: str
    artist: str
    is_original: bool
    duration_seconds: Optional[float]
    cover_url: Optional[str]
    play_url: Optional[str]
    post_count: Optional[int]
    url: str


class TikTokPost(TypedDict, total=False):
    """A TikTok video or photo post."""

    id: str
    url: str
    caption: str
    created_at: Optional[str]
    media_type: Literal["video", "photo"]
    duration_seconds: Optional[float]
    cover_url: Optional[str]
    play_url: Optional[str]  #: Short-lived media URL; TikTok's CDN may refuse it outside a browser.
    images: Optional[List[Any]]
    counts: TikTokPostCounts
    author: Optional[TikTokUser]
    music: Optional[TikTokMusic]
    hashtags: List[str]
    mentions: List[str]
    language: Optional[str]
    location: Optional[str]
    has_captions: bool
    is_ad: bool
    is_pinned: (
        bool  #: Pinned to the top of the profile. Pinned posts come first on the first page, whatever their date.
    )


class TikTokComment(TypedDict, total=False):
    id: str
    text: str
    created_at: Optional[str]
    like_count: Optional[int]
    reply_count: Optional[int]
    author: Optional[TikTokUser]
    post_id: Optional[str]
    parent_id: Optional[str]


class TikTokHashtag(TypedDict, total=False):
    id: str
    name: str
    description: str
    post_count: Optional[int]
    view_count: Optional[int]
    url: str


class TikTokPlaylist(TypedDict, total=False):
    id: str
    name: str
    video_count: Optional[int]
    cover_url: Optional[str]
    url: Optional[str]


class TikTokLive(TypedDict, total=False):
    id: str
    title: str
    viewer_count: Optional[int]
    cover_url: Optional[str]
    author: Optional[TikTokUser]


#: A ``tiktok.search()`` row. Its shape depends on ``type``: ``users`` gives :class:`TikTokUser`,
#: ``top``/``videos``/``photo`` give :class:`TikTokPost`, ``live`` gives :class:`TikTokLive` and
#: ``music`` gives :class:`TikTokMusic`.
TikTokSearchResult = Dict[str, Any]


class TikTokTranscriptSegment(TypedDict, total=False):
    start: float  #: Seconds from the start of the video.
    end: float
    text: str


class TikTokTranscript(TypedDict, total=False):
    """A TikTok video transcript built from its captions."""

    video_id: str
    available: bool  #: False when the video has no captions (still charged: the post was fetched).
    language: Optional[str]
    languages: List[str]
    is_auto_generated: Optional[bool]
    text: str
    segments: List[TikTokTranscriptSegment]


# ---------------------------------------------------------------- account and envelopes


class Account(TypedDict, total=False):
    """Your plan, balance and limits (``account()``, free)."""

    plan: Literal["payg", "starter", "growth", "pro"]
    credits: Dict[str, float]  #: total, plan_allowance, prepaid.
    limits: Dict[str, int]  #: requests_per_second, concurrent_requests.
    key: Dict[str, Any]  #: prefix, name, mode ("live" | "test"), monthly_credit_limit, credits_used_this_month.


class Status(TypedDict, total=False):
    status: str
    sources: List[Dict[str, str]]  #: Deprecated. Use ``status``.


class _PaginationRequired(TypedDict):
    next_cursor: Optional[str]  #: Pass back as ``cursor``. None = last page. Opaque: never build or edit it.
    has_more: bool


class Pagination(_PaginationRequired, total=False):
    page_size: int  #: Rows on this page.


class _MetaRequired(TypedDict):
    request_id: str
    cached: bool
    cache_age_seconds: int
    credits_charged: float  #: 1 credit per successful call; 0 for sandbox keys and errors.
    credits_remaining: float


class Meta(_MetaRequired, total=False):
    """Sent with every successful answer."""

    lookup_credits: float  #: Part of credits_charged paid for looking up a handle. Send the numeric id to skip it.
    sandbox: bool  #: Present on hh_test_ keys: sample data.
    warning: str  #: The integration does something unsafe (e.g. a live key sent from a browser). Read it.


class ListMeta(Meta, total=False):
    order: Literal["newest_first", "unspecified"]  #: Instagram follow lists only.
    list_hidden: bool  #: The profile hides this list: the page is empty, the list is not.
    #: True when the list ended early and rows are missing. None or left out when that is not known: a missing
    #: field does not mean the list is complete.
    truncated: Optional[bool]
    like_count: Optional[int]  #: ``post_likers_all()`` only: the post's like count (None when hidden).


@dataclass
class Response(Generic[T]):
    """A single-object answer: ``data`` plus ``meta`` (credits, request id)."""

    data: T
    meta: Meta
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def _from(cls, body: Dict[str, Any]) -> "Response[Any]":
        return cls(data=body.get("data"), meta=body.get("meta") or {}, raw=body)  # type: ignore[arg-type]


@dataclass
class Page(Generic[T]):
    """One page of a list. Iterate it for its items; ``next_cursor`` is None on the last page."""

    data: List[T]
    pagination: Pagination
    meta: ListMeta
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def next_cursor(self) -> Optional[str]:
        return self.pagination.get("next_cursor") if self.pagination else None

    @property
    def has_more(self) -> bool:
        return bool(self.next_cursor) and bool(self.pagination.get("has_more", True))

    @property
    def truncated(self) -> bool:
        """True when the API says the list ended early and rows are missing (``meta.truncated``)."""
        return bool(self.meta) and self.meta.get("truncated") is True

    def __iter__(self) -> Iterator[T]:
        return iter(self.data)

    def __len__(self) -> int:
        return len(self.data)

    @classmethod
    def _from(cls, body: Dict[str, Any]) -> "Page[Any]":
        return cls(
            data=list(body.get("data") or []),
            pagination=body.get("pagination") or {"next_cursor": None, "has_more": False},  # type: ignore[arg-type]
            meta=body.get("meta") or {},  # type: ignore[arg-type]
            raw=body,
        )
