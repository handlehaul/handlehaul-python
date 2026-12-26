"""Generate the client from the OpenAPI spec.

    src/handlehaul/_client.py          HandleHaul and AsyncHandleHaul, one method per route
    src/handlehaul/_platform_types.py  response types of the beta platforms
    api.md                             the method table for people

The method surface comes from scripts/openapi.json, a snapshot of
https://api.handlehaul.com/openapi.json. Paths, parameters, enums, required flags,
pagination and docstrings are read from the spec; the tables below only pick the
Python names. To pick up new routes:

    python scripts/pull_spec.py
    python scripts/generate.py && ruff format src

An operation without a row in ROUTES stops the generator, so nothing is skipped silently.
"""

from __future__ import annotations

import json
import keyword
import pathlib
import re
import textwrap
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = ROOT / "scripts" / "openapi.json"
OUT = ROOT / "src" / "handlehaul" / "_client.py"
TYPES_OUT = ROOT / "src" / "handlehaul" / "_platform_types.py"
API_MD = ROOT / "api.md"

# namespace -> (class name, title, what it covers), in the order they are listed.
PLATFORMS: Dict[str, Tuple[str, str, str]] = {
    "instagram": (
        "Instagram",
        "Instagram",
        "profiles, followers and following, posts, reels, stories, highlights, long-form videos, comments, likers, "
        "post insights, Add Yours, hashtags, places, audio, search, oEmbed and URL resolve",
    ),
    "tiktok": (
        "TikTok",
        "TikTok",
        "profiles, posts, reposts, liked videos, followers and following, playlists, stories, comments, transcripts, "
        "music, hashtags and search",
    ),
    "youtube": ("YouTube", "YouTube", "channels, videos, Shorts, comments, transcripts, playlists and search"),
    "reddit": ("Reddit", "Reddit", "subreddits, posts, comments, accounts and search"),
    "x": ("X", "X", "profiles and posts"),
    "telegram": ("Telegram", "Telegram", "posts of public channels"),
    "bluesky": ("Bluesky", "Bluesky", "profiles, posts and followers"),
    "pinterest": ("Pinterest", "Pinterest", "profiles and pin search"),
    "threads": ("Threads", "Threads", "profiles, posts and search"),
    "twitch": ("Twitch", "Twitch", "channels and videos"),
    "snapchat": ("Snapchat", "Snapchat", "profiles and Spotlight videos"),
    "facebook": ("Facebook", "Facebook", "Pages, profiles and Page search"),
    "soundcloud": ("SoundCloud", "SoundCloud", "profiles"),
    "linktree": ("Linktree", "Linktree", "pages and their links"),
}

# operationId -> (namespace, python method name). Namespace "" = a method on the client itself.
ROUTES: Dict[str, Tuple[str, str]] = {
    # Instagram
    "getProfile": ("instagram", "profile"),
    "getProfileByUsername": ("instagram", "profile_by_username"),
    "getProfileById": ("instagram", "profile_by_id"),
    "listFollowers": ("instagram", "followers"),
    "listFollowing": ("instagram", "following"),
    "listPosts": ("instagram", "posts"),
    "userReels": ("instagram", "reels"),
    "userTagged": ("instagram", "tagged"),
    "userReposts": ("instagram", "reposts"),
    "userStories": ("instagram", "stories"),
    "userHighlights": ("instagram", "highlights"),
    "userDetails": ("instagram", "account_details"),
    "userRelated": ("instagram", "related"),
    "searchUsers": ("instagram", "search_users"),
    "searchHashtags": ("instagram", "search_hashtags"),
    "searchPlaces": ("instagram", "search_places"),
    "searchAudio": ("instagram", "search_audio"),
    "post": ("instagram", "post"),
    "postStats": ("instagram", "post_stats"),
    "postComments": ("instagram", "post_comments"),
    "postLikers": ("instagram", "post_likers"),
    "commentReplies": ("instagram", "comment_replies"),
    "commentLikers": ("instagram", "comment_likers"),
    "story": ("instagram", "story"),
    "highlight": ("instagram", "highlight"),
    "hashtag": ("instagram", "hashtag"),
    "hashtagPosts": ("instagram", "hashtag_posts"),
    "place": ("instagram", "place"),
    "placePosts": ("instagram", "place_posts"),
    "audio": ("instagram", "audio"),
    "audioReels": ("instagram", "audio_reels"),
    "audioTrending": ("instagram", "audio_trending"),
    "userFollowingSearch": ("instagram", "search_following"),
    "postLikersAll": ("instagram", "post_likers_all"),
    "searchPosts": ("instagram", "search_posts"),
    "oembed": ("instagram", "embed"),
    "userLongform": ("instagram", "longform"),
    "postInsights": ("instagram", "post_insights"),
    "addyoursTemplate": ("instagram", "add_yours_template"),
    "addyoursParticipants": ("instagram", "add_yours_participants"),
    "addyoursStories": ("instagram", "add_yours_stories"),
    "resolveUrl": ("instagram", "resolve"),
    # TikTok
    "tiktokUserProfile": ("tiktok", "profile"),
    "tiktokUserPosts": ("tiktok", "posts"),
    "tiktokUserReposts": ("tiktok", "reposts"),
    "tiktokUserLiked": ("tiktok", "liked"),
    "tiktokUserFollowers": ("tiktok", "followers"),
    "tiktokUserFollowing": ("tiktok", "following"),
    "tiktokUserPlaylists": ("tiktok", "playlists"),
    "tiktokUserStories": ("tiktok", "stories"),
    "tiktokUserSuggested": ("tiktok", "suggested"),
    "tiktokPost": ("tiktok", "post"),
    "tiktokPostComments": ("tiktok", "post_comments"),
    "tiktokTranscript": ("tiktok", "transcript"),
    "tiktokTranscriptByUrl": ("tiktok", "transcript_by_url"),
    "tiktokCommentReplies": ("tiktok", "comment_replies"),
    "tiktokMusic": ("tiktok", "music"),
    "tiktokMusicPosts": ("tiktok", "music_posts"),
    "tiktokHashtag": ("tiktok", "hashtag"),
    "tiktokHashtagPosts": ("tiktok", "hashtag_posts"),
    "tiktokSearch": ("tiktok", "search"),
    # YouTube
    "youtubeChannel": ("youtube", "channel"),
    "youtubeChannelVideos": ("youtube", "channel_videos"),
    "youtubePlaylist": ("youtube", "playlist"),
    "youtubeVideo": ("youtube", "video"),
    "youtubeComments": ("youtube", "video_comments"),
    "youtubeReplies": ("youtube", "comment_replies"),
    "youtubeTranscript": ("youtube", "transcript"),
    "youtubeSearch": ("youtube", "search"),
    # Reddit
    "redditSubreddit": ("reddit", "subreddit"),
    "redditSubredditPosts": ("reddit", "subreddit_posts"),
    "redditComments": ("reddit", "post_comments"),
    "redditUser": ("reddit", "profile"),
    "redditSearch": ("reddit", "search"),
    # X
    "xUser": ("x", "profile"),
    "xUserPosts": ("x", "posts"),
    "xPost": ("x", "post"),
    # Telegram
    "telegramChannelPosts": ("telegram", "channel_posts"),
    # Bluesky
    "blueskyUser": ("bluesky", "profile"),
    "blueskyUserPosts": ("bluesky", "posts"),
    "blueskyUserFollowers": ("bluesky", "followers"),
    # Pinterest
    "pinterestUser": ("pinterest", "profile"),
    "pinterestSearch": ("pinterest", "search"),
    # Threads
    "threadsUser": ("threads", "profile"),
    "threadsUserPosts": ("threads", "posts"),
    "threadsPost": ("threads", "post"),
    "threadsSearch": ("threads", "search"),
    "threadsSearchUsers": ("threads", "search_users"),
    # Twitch
    "twitchChannel": ("twitch", "channel"),
    "twitchChannelVideos": ("twitch", "channel_videos"),
    # Snapchat
    "snapchatUser": ("snapchat", "profile"),
    "snapchatSpotlight": ("snapchat", "spotlight"),
    # Facebook
    "facebookProfile": ("facebook", "profile"),
    "facebookSearchPages": ("facebook", "search_pages"),
    # SoundCloud
    "soundcloudUser": ("soundcloud", "profile"),
    # Linktree
    "linktreeUser": ("linktree", "profile"),
    # Account and service
    "getAccount": ("", "account"),
    "getStatus": ("", "status"),  # needs no key
}

# (namespace, spec parameter name) -> python argument name.
PARAM_NAMES: Dict[Tuple[str, str], str] = {
    ("instagram", "id"): "user_id",
    ("instagram", "comment"): "comment_id",
    ("instagram", "story"): "story_id",
    ("instagram", "highlight"): "highlight_id",
    ("instagram", "place"): "place_id",
    ("instagram", "audio"): "audio_id",
    ("tiktok", "comment"): "comment_id",
    ("youtube", "comment"): "comment_id",
}

# Routes with two path parameters: which one is passed first. The other becomes a required keyword.
KEY_PARAM = {"youtubeReplies": "comment", "redditComments": "post"}

# Parameters the spec no longer lists. They stay so that existing code keeps working: operationId -> (after, parameter).
STRICT_ORDER: Tuple[str, Dict[str, Any]] = (
    "by",
    {
        "name": "strict_order",
        "in": "query",
        "description": "Asks for newest-first order. No order is promised and this never causes an error: check "
        "meta.order on each page.",
        "schema": {"type": "boolean"},
    },
)
KEPT_PARAMS = {"listFollowers": STRICT_ORDER, "listFollowing": STRICT_ORDER}

# Wording: the spec describes raw HTTP, these describe the method.
SUMMARY = {
    "userHighlights": "Story highlights of an account",
    "postLikersAll": "Accounts that liked a post, in one call (usually about 100 to 200 at most)",
    "tiktokUserPosts": "Videos and photo posts of a TikTok account, newest first after any pinned posts (is_pinned)",
    "resolveUrl": "What an instagram.com link points to: its type and ids (free)",
}
NOTES = {
    "youtubeReplies": "For the first page, pass the ``replies_cursor`` of the comment as ``cursor``.",
    "listFollowers": "The list can end long before the profile's follower count: check ``page.truncated``, and read "
    'the total from ``counts["followers"]`` on the profile.',
}

# Enum values -> named Literal alias in _types.py.
ENUM_ALIASES: Dict[Tuple[str, ...], str] = {
    ("username", "id"): "UserBy",
    ("recent", "views"): "ReelsSort",
    ("top", "newest", "verified"): "CommentsSort",
    ("top", "recent"): "PlacePostsSort",
    ("top", "users", "videos", "photo", "live", "music"): "TikTokSearchType",
}

# Docs for spec parameters that carry no description, keyed by (operationId, name) or name.
PARAM_DOCS: Dict[Any, str] = {
    ("getProfileByUsername", "username"): "Instagram username, with or without @.",
    ("getProfileById", "id"): "Numeric Instagram user id.",
    ("searchUsers", "q"): "What to search for (1 to 64 characters).",
    ("resolveUrl", "url"): "An instagram.com link (profile, post, reel, story, highlight, hashtag, place or audio).",
    ("postStats", "ids"): "1 to 20 posts: a list, or one comma-separated string (shortcodes or ids).",
    ("addyoursStories", "user_ids"): "1 to 20 numeric user ids: a list, or one comma-separated string (from the "
    "participants list).",
    ("searchPlaces", "q"): "Place name to search for.",
    ("youtubeReplies", "comment"): "The comment id (``id`` on a row of ``youtube.video_comments()``).",
    ("redditComments", "post"): "A post id (``id`` on a row of ``reddit.subreddit_posts()``) or a reddit.com post "
    "link. A link under another subreddit is refused.",
    (
        "redditComments",
        "limit",
    ): "How many rows, 1 to 100 (default 25). Same price at any limit. There is no next page.",
}

# Query parameters that take a list or one comma-separated string.
LIST_PARAMS = {("postStats", "ids"), ("addyoursStories", "user_ids")}

# List rows the spec types more loosely than the API sends them.
# related(): rows are SuggestedUser (a User, plus recent_posts and social_context when with_posts is True).
ITEM_OVERRIDE = {"userRelated": "SuggestedUser"}

# Response schemas that are inline in the spec -> type name in _types.py.
INLINE_TYPES = {"resolveUrl": "ResolveResult", "getStatus": "Status"}

# Example first argument per (namespace, python argument), used in docstrings.
EXAMPLES = {
    ("instagram", "user"): '"natgeo"',
    ("tiktok", "user"): '"tiktok"',
    ("instagram", "q"): '"coffee"',
    ("tiktok", "q"): '"coffee"',
    ("youtube", "video"): '"dQw4w9WgXcQ"',
    ("youtube", "q"): '"coffee"',
    ("x", "username"): '"nasa"',
    ("telegram", "channel"): '"telegram"',
    ("bluesky", "user"): '"bsky.app"',
    ("pinterest", "q"): '"coffee"',
    ("twitch", "channel"): '"twitch"',
}

SCALARS = {"string": "str", "boolean": "bool", "integer": "int", "number": "float"}


@dataclass
class Param:
    name: str  # python name
    query: str  # name sent to the API
    location: str  # path | query
    annotation: str
    doc: str
    required: bool


@dataclass
class Op:
    op_id: str
    namespace: str
    name: str
    path: str  # f-string body, path params replaced by {seg(name)}
    raw_path: str
    summary: str
    doc: str
    docs_url: Optional[str]
    key: Optional[Param]
    extras: List[Param] = field(default_factory=list)
    has_cursor: bool = False
    has_fresh: bool = False
    paginated: bool = False
    item: str = "Any"
    kind: str = "object"  # object | array | page | list
    auth: bool = True
    beta: bool = False

    @property
    def is_list(self) -> bool:
        return self.kind == "list"

    @property
    def returns(self) -> str:
        if self.kind == "list":
            return f"Page[{self.item}]"
        if self.kind == "page":
            return f"Page[{self.item}]"
        if self.kind == "array":
            return f"Response[List[{self.item}]]"
        return f"Response[{self.item}]"


def camel(name: str) -> str:
    return "".join(p[:1].upper() + p[1:] for p in name.split("_"))


def ns_class(namespace: str) -> str:
    return PLATFORMS[namespace][0]


def ref_name(schema: Dict[str, Any]) -> Optional[str]:
    ref = schema.get("$ref")
    return ref.rsplit("/", 1)[-1] if isinstance(ref, str) else None


def resolve_ref(spec: Dict[str, Any], schema: Dict[str, Any]) -> Dict[str, Any]:
    name = ref_name(schema)
    return spec["components"]["schemas"][name] if name else schema


def clean(text: str) -> str:
    # The SDK encodes path segments: "(URL-encoded)" in the spec would make people encode twice.
    text = re.sub(r"\s*\(URL-encoded\)", "", text)
    text = re.sub(r"[;,]\s*URL-encoded\)", ")", text)
    return text.replace("→", "to").replace("\\", "\\\\").strip()


def annotation_for(schema: Dict[str, Any]) -> str:
    enum = schema.get("enum")
    if enum:
        alias = ENUM_ALIASES.get(tuple(enum))
        return alias or "Literal[" + ", ".join(json.dumps(v) for v in enum) + "]"
    t = schema.get("type", "string")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), "string")
    return SCALARS.get(t, "str")


def load_ops(spec: Dict[str, Any]) -> List[Op]:
    ops: List[Op] = []
    missing = []
    for raw_path, item in spec["paths"].items():
        for method, o in item.items():
            if method != "get":
                raise SystemExit(f"{method.upper()} {raw_path}: only GET routes are supported")
            op_id = o["operationId"]
            if op_id not in ROUTES:
                missing.append(f"{op_id} ({raw_path})")
                continue
            namespace, name = ROUTES[op_id]
            if namespace and not raw_path.startswith(f"/{namespace}/"):
                raise SystemExit(f"{op_id} ({raw_path}) is listed under {namespace} in ROUTES")
            ops.append(build_op(spec, raw_path, o, namespace, name))
    if missing:
        raise SystemExit("Add these operations to ROUTES in scripts/generate.py:\n  " + "\n  ".join(missing))
    stale = set(ROUTES) - {op.op_id for op in ops}
    if stale:
        raise SystemExit(f"ROUTES lists operations the spec no longer has: {sorted(stale)}")
    return ops


def build_op(spec: Dict[str, Any], raw_path: str, o: Dict[str, Any], namespace: str, name: str) -> Op:
    op_id = o["operationId"]
    description = clean(o.get("description") or "")
    docs_url = None
    m = re.search(r"\s*Docs:\s*(https?://\S+)\s*$", description)
    if m:
        docs_url = m.group(1)
        description = description[: m.start()].strip()
    spec_summary = clean(o.get("summary") or name)
    summary = SUMMARY.get(op_id, spec_summary)
    beta = o.get("x-beta") is True
    if beta:
        description = re.sub(r"^Beta\.\s*", "", description)
    # Most descriptions open with the summary (or its first words): say it once.
    opening = description.split(". ")[0]
    if description.startswith(spec_summary):
        description = description[len(spec_summary) :].lstrip(". ")
    elif opening and spec_summary.startswith(opening):
        description = description[len(opening) :].lstrip(". ")
    doc = " ".join(x for x in [summary.rstrip(".") + ".", "Beta." if beta else "", description, NOTES.get(op_id)] if x)

    params: List[Param] = []
    has_cursor = has_fresh = False
    spec_params = list(o.get("parameters", []))
    if op_id in KEPT_PARAMS and not any(p["name"] == KEPT_PARAMS[op_id][1]["name"] for p in spec_params):
        after, kept = KEPT_PARAMS[op_id]
        spec_params.insert([p["name"] for p in spec_params].index(after) + 1, kept)
    for p in spec_params:
        pname, loc = p["name"], p["in"]
        if pname == "cursor":
            has_cursor = True
            continue
        if pname == "fresh":
            has_fresh = True
            continue
        schema = p.get("schema", {})
        pdoc = PARAM_DOCS.get((op_id, pname)) or clean(p.get("description") or "") or PARAM_DOCS.get(pname, "")
        annotation = annotation_for(schema)
        if (op_id, pname) in LIST_PARAMS:
            annotation = "Union[str, Sequence[str]]"
        params.append(
            Param(
                name=PARAM_NAMES.get((namespace, pname), pname),
                query=pname,
                location=loc,
                annotation=annotation,
                doc=pdoc,
                required=bool(p.get("required")) or loc == "path",
            )
        )

    key = next((p for p in params if p.location == "path" and p.query == KEY_PARAM.get(op_id, p.query)), None)
    if key is None:
        key = next((p for p in params if p.required), None)
    extras = [p for p in params if p is not key]

    path = raw_path
    for p in params:
        if p.location == "path":
            path = path.replace("{" + p.query + "}", "{seg(" + p.name + ")}")

    body = o.get("responses", {}).get("200", {}).get("content", {}).get("application/json", {}).get("schema", {})
    body = resolve_ref(spec, body)
    props = body.get("properties", {})
    paginated = "pagination" in props
    data = props.get("data", {})
    if data.get("type") == "array":
        item = ITEM_OVERRIDE.get(op_id) or ref_name(data.get("items", {})) or "Dict[str, Any]"
        kind = ("list" if has_cursor else "page") if paginated else "array"
    else:
        item = ref_name(data) or INLINE_TYPES.get(op_id, "Dict[str, Any]")
        kind = "object"

    return Op(
        op_id=op_id,
        namespace=namespace,
        name=name,
        path=path,
        raw_path=raw_path,
        summary=summary,
        doc=doc,
        docs_url=docs_url,
        key=key,
        extras=extras,
        has_cursor=has_cursor,
        has_fresh=has_fresh,
        paginated=paginated,
        item=item,
        kind=kind,
        auth=o.get("security") != [],
        beta=beta,
    )


# ---------------------------------------------------------------- code templates


def wrap(text: str, indent: str, width: int = 112) -> str:
    return "\n".join(textwrap.wrap(text, width=width, initial_indent=indent, subsequent_indent=indent))


def path_expr(op: Op) -> str:
    return ('f"' if "{seg(" in op.path else '"') + op.path + '"'


def params_expr(op: Op, list_: bool) -> str:
    items: List[Tuple[str, str]] = []
    for p in ([op.key] if op.key else []) + op.extras:
        if p.location == "query":
            items.append((p.query, p.name))
    if list_:
        items.append(("cursor", "cursor"))
    if op.has_fresh:
        items.append(("fresh", "fresh"))
    if not items:
        return "None"
    return "{" + ", ".join(f'"{q}": {v}' for q, v in items) + "}"


def sig(op: Op, mode: str) -> str:
    """mode: call | iterate | pages"""
    parts = ["self"]
    if op.key:
        parts.append(f"{op.key.name}: {op.key.annotation}")
    parts.append("*")
    for p in op.extras:
        parts.append(f"{p.name}: {p.annotation}" if p.required else f"{p.name}: Optional[{p.annotation}] = None")
    if op.is_list:
        parts.append("cursor: Optional[str] = None")
    if op.has_fresh:
        parts.append("fresh: Optional[bool] = None")
    if mode in ("iterate", "pages"):
        parts.append("limit: Optional[int] = None")
        parts.append("max_pages: Optional[int] = None")
    parts.append("timeout: Optional[float] = None")
    return ", ".join(parts)


def forward(op: Op, cursor_expr: str, with_limits: bool) -> str:
    parts = []
    if op.key:
        parts.append(op.key.name)
    for p in op.extras:
        parts.append(f"{p.name}={p.name}")
    parts.append(f"cursor={cursor_expr}")
    if op.has_fresh:
        parts.append("fresh=fresh")
    if with_limits:
        parts += ["limit=limit", "max_pages=max_pages"]
    parts.append("timeout=timeout")
    return ", ".join(parts)


def arg_line(name: str, doc: str) -> str:
    return "\n".join(
        textwrap.wrap(
            f"{name}: {doc}", width=112, initial_indent=" " * 12, subsequent_indent=" " * 16, break_on_hyphens=False
        )
    )


def args_doc(op: Op, iterate: bool = False) -> str:
    lines = []
    if op.key:
        lines.append(arg_line(op.key.name, op.key.doc))
    for p in op.extras:
        lines.append(arg_line(p.name, p.doc))
    if op.is_list:
        lines.append(
            arg_line("cursor", "``next_cursor`` from the previous page" + (" (start point)." if iterate else "."))
        )
    if op.has_fresh:
        lines.append(arg_line("fresh", "True asks for fresh data."))
    if iterate:
        lines.append(arg_line("limit", "Stop after this many items."))
        lines.append(arg_line("max_pages", "Stop after this many pages (each page is one charged call)."))
    lines.append(arg_line("timeout", "Seconds for this call (default: the client's timeout)."))
    return "\n".join(lines)


def full_doc(op: Op, indent: str) -> str:
    text = wrap(op.doc, "").strip()
    out = textwrap.indent(text, indent).lstrip()
    if op.docs_url:
        out += f"\n\n{indent}Docs: {op.docs_url}"
    return out


def example_args(op: Op) -> str:
    args = []
    if op.key:
        args.append(EXAMPLES.get((op.namespace, op.key.name), '"..."'))
    for p in op.extras:
        if p.required:
            args.append(f'{p.name}="..."')
    if not op.key and op.op_id == "searchPlaces":
        args.append('q="cafe"')
    return ", ".join(args)


def list_class_name(op: Op, is_async: bool) -> str:
    return ("Async" if is_async else "") + ns_class(op.namespace) + camel(op.name) + "Method"


def list_class(op: Op, is_async: bool) -> str:
    base = "AsyncListMethod" if is_async else "SyncListMethod"
    cls = list_class_name(op, is_async)
    it = f"AsyncIterator[{op.item}]" if is_async else f"Iterator[{op.item}]"
    pit = f"AsyncIterator[Page[{op.item}]]" if is_async else f"Iterator[Page[{op.item}]]"
    adef = "async def" if is_async else "def"
    aw = "await " if is_async else ""
    loop = "async for" if is_async else "for"
    ex = example_args(op)
    call = f"hh.{op.namespace}.{op.name}"
    return f'''
class {cls}({base}[{op.item}]):
    """{full_doc(op, "    ")}

    Call it for one page, or walk every page::

        page = {aw}{call}({ex})
        {loop} item in {call}.iterate({ex}{", " if ex else ""}limit=100):
            ...
    """

    {adef} __call__({sig(op, "call")}) -> Page[{op.item}]:
        """{full_doc(op, "        ")}

        Args:
{args_doc(op)}
        """
        return {aw}self._page({path_expr(op)}, {params_expr(op, True)}, timeout)

    def iterate({sig(op, "iterate")}) -> {it}:
        """Every item across pages, following ``next_cursor``. Lazy: stopping early stops charging.

        Args:
{args_doc(op, iterate=True)}
        """
        return self._items(self.pages({forward(op, "cursor", True)}), limit)

    def pages({sig(op, "pages")}) -> {pit}:
        """Every page, following ``next_cursor`` until it is None.

        Args:
{args_doc(op, iterate=True)}
        """
        return self._walk(lambda c: self({forward(op, "c", False)}), cursor, limit, max_pages)
'''


def single_method(op: Op, is_async: bool, client_expr: str) -> str:
    adef = "async def" if is_async else "def"
    aw = "await " if is_async else ""
    wrapper = "Page" if op.kind == "page" else "Response"
    auth = ", auth=False" if not op.auth else ""
    return f'''
    {adef} {op.name}({sig(op, "call")}) -> {op.returns}:
        """{full_doc(op, "        ")}

        Args:
{args_doc(op)}
        """
        return {wrapper}._from({aw}{client_expr}.get({path_expr(op)}, {params_expr(op, False)}, timeout=timeout{auth}))
'''


def namespace_class(namespace: str, ops: List[Op], is_async: bool) -> str:
    cls = ("Async" if is_async else "") + ns_class(namespace)
    client_type = "AsyncAPIClient" if is_async else "SyncAPIClient"
    mine = [op for op in ops if op.namespace == namespace]
    lists = [op for op in mine if op.is_list]
    singles = [op for op in mine if not op.is_list]
    attrs = "\n".join(f"    {op.name}: {list_class_name(op, is_async)}" for op in lists)
    inits = "\n".join(f"        self.{op.name} = {list_class_name(op, is_async)}(client)" for op in lists)
    methods = "".join(single_method(op, is_async, "self._client") for op in singles)
    _, title, about = PLATFORMS[namespace]
    doc = f"{title} endpoints{' (beta)' if mine[0].beta else ''}: {about}."
    reach = f"Reach it as ``hh.{namespace}``."
    if lists:
        reach += " Lists with more than one page also have ``.iterate()`` (items) and ``.pages()`` (pages)."
    return f'''

class {cls}:
    """{wrap(doc, "    ").lstrip()}

    {reach}
    """

{attrs}

    def __init__(self, client: {client_type}) -> None:
        self._client = client
{inits}
{methods}'''


def client_class(ops: List[Op], is_async: bool) -> str:
    name = "AsyncHandleHaul" if is_async else "HandleHaul"
    base = "AsyncAPIClient" if is_async else "SyncAPIClient"
    http = "httpx.AsyncClient" if is_async else "httpx.Client"
    pre = "Async" if is_async else ""
    aw = "await " if is_async else ""
    ind = "    " if is_async else ""
    ctx = "async with AsyncHandleHaul() as hh:" if is_async else "hh = HandleHaul()"
    methods = "".join(single_method(op, is_async, "self") for op in ops if op.namespace == "")
    attrs = "\n".join(f"    {n}: {pre}{ns_class(n)}" for n in PLATFORMS)
    inits = "\n".join(f"        self.{n} = {pre}{ns_class(n)}(self)" for n in PLATFORMS)
    return f'''

class {name}({base}):
    """{"Async client" if is_async else "Client"} for the HandleHaul API: public social media data as JSON.

    ::

        {ctx}
        {ind}profile = {aw}hh.instagram.profile("natgeo")
        {ind}print(profile.data["counts"])
        {ind}videos = {aw}hh.tiktok.posts("nasa")

    Args:
        api_key: ``hh_live_...`` or ``hh_test_...`` (sample data, free). Defaults to the ``HANDLEHAUL_API_KEY``
            environment variable.
        base_url: Defaults to https://api.handlehaul.com/v1 (or ``HANDLEHAUL_BASE_URL``).
        timeout: Seconds per attempt. Default 60.
        max_retries: Retries on 429, 500, 502, 503, 504, timeouts and network errors, with backoff and Retry-After. Default 2.
        max_retry_after: Longest Retry-After (seconds) the client waits on its own. Default 30.
        default_headers: Extra headers on every request.
        on_warning: Called with safety warnings (``meta.warning``). Default: ``warnings.warn`` with
            ``HandleHaulWarning``.
        http_client: Your own ``{http}`` (proxies, transports, tests).
    """

{attrs}

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        max_retry_after: float = DEFAULT_MAX_RETRY_AFTER,
        default_headers: Optional[Mapping[str, str]] = None,
        on_warning: Optional[Callable[[str], None]] = None,
        http_client: Optional[{http}] = None,
    ) -> None:
        super().__init__(
            api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            max_retry_after=max_retry_after,
            default_headers=default_headers,
            on_warning=on_warning,
            http_client=http_client,
        )
{inits}
{methods}'''


TYPING_NAMES = ["Any", "AsyncIterator", "Callable", "Dict", "Iterator", "List", "Literal", "Mapping", "Optional"]
TYPING_NAMES += ["Sequence", "Union"]


def header(body: str, platform_types: List[str]) -> str:
    """Imports for exactly the names the generated body uses."""

    def used(name: str) -> bool:
        return re.search(r"\b" + name + r"\b", body) is not None

    typing = ", ".join(n for n in TYPING_NAMES if used(n))
    types = "\n".join(f"    {t}," for t in sorted(n for n in hand_written_types() if used(n)))
    more_types = "\n".join(f"    {t}," for t in sorted(n for n in platform_types if used(n)))
    names = ["HandleHaul", "AsyncHandleHaul"] + [p + ns_class(n) for n in PLATFORMS for p in ("", "Async")]
    all_ = "\n".join(f'    "{n}",' for n in names)
    return f'''# This file is generated by scripts/generate.py from scripts/openapi.json. Do not edit it by hand.
"""HandleHaul and AsyncHandleHaul: one method per HandleHaul API v1 endpoint."""

from __future__ import annotations

from typing import {typing}

import httpx

from ._base import (
    DEFAULT_MAX_RETRIES,
    DEFAULT_MAX_RETRY_AFTER,
    DEFAULT_TIMEOUT,
    AsyncAPIClient,
    AsyncListMethod,
    SyncAPIClient,
    SyncListMethod,
    seg,
)
from ._platform_types import (
{more_types}
)
from ._types import (
{types}
)

__all__ = [
{all_}
]
'''


def api_table(ops: List[Op]) -> str:
    rows = ["| Method | Endpoint | Returns |", "|---|---|---|"]
    for op in ops:
        prefix = f"{op.namespace}." if op.namespace else ""
        args = [op.key.name] if op.key else []
        args += [f"{p.name}={'' if p.required else 'None'}" for p in op.extras if p.query != "raw"]
        call = f"`{prefix}{op.name}({', '.join(args)})`"
        rows.append(f"| {call} | `GET /v1{op.raw_path}` | `{op.returns}`{' (iterable)' if op.is_list else ''} |")
    return "\n".join(rows) + "\n"


def api_md(ops: List[Op]) -> str:
    out = """# Methods

Generated from the [OpenAPI document](https://api.handlehaul.com/openapi.json) by `scripts/generate.py`. Do not edit.

- `AsyncHandleHaul` has the same methods: `await` them.
- `name=` is required, `name=None` is optional. Every method also takes `timeout=`. Data methods take `fresh=True`, and TikTok methods (except transcripts) `raw=True`.
- Methods marked "iterable" take `cursor=` and have `.iterate()` and `.pages()`. The other lists answer in one page.
- Beta platforms may get new fields.

## Account

"""
    out += api_table([op for op in ops if not op.namespace])
    for namespace, (_, title, _about) in PLATFORMS.items():
        mine = [op for op in ops if op.namespace == namespace]
        out += f"\n## {title}{' (beta)' if mine[0].beta else ''}\n\n" + api_table(mine)
    return out


# ---------------------------------------------------------------- response types


def type_expr(name: str, prop: str, schema: Dict[str, Any], nested: List[str]) -> str:
    """Python type of a property. Inline objects become their own TypedDict, added to ``nested``."""
    ref = ref_name(schema)
    if ref:
        return ref
    t = schema.get("type")
    nullable = isinstance(t, list) and "null" in t
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), None)
    enum = [v for v in schema.get("enum") or [] if v is not None]
    if enum:
        expr = "Literal[" + ", ".join(json.dumps(v) for v in enum) + "]"
        nullable = nullable or None in schema["enum"]
    elif t == "array":
        expr = f"List[{type_expr(name, prop + '_item', schema.get('items', {}), nested)}]"
    elif t == "object":
        if schema.get("properties"):
            expr = name + camel(prop)
            typed_dict(expr, schema, nested)
        else:
            expr = "Dict[str, Any]"
    else:
        expr = SCALARS.get(t or "", "Any")
    return f"Optional[{expr}]" if nullable else expr


def typed_dict(name: str, schema: Dict[str, Any], out: List[str], doc: str = "") -> None:
    """Append the class source for one object schema. Properties the spec does not require are optional keys."""
    required = set(schema.get("required", []))
    lines: Dict[bool, List[str]] = {True: [], False: []}
    for prop, s in schema.get("properties", {}).items():
        if not prop.isidentifier() or keyword.iskeyword(prop):
            raise SystemExit(f"{name}.{prop} cannot be a TypedDict field")
        note = " ".join(clean(s.get("description") or "").split())
        if note:
            lines[prop in required].append(
                "\n".join(textwrap.wrap(note, width=114, initial_indent="    #: ", subsequent_indent="    #: "))
            )
        lines[prop in required].append(f"    {prop}: {type_expr(name, prop, s, out)}")
    docstring = [f'    """{doc}"""', ""] if doc else []
    if lines[True] and lines[False]:
        out.append("\n".join([f"class _{name}Required(TypedDict):", *lines[True]]))
        out.append("\n".join([f"class {name}(_{name}Required, total=False):", *docstring, *lines[False]]))
    else:
        head = f"class {name}(TypedDict{'' if lines[True] else ', total=False'}):"
        out.append("\n".join([head, *docstring, *(lines[True] or lines[False])]))


def platform_types(spec: Dict[str, Any], ops: List[Op]) -> str:
    """The types of the beta platforms. Instagram, TikTok and the envelopes are written by hand in _types.py."""
    known = set(hand_written_types())
    names: List[str] = []
    for op in ops:
        if op.item not in known and op.item in spec["components"]["schemas"] and op.item not in names:
            names.append(op.item)
    classes: List[str] = []
    for name in names:
        users = [f"``{op.namespace}.{op.name}()``" for op in ops if op.item == name]
        typed_dict(name, spec["components"]["schemas"][name], classes, doc=f"Returned by {', '.join(users)}.")
    body = "\n\n\n".join(classes)
    exported = re.findall(r"^class ([A-Za-z]\w*)\(", body, re.M)
    typing = [n for n in ["Any", "Dict", "List", "Literal", "Optional", "TypedDict"] if re.search(rf"\b{n}\b", body)]
    all_ = "\n".join(f'    "{n}",' for n in exported)
    return f'''# This file is generated by scripts/generate.py from scripts/openapi.json. Do not edit it by hand.
"""Response types of the beta platforms. Field names match the JSON the API sends."""

from __future__ import annotations

from typing import {", ".join(typing)}

__all__ = [
{all_}
]


{body}
'''


def hand_written_types() -> List[str]:
    source = (ROOT / "src" / "handlehaul" / "_types.py").read_text(encoding="utf-8")
    return re.findall(r'^    "(\w+)",', source, re.M)


def main() -> None:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    ops = load_ops(spec)
    types = platform_types(spec, ops)
    TYPES_OUT.write_text(types, encoding="utf-8")
    lists = [op for op in ops if op.is_list]
    body = ""
    for is_async in (False, True):
        body += "".join(list_class(op, is_async) for op in lists)
    for is_async in (False, True):
        for namespace in PLATFORMS:
            body += namespace_class(namespace, ops, is_async)
        body += client_class(ops, is_async)
    OUT.write_text(header(body, re.findall(r'^    "(\w+)",', types, re.M)) + body.rstrip() + "\n", encoding="utf-8")
    API_MD.write_text(api_md(ops), encoding="utf-8")
    print(f"wrote {OUT.name}, {TYPES_OUT.name} and {API_MD.name} ({len(ops)} operations, {len(lists)} paginated)")


if __name__ == "__main__":
    main()
