from __future__ import annotations

import json
import warnings
from typing import Any, Dict, List, Optional

import httpx
import pytest
import respx
from conftest import BASE, empty_page, error_body, meta

from handlehaul import (
    AsyncHandleHaul,
    AuthenticationError,
    HandleHaul,
    HandleHaulConnectionError,
    HandleHaulError,
    HandleHaulTimeoutError,
    HandleHaulWarning,
    InsufficientCreditsError,
    InvalidRequestError,
    NotFoundError,
    OrderUnavailableError,
    PermissionDeniedError,
    PlatformDisabledError,
    PrivateAccountError,
    RateLimitError,
    ServerError,
    UserNotFoundError,
)


def row(position: int) -> Dict[str, Any]:
    return {
        "position": position,
        "id": str(1000 + position),
        "username": f"user_{position}",
        "full_name": f"User {position}",
        "is_private": False,
        "is_verified": False,
        "profile_pic_url": "https://example.com/p.jpg",
    }


def page(start: int, count: int, next_cursor: Optional[str]) -> Dict[str, Any]:
    return {
        "data": [row(start + i) for i in range(count)],
        "pagination": {"next_cursor": next_cursor, "has_more": next_cursor is not None, "page_size": count},
        "meta": meta(order="newest_first"),
    }


# ------------------------------------------------------------------ requests


@respx.mock
def test_sends_key_and_builds_url() -> None:
    route = respx.get(f"{BASE}/instagram/users/natgeo/following").mock(
        return_value=httpx.Response(200, json=page(1, 2, None))
    )
    hh = HandleHaul(api_key="kd_test_abc")
    res = hh.instagram.following("natgeo", strict_order=True, by="username")

    req = route.calls.last.request
    assert req.url.params["strict_order"] == "true"
    assert req.url.params["by"] == "username"
    assert req.headers["x-api-key"] == "kd_test_abc"
    assert req.headers["accept"] == "application/json"
    assert req.headers["user-agent"].startswith("handlehaul-python/")
    assert res.data[0]["position"] == 1
    assert res.meta["order"] == "newest_first"
    assert res.meta["credits_charged"] == 1
    assert len(res) == 2
    assert [u["username"] for u in res] == ["user_1", "user_2"]
    assert res.next_cursor is None and res.has_more is False


@respx.mock
def test_reads_env_key_and_base_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HANDLEHAUL_API_KEY", "kd_test_env")
    monkeypatch.setenv("HANDLEHAUL_BASE_URL", "http://localhost:9000/v1/")
    route = respx.get("http://localhost:9000/v1/account").mock(
        return_value=httpx.Response(200, json={"data": {"plan": "payg"}, "meta": meta(credits_charged=0)})
    )
    res = HandleHaul().account()
    assert route.calls.last.request.headers["x-api-key"] == "kd_test_env"
    assert res.data["plan"] == "payg"


@respx.mock
def test_missing_key_raises_before_any_call() -> None:
    route = respx.get(f"{BASE}/instagram/users/natgeo").mock(return_value=httpx.Response(200, json={}))
    with pytest.raises(AuthenticationError) as exc:
        HandleHaul().instagram.profile("natgeo")
    assert exc.value.code == "missing_api_key"
    assert "HANDLEHAUL_API_KEY" in exc.value.message
    assert not route.called


@respx.mock
def test_status_needs_no_key() -> None:
    route = respx.get(f"{BASE}/status").mock(return_value=httpx.Response(200, json={"data": {"status": "ok"}}))
    res = HandleHaul().status()
    assert res.data["status"] == "ok"
    assert "x-api-key" not in route.calls.last.request.headers


@respx.mock
def test_instagram_paths_and_params() -> None:
    respx.get(url__startswith=BASE).mock(return_value=httpx.Response(200, json=empty_page()))
    ig = HandleHaul(api_key="kd_test_x").instagram
    ig.profile("@12345")
    ig.profile_by_username("natgeo")
    ig.profile_by_id("25025320", fresh=True)
    ig.followers("25025320", cursor="abcdefghijklmnopq")
    ig.posts("natgeo")
    ig.reels("natgeo", sort="views")
    ig.search_places(lat=1.5, lng=2.5)
    ig.post("https://www.instagram.com/p/C0abc123/")
    ig.post_stats(["a1", "b2"])
    ig.post_stats("a1,b2")
    ig.post_comments("C0abc123", sort="newest")
    ig.comment_replies("111", post="C0abc123")
    ig.hashtag("#space")
    ig.place_posts("444", sort="recent")
    ig.audio_trending()
    ig.resolve("https://instagram.com/natgeo")

    paths = [str(c.request.url).replace(BASE, "") for c in respx.calls]
    assert paths == [
        "/instagram/users/%4012345",
        "/instagram/users/by-username/natgeo",
        "/instagram/users/by-id/25025320?fresh=true",
        "/instagram/users/25025320/followers?cursor=abcdefghijklmnopq",
        "/instagram/users/natgeo/posts",
        "/instagram/users/natgeo/reels?sort=views",
        "/instagram/search/places?lat=1.5&lng=2.5",
        "/instagram/posts/https%3A%2F%2Fwww.instagram.com%2Fp%2FC0abc123%2F",
        "/instagram/posts/stats?ids=a1%2Cb2",
        "/instagram/posts/stats?ids=a1%2Cb2",
        "/instagram/posts/C0abc123/comments?sort=newest",
        "/instagram/comments/111/replies?post=C0abc123",
        "/instagram/hashtags/%23space",
        "/instagram/places/444/posts?sort=recent",
        "/instagram/audio/trending",
        "/instagram/resolve?url=https%3A%2F%2Finstagram.com%2Fnatgeo",
    ]


@respx.mock
def test_instagram_search_likers_embed_longform_insights_add_yours() -> None:
    respx.get(url__startswith=BASE).mock(return_value=httpx.Response(200, json=empty_page()))
    ig = HandleHaul(api_key="hh_test_x").instagram
    ig.search_following("natgeo", q="nasa")
    ig.post_likers_all("C0abc123")
    ig.search_posts("coffee")
    ig.embed("https://www.instagram.com/p/C0abc123/")
    ig.longform("787132", by="id")
    ig.post_insights("C0abc123", fresh=True)
    ig.add_yours_template("18000000000000000")
    ig.add_yours_participants("18000000000000000", cursor="c2")
    ig.add_yours_stories("18000000000000000", user_ids="1,2")
    ig.add_yours_stories("18000000000000000", user_ids=["3", "4"])
    ig.related("natgeo", with_posts=True)
    ig.post_comments("C0abc123", sort="verified")

    paths = [str(c.request.url).replace(BASE, "") for c in respx.calls]
    assert paths == [
        "/instagram/users/natgeo/following/search?q=nasa",
        "/instagram/posts/C0abc123/likers/all",
        "/instagram/search/posts?q=coffee",
        "/instagram/oembed?url=https%3A%2F%2Fwww.instagram.com%2Fp%2FC0abc123%2F",
        "/instagram/users/787132/longform?by=id",
        "/instagram/posts/C0abc123/insights?fresh=true",
        "/instagram/add-yours/18000000000000000",
        "/instagram/add-yours/18000000000000000/participants?cursor=c2",
        "/instagram/add-yours/18000000000000000/stories?user_ids=1%2C2",
        "/instagram/add-yours/18000000000000000/stories?user_ids=3%2C4",
        "/instagram/users/natgeo/related?with_posts=true",
        "/instagram/posts/C0abc123/comments?sort=verified",
    ]


@respx.mock
def test_likers_all_meta_truncated_and_like_count() -> None:
    body = {
        "data": [row(1)],
        "pagination": {"next_cursor": None, "has_more": False},
        "meta": meta(truncated=True, like_count=5321),
    }
    respx.get(f"{BASE}/instagram/posts/C0abc123/likers/all").mock(return_value=httpx.Response(200, json=body))
    p = HandleHaul(api_key="hh_test_x").instagram.post_likers_all("C0abc123")
    assert p.meta["truncated"] is True
    assert p.meta["like_count"] == 5321
    assert [u["username"] for u in p] == ["user_1"]


@respx.mock
async def test_async_add_yours_stories() -> None:
    route = respx.get(f"{BASE}/instagram/add-yours/18000000000000000/stories").mock(
        return_value=httpx.Response(200, json=empty_page())
    )
    async with AsyncHandleHaul(api_key="hh_test_x") as hh:
        await hh.instagram.add_yours_stories("18000000000000000", user_ids="1,2")
    assert route.calls.last.request.url.params["user_ids"] == "1,2"


@respx.mock
def test_tiktok_paths_and_params() -> None:
    respx.get(url__startswith=BASE).mock(return_value=httpx.Response(200, json=empty_page()))
    tt = HandleHaul(api_key="kd_test_x").tiktok
    tt.profile("@tiktok", raw=True)
    tt.posts("MS4wLjABAAAA", cursor="cur_xxxxxxxxxxxx")
    tt.followers("107955")
    tt.suggested("tiktok")
    tt.post("https://www.tiktok.com/@tiktok/video/7300000000000000000")
    tt.transcript("7300000000000000000", lang="en")
    tt.transcript_by_url(url="https://www.tiktok.com/@tiktok/video/1")
    tt.transcript_by_url(id="7300000000000000000")
    tt.comment_replies("999", post="7300000000000000000")
    tt.music("6800000000000000000")
    tt.hashtag_posts("fyp")
    tt.search("coffee", type="users", region="GB")

    paths = [str(c.request.url).replace(BASE, "") for c in respx.calls]
    assert paths == [
        "/tiktok/users/%40tiktok?raw=true",
        "/tiktok/users/MS4wLjABAAAA/posts?cursor=cur_xxxxxxxxxxxx",
        "/tiktok/users/107955/followers",
        "/tiktok/users/tiktok/suggested",
        "/tiktok/posts/https%3A%2F%2Fwww.tiktok.com%2F%40tiktok%2Fvideo%2F7300000000000000000",
        "/tiktok/posts/7300000000000000000/transcript?lang=en",
        "/tiktok/post/transcript?url=https%3A%2F%2Fwww.tiktok.com%2F%40tiktok%2Fvideo%2F1",
        "/tiktok/post/transcript?id=7300000000000000000",
        "/tiktok/comments/999/replies?post=7300000000000000000",
        "/tiktok/music/6800000000000000000",
        "/tiktok/hashtags/fyp/posts",
        "/tiktok/search?q=coffee&type=users&region=GB",
    ]


@respx.mock
def test_tiktok_profile_and_transcript_payloads() -> None:
    respx.get(f"{BASE}/tiktok/users/tiktok").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": {
                    "id": "107955",
                    "sec_uid": "MS4w",
                    "handle": "tiktok",
                    "nickname": "TikTok",
                    "avatar_url": None,
                    "is_verified": True,
                    "is_private": False,
                    "url": "https://www.tiktok.com/@tiktok",
                    "counts": {"followers": 10, "following": 1, "likes": 5, "videos": 2},
                    "bio": "hi",
                },
                "meta": meta(),
            },
        )
    )
    respx.get(f"{BASE}/tiktok/posts/1/transcript").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": {"video_id": "1", "available": True, "text": "hello", "segments": [{"start": 0, "end": 1.5}]},
                "meta": meta(),
            },
        )
    )
    hh = HandleHaul(api_key="kd_test_x")
    profile = hh.tiktok.profile("tiktok").data
    assert profile["sec_uid"] == "MS4w"
    assert profile["counts"] is not None and profile["counts"]["followers"] == 10
    transcript = hh.tiktok.transcript("1").data
    assert transcript["available"] is True
    assert transcript["segments"][0]["end"] == 1.5


@respx.mock
def test_custom_base_url() -> None:
    route = respx.get("http://localhost:8080/v1/account").mock(
        return_value=httpx.Response(200, json={"data": {}, "meta": meta()})
    )
    HandleHaul(api_key="kd_test_x", base_url="http://localhost:8080/v1/").account()
    assert route.called


@respx.mock
def test_default_headers_and_per_call_timeout() -> None:
    route = respx.get(f"{BASE}/instagram/users/natgeo").mock(
        return_value=httpx.Response(200, json={"data": {}, "meta": meta()})
    )
    HandleHaul(api_key="kd_test_x", default_headers={"X-Trace": "abc"}).instagram.profile("natgeo", timeout=5.0)
    req = route.calls.last.request
    assert req.headers["x-trace"] == "abc"
    assert req.extensions["timeout"]["read"] == 5.0


# ------------------------------------------------------------------ pagination


@respx.mock
def test_iterate_follows_cursor_and_stops_at_limit() -> None:
    route = respx.get(f"{BASE}/instagram/users/natgeo/following").mock(
        side_effect=[
            httpx.Response(200, json=page(1, 200, "cursor_page_2_xxxxxxx")),
            httpx.Response(200, json=page(201, 200, "cursor_page_3_xxxxxxx")),
            httpx.Response(200, json=page(401, 200, "cursor_page_4_xxxxxxx")),
        ]
    )
    hh = HandleHaul(api_key="kd_test_x")
    users = list(hh.instagram.following.iterate("natgeo", limit=250))
    assert len(users) == 250
    assert users[-1]["position"] == 250
    assert route.call_count == 2
    assert route.calls[1].request.url.params["cursor"] == "cursor_page_2_xxxxxxx"


@respx.mock
def test_iterate_ends_on_null_cursor() -> None:
    respx.get(f"{BASE}/instagram/users/natgeo/followers").mock(
        side_effect=[
            httpx.Response(200, json=page(1, 25, "c2_xxxxxxxxxxxxxxxx")),
            httpx.Response(200, json=page(26, 10, None)),
        ]
    )
    names = [u["username"] for u in HandleHaul(api_key="kd_test_x").instagram.followers.iterate("natgeo")]
    assert len(names) == 35


@respx.mock
def test_iterate_stops_when_has_more_is_false() -> None:
    body = page(1, 5, "c2_xxxxxxxxxxxxxxxx")
    body["pagination"]["has_more"] = False
    route = respx.get(f"{BASE}/instagram/users/natgeo/followers").mock(return_value=httpx.Response(200, json=body))
    assert len(list(HandleHaul(api_key="kd_test_x").instagram.followers.iterate("natgeo"))) == 5
    assert route.call_count == 1


@respx.mock
def test_paging_stops_on_a_repeated_cursor_and_exposes_truncated() -> None:
    body = {"data": [{"id": "1"}], "pagination": {"next_cursor": "c2", "has_more": True}, "meta": meta(truncated=True)}
    route = respx.get(f"{BASE}/instagram/users/natgeo/followers").mock(return_value=httpx.Response(200, json=body))
    pages = list(HandleHaul(api_key="kd_live_x").instagram.followers.pages("natgeo"))
    assert route.call_count == 2
    assert [p.truncated for p in pages] == [True, True]


@respx.mock
async def test_async_paging_stops_on_a_repeated_cursor() -> None:
    body = {"data": [{"id": "1"}], "pagination": {"next_cursor": "c2", "has_more": True}, "meta": meta()}
    route = respx.get(f"{BASE}/bluesky/users/nasa/followers").mock(return_value=httpx.Response(200, json=body))
    async with AsyncHandleHaul(api_key="kd_live_x") as hh:
        pages = [p async for p in hh.bluesky.followers.pages("nasa")]
    assert route.call_count == 2
    assert pages[0].truncated is False


@respx.mock
def test_two_part_paths_and_reddit_limit() -> None:
    hh = HandleHaul(api_key="kd_live_x")
    route = respx.get(url__startswith=BASE).mock(return_value=httpx.Response(200, json=empty_page()))
    hh.youtube.comment_replies("c1", video="v1", cursor="n1")
    assert str(route.calls.last.request.url) == f"{BASE}/youtube/videos/v1/comments/c1/replies?cursor=n1"
    hh.reddit.post_comments("p1", subreddit="python", limit=50)
    assert str(route.calls.last.request.url) == f"{BASE}/reddit/subreddits/python/posts/p1/comments?limit=50"


@respx.mock
def test_iterate_limit_zero_makes_no_call() -> None:
    route = respx.get(f"{BASE}/instagram/users/natgeo/followers").mock(
        return_value=httpx.Response(200, json=page(1, 5, None))
    )
    assert list(HandleHaul(api_key="kd_test_x").instagram.followers.iterate("natgeo", limit=0)) == []
    assert not route.called


@respx.mock
def test_pages_respects_max_pages_and_start_cursor() -> None:
    route = respx.get(f"{BASE}/tiktok/users/tiktok/posts").mock(
        return_value=httpx.Response(200, json=page(1, 16, "c2_xxxxxxxxxxxxxxxx"))
    )
    hh = HandleHaul(api_key="kd_test_x")
    pages = list(hh.tiktok.posts.pages("tiktok", cursor="start_xxxxxxxxxxxx", max_pages=2))
    assert len(pages) == 2
    assert route.call_count == 2
    assert route.calls[0].request.url.params["cursor"] == "start_xxxxxxxxxxxx"
    assert route.calls[1].request.url.params["cursor"] == "c2_xxxxxxxxxxxxxxxx"


@respx.mock
def test_keyless_list_iterates() -> None:
    respx.get(f"{BASE}/instagram/audio/trending").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": [{"id": "1"}, {"id": "2"}],
                "pagination": {"next_cursor": None, "has_more": False},
                "meta": meta(),
            },
        )
    )
    assert [a["id"] for a in HandleHaul(api_key="kd_test_x").instagram.audio_trending.iterate()] == ["1", "2"]


@respx.mock
def test_tiktok_search_iterates_with_params_on_every_page() -> None:
    route = respx.get(f"{BASE}/tiktok/search").mock(
        side_effect=[
            httpx.Response(
                200,
                json={"data": [{"id": "a"}], "pagination": {"next_cursor": "n2", "has_more": True}, "meta": meta()},
            ),
            httpx.Response(
                200,
                json={"data": [{"id": "b"}], "pagination": {"next_cursor": None, "has_more": False}, "meta": meta()},
            ),
        ]
    )
    ids = [r["id"] for r in HandleHaul(api_key="kd_test_x").tiktok.search.iterate("coffee", type="videos")]
    assert ids == ["a", "b"]
    second = route.calls[1].request.url.params
    assert second["q"] == "coffee" and second["type"] == "videos" and second["cursor"] == "n2"


# ------------------------------------------------------------------ errors


@pytest.mark.parametrize(
    "status,code,cls",
    [
        (400, "invalid_cursor", InvalidRequestError),
        (401, "invalid_api_key", AuthenticationError),
        (402, "insufficient_credits", InsufficientCreditsError),
        (402, "promo_limit", InsufficientCreditsError),
        (403, "private_account", PrivateAccountError),
        (403, "account_not_approved", PermissionDeniedError),
        (404, "user_not_found", UserNotFoundError),
        (404, "not_found", NotFoundError),
        (418, "something_new", HandleHaulError),
    ],
)
@respx.mock
def test_maps_errors_without_retry(status: int, code: str, cls: type) -> None:
    route = respx.get(f"{BASE}/instagram/users/natgeo").mock(
        return_value=httpx.Response(status, json=error_body(code, "nope"))
    )
    with pytest.raises(cls) as exc:
        HandleHaul(api_key="kd_live_x").instagram.profile("natgeo")
    err = exc.value
    assert type(err) is cls
    assert err.status == status
    assert err.code == code
    assert err.message == "nope"
    assert err.request_id == "req_err"
    assert err.docs == "https://api.handlehaul.com/docs/errors"
    assert route.call_count == 1


def test_error_subclasses() -> None:
    assert issubclass(PrivateAccountError, PermissionDeniedError)
    assert issubclass(UserNotFoundError, NotFoundError)
    assert issubclass(OrderUnavailableError, ServerError)
    assert issubclass(PlatformDisabledError, ServerError)
    assert "code='private_account'" in repr(PrivateAccountError("x", status=403, code="private_account"))


@respx.mock
def test_non_json_error_body() -> None:
    respx.get(f"{BASE}/instagram/users/natgeo").mock(return_value=httpx.Response(400, text="<html>bad</html>"))
    with pytest.raises(InvalidRequestError) as exc:
        HandleHaul(api_key="kd_live_x").instagram.profile("natgeo")
    assert exc.value.code == "invalid_request"


@pytest.mark.parametrize(
    "status,code", [(502, "upstream_unavailable"), (503, "service_busy"), (504, "upstream_timeout")]
)
@respx.mock
def test_html_5xx_is_a_clear_server_error(status: int, code: str) -> None:
    respx.get(f"{BASE}/reddit/users/spez").mock(return_value=httpx.Response(status, text="<html>Bad gateway</html>"))
    with pytest.raises(ServerError) as exc:
        HandleHaul(api_key="kd_live_x", max_retries=0).reddit.profile("spez")
    assert (exc.value.status, exc.value.code) == (status, code)
    assert f"HTTP {status}" in exc.value.message
    assert "<html>" not in exc.value.message


@respx.mock
def test_new_error_fields_pass_through() -> None:
    body = error_body("invalid_request", "sort must be one of: top, newest.")
    body["error"].update(
        doc_url="https://api.handlehaul.com/docs/errors#invalid_request",
        retryable=False,
        param="sort",
        allowed=["top", "newest"],
    )
    respx.get(f"{BASE}/youtube/videos/v1/comments").mock(return_value=httpx.Response(400, json=body))
    with pytest.raises(InvalidRequestError) as exc:
        HandleHaul(api_key="kd_live_x").youtube.video_comments("v1")
    err = exc.value
    assert err.doc_url == "https://api.handlehaul.com/docs/errors#invalid_request"
    assert (err.retryable, err.param, err.allowed) == (False, "sort", ["top", "newest"])


@respx.mock
def test_new_error_fields_are_none_when_not_sent() -> None:
    respx.get(f"{BASE}/x/users/jack").mock(return_value=httpx.Response(400, json=error_body("invalid_request")))
    with pytest.raises(InvalidRequestError) as exc:
        HandleHaul(api_key="kd_live_x").x.profile("jack")
    err = exc.value
    assert (err.doc_url, err.retryable, err.param, err.allowed) == (None, None, None, None)


@pytest.mark.parametrize(
    "status,code,retryable",
    [(404, "user_not_found", True), (408, "invalid_request", True), (503, "service_busy", False)],
)
@respx.mock
def test_never_retries_other_4xx_and_respects_retryable_false(status: int, code: str, retryable: bool) -> None:
    body = error_body(code)
    body["error"]["retryable"] = retryable
    route = respx.get(f"{BASE}/tiktok/users/nasa").mock(return_value=httpx.Response(status, json=body))
    with pytest.raises(HandleHaulError):
        HandleHaul(api_key="kd_live_x").tiktok.profile("nasa")
    assert route.call_count == 1


@respx.mock
def test_non_finite_retry_after_is_ignored(no_sleep: List[float]) -> None:
    respx.get(f"{BASE}/tiktok/users/nasa").mock(
        side_effect=[
            httpx.Response(429, json=error_body("rate_limited"), headers={"Retry-After": "nan"}),
            httpx.Response(200, json={"data": {}, "meta": meta()}),
        ]
    )
    HandleHaul(api_key="kd_live_x").tiktok.profile("nasa")
    assert 0 < no_sleep[0] <= 1


@respx.mock
def test_non_json_success_raises() -> None:
    respx.get(f"{BASE}/instagram/users/natgeo").mock(return_value=httpx.Response(200, text="oops"))
    with pytest.raises(HandleHaulError):
        HandleHaul(api_key="kd_live_x").instagram.profile("natgeo")


@respx.mock
def test_retries_429_after_retry_after(no_sleep: List[float]) -> None:
    route = respx.get(f"{BASE}/instagram/users/natgeo").mock(
        side_effect=[
            httpx.Response(429, json=error_body("rate_limited"), headers={"Retry-After": "2"}),
            httpx.Response(200, json={"data": {"id": "1"}, "meta": meta()}),
        ]
    )
    res = HandleHaul(api_key="kd_live_x").instagram.profile("natgeo")
    assert res.data == {"id": "1"}
    assert route.call_count == 2
    assert 2.0 <= no_sleep[0] <= 2.25


@respx.mock
def test_retry_after_http_date(no_sleep: List[float]) -> None:
    respx.get(f"{BASE}/instagram/users/natgeo").mock(
        side_effect=[
            httpx.Response(
                429, json=error_body("rate_limited"), headers={"Retry-After": "Wed, 21 Oct 2015 07:28:00 GMT"}
            ),
            httpx.Response(200, json={"data": {}, "meta": meta()}),
        ]
    )
    HandleHaul(api_key="kd_live_x").instagram.profile("natgeo")
    assert no_sleep[0] <= 0.25  # a date in the past means "now"


@respx.mock
def test_retries_5xx_then_gives_up(no_sleep: List[float]) -> None:
    route = respx.get(f"{BASE}/instagram/users/natgeo/following").mock(
        side_effect=[
            httpx.Response(502, json=error_body("upstream_unavailable")),
            httpx.Response(504, json=error_body("upstream_timeout")),
            httpx.Response(503, json=error_body("service_busy")),
        ]
    )
    with pytest.raises(ServerError) as exc:
        HandleHaul(api_key="kd_live_x", max_retries=2).instagram.following("natgeo")
    assert exc.value.code == "service_busy"
    assert route.call_count == 3
    assert len(no_sleep) == 2


@pytest.mark.parametrize(
    "status,code", [(429, "key_quota_exceeded"), (429, "too_many_bad_keys"), (503, "platform_disabled")]
)
@respx.mock
def test_no_retry_when_waiting_will_not_help(status: int, code: str) -> None:
    route = respx.get(f"{BASE}/tiktok/users/tiktok").mock(return_value=httpx.Response(status, json=error_body(code)))
    with pytest.raises(HandleHaulError) as exc:
        HandleHaul(api_key="kd_live_x").tiktok.profile("tiktok")
    assert exc.value.code == code
    assert route.call_count == 1


@respx.mock
def test_no_retry_when_retry_after_too_long() -> None:
    route = respx.get(f"{BASE}/instagram/users/natgeo").mock(
        return_value=httpx.Response(429, json=error_body("rate_limited"), headers={"Retry-After": "120"})
    )
    with pytest.raises(RateLimitError) as exc:
        HandleHaul(api_key="kd_live_x").instagram.profile("natgeo")
    assert exc.value.retry_after == 120
    assert route.call_count == 1


@respx.mock
def test_max_retry_after_is_configurable(no_sleep: List[float]) -> None:
    route = respx.get(f"{BASE}/instagram/users/natgeo").mock(
        side_effect=[
            httpx.Response(429, json=error_body("rate_limited"), headers={"Retry-After": "120"}),
            httpx.Response(200, json={"data": {}, "meta": meta()}),
        ]
    )
    HandleHaul(api_key="kd_live_x", max_retry_after=300).instagram.profile("natgeo")
    assert route.call_count == 2
    assert no_sleep[0] >= 120


@respx.mock
def test_connection_error_after_retries() -> None:
    route = respx.get(f"{BASE}/instagram/users/natgeo").mock(side_effect=httpx.ConnectError("boom"))
    with pytest.raises(HandleHaulConnectionError) as exc:
        HandleHaul(api_key="kd_live_x", max_retries=1).instagram.profile("natgeo")
    assert exc.value.code == "connection_error"
    assert route.call_count == 2


@respx.mock
def test_timeout_error() -> None:
    respx.get(f"{BASE}/instagram/users/natgeo").mock(side_effect=httpx.ReadTimeout("slow"))
    with pytest.raises(HandleHaulTimeoutError) as exc:
        HandleHaul(api_key="kd_live_x", max_retries=0).instagram.profile("natgeo")
    assert exc.value.code == "timeout"


@respx.mock
def test_meta_warning_is_surfaced_once() -> None:
    respx.get(f"{BASE}/instagram/users/natgeo").mock(
        return_value=httpx.Response(200, json={"data": {}, "meta": meta(warning="live key from a browser")})
    )
    seen: List[str] = []
    hh = HandleHaul(api_key="kd_live_x", on_warning=seen.append)
    hh.instagram.profile("natgeo")
    hh.instagram.profile("natgeo")
    assert seen == ["live key from a browser"]

    hh2 = HandleHaul(api_key="kd_live_x")
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        hh2.instagram.profile("natgeo")
    assert any(issubclass(x.category, HandleHaulWarning) for x in w)


@respx.mock
def test_context_manager_closes() -> None:
    respx.get(f"{BASE}/account").mock(return_value=httpx.Response(200, json={"data": {}, "meta": meta()}))
    with HandleHaul(api_key="kd_test_x") as hh:
        hh.account()
    assert hh._client.is_closed


def test_does_not_close_an_injected_client() -> None:
    http = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"data": {}})))
    with HandleHaul(api_key="kd_test_x", http_client=http):
        pass
    assert not http.is_closed


def test_raw_get_with_injected_http_client() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": {"path": request.url.path}, "meta": meta()})

    http = httpx.Client(transport=httpx.MockTransport(handler))
    body = HandleHaul(api_key="kd_test_x", http_client=http).get("/instagram/users/natgeo/new-route", {"x": 1})
    assert json.loads(json.dumps(body))["data"]["path"] == "/v1/instagram/users/natgeo/new-route"


# ------------------------------------------------------------------ async


@respx.mock
async def test_async_page_and_iterate() -> None:
    route = respx.get(f"{BASE}/instagram/users/natgeo/followers").mock(
        side_effect=[
            httpx.Response(200, json=page(1, 25, "c2_xxxxxxxxxxxxxxxx")),
            httpx.Response(200, json=page(26, 25, "c3_xxxxxxxxxxxxxxxx")),
            httpx.Response(200, json=page(51, 25, None)),
        ]
    )
    async with AsyncHandleHaul(api_key="kd_test_x") as hh:
        users = [u async for u in hh.instagram.followers.iterate("natgeo", limit=30)]
    assert len(users) == 30
    assert users[29]["position"] == 30
    assert route.call_count == 2


@respx.mock
async def test_async_single_and_errors(no_sleep: List[float]) -> None:
    respx.get(f"{BASE}/instagram/users/natgeo").mock(
        side_effect=[
            httpx.Response(503, json=error_body("service_busy")),
            httpx.Response(200, json={"data": {"id": "1", "username": "natgeo"}, "meta": meta()}),
        ]
    )
    respx.get(f"{BASE}/instagram/users/ghost_x").mock(
        return_value=httpx.Response(404, json=error_body("user_not_found"))
    )
    async with AsyncHandleHaul(api_key="kd_test_x") as hh:
        res = await hh.instagram.profile("natgeo")
        assert res.data["username"] == "natgeo"
        assert len(no_sleep) == 1
        with pytest.raises(UserNotFoundError):
            await hh.instagram.profile("ghost_x")


@respx.mock
async def test_async_tiktok_pages_and_keyless() -> None:
    respx.get(f"{BASE}/instagram/search/places").mock(
        return_value=httpx.Response(
            200, json={"data": [{"id": "p1"}], "pagination": {"next_cursor": None, "has_more": False}, "meta": meta()}
        )
    )
    respx.get(f"{BASE}/tiktok/users/tiktok/followers").mock(
        side_effect=[
            httpx.Response(
                200,
                json={"data": [{"id": "1"}], "pagination": {"next_cursor": "n2", "has_more": True}, "meta": meta()},
            ),
            httpx.Response(
                200,
                json={"data": [{"id": "2"}], "pagination": {"next_cursor": None, "has_more": False}, "meta": meta()},
            ),
        ]
    )
    async with AsyncHandleHaul(api_key="kd_test_x") as hh:
        pages = [p async for p in hh.instagram.search_places.pages(q="cafe")]
        tt_pages = [p async for p in hh.tiktok.followers.pages("tiktok")]
    assert len(pages) == 1
    assert pages[0].data[0]["id"] == "p1"
    assert [p.data[0]["id"] for p in tt_pages] == ["1", "2"]


@respx.mock
async def test_async_single_page_list() -> None:
    respx.get(f"{BASE}/tiktok/users/tiktok/suggested").mock(
        return_value=httpx.Response(
            200, json={"data": [{"id": "s1"}], "pagination": {"next_cursor": None, "has_more": False}, "meta": meta()}
        )
    )
    async with AsyncHandleHaul(api_key="kd_test_x") as hh:
        suggested = await hh.tiktok.suggested("tiktok")
    assert suggested.data[0]["id"] == "s1"
    assert suggested.has_more is False


@respx.mock
async def test_async_status_and_rate_limit(no_sleep: List[float]) -> None:
    respx.get(f"{BASE}/status").mock(return_value=httpx.Response(200, json={"data": {"status": "ok"}}))
    route = respx.get(f"{BASE}/tiktok/search").mock(
        side_effect=[
            httpx.Response(429, json=error_body("concurrency_limited"), headers={"Retry-After": "1"}),
            httpx.Response(200, json=empty_page()),
        ]
    )
    async with AsyncHandleHaul() as hh:
        assert (await hh.status()).data["status"] == "ok"
    async with AsyncHandleHaul(api_key="kd_test_x") as hh:
        res = await hh.tiktok.search("coffee")
    assert res.data == []
    assert route.call_count == 2
    assert 1.0 <= no_sleep[0] <= 1.25
