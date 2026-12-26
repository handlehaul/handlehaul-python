"""HTTP core shared by HandleHaul and AsyncHandleHaul: auth, retries, timeouts, errors, pagination."""

from __future__ import annotations

import asyncio
import json
import os
import random
import sys
import time
import warnings
from typing import (
    Any,
    AsyncIterator,
    Awaitable,
    Callable,
    Dict,
    Generic,
    Iterator,
    Mapping,
    Optional,
    Sequence,
    Set,
    TypeVar,
    Union,
)
from urllib.parse import quote

import httpx

from ._errors import (
    AuthenticationError,
    HandleHaulConnectionError,
    HandleHaulError,
    HandleHaulTimeoutError,
    HandleHaulWarning,
    error_from_response,
)
from ._types import Page
from ._version import __version__

T = TypeVar("T")

DEFAULT_BASE_URL = "https://api.handlehaul.com/v1"
DEFAULT_TIMEOUT = 60.0
DEFAULT_MAX_RETRIES = 2
DEFAULT_MAX_RETRY_AFTER = 30.0

RETRYABLE_STATUS = {429, 500, 502, 503, 504}
#: 429s that waiting a few seconds will not fix.
NO_RETRY_CODES = {"key_quota_exceeded", "too_many_bad_keys", "platform_disabled"}

QueryValue = Union[str, int, float, bool, None, Sequence[str]]

_MISSING_KEY = (
    "No HandleHaul API key. Set the HANDLEHAUL_API_KEY environment variable or pass HandleHaul(api_key=...). "
    "Get a key at https://api.handlehaul.com/signup"
)
_BROWSER_WARNING = (
    "A live HandleHaul API key is being used in a browser (Pyodide). Anyone who opens this page can copy it and "
    "spend your credits. Call the API from your server: https://api.handlehaul.com/docs/build-with-ai"
)


def seg(value: Any) -> str:
    """One URL path segment, fully encoded ("@12345" -> "%4012345", URLs included)."""
    return quote(str(value).strip(), safe="")


def clean_query(params: Mapping[str, Any]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for k, v in params.items():
        if v is None or v == "":
            continue
        if isinstance(v, bool):
            out[k] = "true" if v else "false"
        elif isinstance(v, (list, tuple)):
            out[k] = ",".join(str(x) for x in v)
        else:
            out[k] = str(v)
    return out


def backoff(attempt: int) -> float:
    """Exponential backoff with jitter: about 0.5 s, 1 s, 2 s ... capped at 8 s."""
    base = min(0.5 * (2.0**attempt), 8.0)
    return base * (0.5 + random.random() * 0.5)


class _BaseClient:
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
    ) -> None:
        key = api_key if api_key is not None else os.environ.get("HANDLEHAUL_API_KEY")
        self.api_key: Optional[str] = key.strip() if key and key.strip() else None
        self.base_url = (base_url or os.environ.get("HANDLEHAUL_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.max_retry_after = max_retry_after
        self._default_headers = dict(default_headers or {})
        self._on_warning = on_warning
        self._warned: Set[str] = set()
        if self.api_key and self.api_key.startswith(("hh_live_", "kd_live_")) and sys.platform == "emscripten":
            self._warn_once(_BROWSER_WARNING)

    # -- helpers -------------------------------------------------------

    def _headers(self, auth: bool) -> Dict[str, str]:
        headers = {
            "Accept": "application/json",
            "User-Agent": f"handlehaul-python/{__version__}",
            **self._default_headers,
        }
        if auth:
            if not self.api_key:
                raise AuthenticationError(_MISSING_KEY, status=401, code="missing_api_key")
            headers["X-Api-Key"] = self.api_key
        return headers

    def _url(self, path: str) -> str:
        return self.base_url + (path if path.startswith("/") else "/" + path)

    def _warn_once(self, message: str) -> None:
        if message in self._warned:
            return
        self._warned.add(message)
        try:
            if self._on_warning is not None:
                self._on_warning(message)
            else:
                warnings.warn(message, HandleHaulWarning, stacklevel=4)
        except HandleHaulWarning:
            raise  # warnings configured as errors
        except Exception:  # never let a warning handler break a call
            pass

    def _handle(self, response: httpx.Response) -> Dict[str, Any]:
        """Parse an answer. Returns the body on success, raises HandleHaulError otherwise."""
        try:
            body = response.json() if response.content else None
        except (json.JSONDecodeError, ValueError):
            body = None
        if response.is_success:
            if not isinstance(body, dict):
                raise HandleHaulError(
                    "The HandleHaul API sent an answer that is not JSON.",
                    status=response.status_code,
                    request_id=response.headers.get("x-request-id"),
                    headers=response.headers,
                )
            meta = body.get("meta")
            if isinstance(meta, dict) and isinstance(meta.get("warning"), str):
                self._warn_once(meta["warning"])
            return body
        raise error_from_response(response.status_code, body, response.headers)

    def _retry_wait(self, err: HandleHaulError, attempt: int, max_retries: int) -> Optional[float]:
        """Seconds to wait before retrying ``err``, or None to raise it."""
        if attempt >= max_retries:
            return None
        if isinstance(err, (HandleHaulConnectionError, HandleHaulTimeoutError)):
            return backoff(attempt)
        # 4xx other than 429 is never retried, whatever the body says.
        if err.status not in RETRYABLE_STATUS or err.code in NO_RETRY_CODES or err.retryable is False:
            return None
        if err.retry_after is not None:
            if err.retry_after > self.max_retry_after:
                return None
            return err.retry_after + random.random() * 0.25
        return backoff(attempt)


class SyncAPIClient(_BaseClient):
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
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        super().__init__(
            api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            max_retry_after=max_retry_after,
            default_headers=default_headers,
            on_warning=on_warning,
        )
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client()

    def get(
        self,
        path: str,
        params: Optional[Mapping[str, QueryValue]] = None,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        auth: bool = True,
    ) -> Dict[str, Any]:
        """GET any v1 path (e.g. a route added after this version) and return the JSON body."""
        headers = self._headers(auth)
        query = clean_query(params or {})
        retries = self.max_retries if max_retries is None else max_retries
        t = self.timeout if timeout is None else timeout
        attempt = 0
        while True:
            try:
                try:
                    response = self._client.get(self._url(path), params=query, headers=headers, timeout=t)
                except httpx.TimeoutException as e:
                    raise HandleHaulTimeoutError(f"HandleHaul API request timed out after {t} s", code="timeout") from e
                except httpx.TransportError as e:
                    raise HandleHaulConnectionError(
                        f"Could not reach the HandleHaul API: {e}", code="connection_error"
                    ) from e
                return self._handle(response)
            except HandleHaulError as err:
                wait = self._retry_wait(err, attempt, retries)
                if wait is None:
                    raise
                time.sleep(wait)
                attempt += 1

    def close(self) -> None:
        """Close the underlying HTTP connections (only if the client created them)."""
        if self._owns_client:
            self._client.close()

    def __enter__(self: T) -> T:
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()


class AsyncAPIClient(_BaseClient):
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
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        super().__init__(
            api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            max_retry_after=max_retry_after,
            default_headers=default_headers,
            on_warning=on_warning,
        )
        self._owns_client = http_client is None
        self._client = http_client or httpx.AsyncClient()

    async def get(
        self,
        path: str,
        params: Optional[Mapping[str, QueryValue]] = None,
        *,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        auth: bool = True,
    ) -> Dict[str, Any]:
        """GET any v1 path (e.g. a route added after this version) and return the JSON body."""
        headers = self._headers(auth)
        query = clean_query(params or {})
        retries = self.max_retries if max_retries is None else max_retries
        t = self.timeout if timeout is None else timeout
        attempt = 0
        while True:
            try:
                try:
                    response = await self._client.get(self._url(path), params=query, headers=headers, timeout=t)
                except httpx.TimeoutException as e:
                    raise HandleHaulTimeoutError(f"HandleHaul API request timed out after {t} s", code="timeout") from e
                except httpx.TransportError as e:
                    raise HandleHaulConnectionError(
                        f"Could not reach the HandleHaul API: {e}", code="connection_error"
                    ) from e
                return self._handle(response)
            except HandleHaulError as err:
                wait = self._retry_wait(err, attempt, retries)
                if wait is None:
                    raise
                await asyncio.sleep(wait)
                attempt += 1

    async def close(self) -> None:
        """Close the underlying HTTP connections (only if the client created them)."""
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self: T) -> T:
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.close()


# ---------------------------------------------------------------- pagination


class SyncListMethod(Generic[T]):
    """Base for list endpoints: call for one page, ``.iterate()`` for items, ``.pages()`` for pages."""

    def __init__(self, client: SyncAPIClient) -> None:
        self._client = client

    def _page(self, path: str, params: Mapping[str, QueryValue], timeout: Optional[float]) -> Page[T]:
        return Page._from(self._client.get(path, params, timeout=timeout))

    @staticmethod
    def _walk(
        fetch: Callable[[Optional[str]], Page[T]],
        cursor: Optional[str],
        limit: Optional[int],
        max_pages: Optional[int],
    ) -> Iterator[Page[T]]:
        pages = rows = 0
        while True:
            if max_pages is not None and pages >= max_pages:
                return
            if limit is not None and rows >= limit:
                return
            page = fetch(cursor)
            pages += 1
            rows += len(page.data)
            yield page
            # A cursor that points at the page we just read would loop (and bill) forever.
            if not page.has_more or page.next_cursor == cursor:
                return
            cursor = page.next_cursor

    @classmethod
    def _items(cls, pages: Iterator[Page[T]], limit: Optional[int]) -> Iterator[T]:
        if limit is not None and limit <= 0:
            return
        n = 0
        for page in pages:
            for item in page.data:
                yield item
                n += 1
                if limit is not None and n >= limit:
                    return


class AsyncListMethod(Generic[T]):
    """Base for async list endpoints: await for one page, ``async for`` over ``.iterate()`` or ``.pages()``."""

    def __init__(self, client: AsyncAPIClient) -> None:
        self._client = client

    async def _page(self, path: str, params: Mapping[str, QueryValue], timeout: Optional[float]) -> Page[T]:
        return Page._from(await self._client.get(path, params, timeout=timeout))

    @staticmethod
    async def _walk(
        fetch: Callable[[Optional[str]], Awaitable[Page[T]]],
        cursor: Optional[str],
        limit: Optional[int],
        max_pages: Optional[int],
    ) -> AsyncIterator[Page[T]]:
        pages = rows = 0
        while True:
            if max_pages is not None and pages >= max_pages:
                return
            if limit is not None and rows >= limit:
                return
            page = await fetch(cursor)
            pages += 1
            rows += len(page.data)
            yield page
            # A cursor that points at the page we just read would loop (and bill) forever.
            if not page.has_more or page.next_cursor == cursor:
                return
            cursor = page.next_cursor

    @classmethod
    async def _items(cls, pages: AsyncIterator[Page[T]], limit: Optional[int]) -> AsyncIterator[T]:
        if limit is not None and limit <= 0:
            return
        n = 0
        async for page in pages:
            for item in page.data:
                yield item
                n += 1
                if limit is not None and n >= limit:
                    return
