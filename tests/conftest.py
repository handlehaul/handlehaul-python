from __future__ import annotations

from typing import Any, Dict, List

import pytest

import handlehaul._base as base

BASE = "https://api.handlehaul.com/v1"


def meta(**extra: Any) -> Dict[str, Any]:
    m: Dict[str, Any] = {
        "request_id": "req_test",
        "cached": False,
        "cache_age_seconds": 0,
        "credits_charged": 1,
        "credits_remaining": 999,
    }
    m.update(extra)
    return m


def empty_page() -> Dict[str, Any]:
    return {"data": [], "pagination": {"next_cursor": None, "has_more": False}, "meta": meta()}


def error_body(code: str, message: str = "msg") -> Dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "request_id": "req_err",
            "docs": "https://api.handlehaul.com/docs/errors",
        },
        "meta": {"request_id": "req_err", "credits_charged": 0},
    }


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> List[float]:
    """Record retry waits instead of sleeping, and keep the real environment out of the tests."""
    waits: List[float] = []

    async def fake_async_sleep(s: float) -> None:
        waits.append(s)

    monkeypatch.setattr(base.time, "sleep", lambda s: waits.append(s))
    monkeypatch.setattr(base.asyncio, "sleep", fake_async_sleep)
    monkeypatch.delenv("HANDLEHAUL_API_KEY", raising=False)
    monkeypatch.delenv("HANDLEHAUL_BASE_URL", raising=False)
    return waits
