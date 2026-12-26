"""Exceptions raised by the HandleHaul client, one class per HTTP status family plus a few common codes."""

from __future__ import annotations

import email.utils
import math
import time
from typing import Any, Dict, List, Literal, Mapping, Optional, Type

__all__ = [
    "ErrorCode",
    "HandleHaulError",
    "InvalidRequestError",
    "AuthenticationError",
    "InsufficientCreditsError",
    "PermissionDeniedError",
    "PrivateAccountError",
    "NotFoundError",
    "UserNotFoundError",
    "RateLimitError",
    "ServerError",
    "OrderUnavailableError",
    "PlatformDisabledError",
    "HandleHaulConnectionError",
    "HandleHaulTimeoutError",
    "HandleHaulWarning",
]

#: Every stable ``error.code`` the API documents (https://api.handlehaul.com/docs/errors),
#: plus ``timeout`` and ``connection_error`` which the client sets when no answer arrived.
ErrorCode = Literal[
    "missing_api_key",
    "invalid_api_key",
    "too_many_bad_keys",
    "account_suspended",
    "account_closed",
    "account_rejected",
    "account_not_approved",
    "promo_limit",
    "insufficient_credits",
    "key_quota_exceeded",
    "rate_limited",
    "promo_rate_limited",
    "concurrency_limited",
    "ip_not_allowed",
    "purchase_locked",
    "invalid_request",
    "invalid_cursor",
    "user_not_found",
    "post_not_found",
    "item_not_found",
    "transcript_not_found",
    "private_account",
    "video_unavailable",
    "geo_restricted",
    "order_unavailable",
    "upstream_unavailable",
    "upstream_timeout",
    "platform_disabled",
    "service_busy",
    "not_found",
    "unauthorized",
    "forbidden",
    "internal_error",
    "timeout",
    "connection_error",
]


class HandleHaulError(Exception):
    """Every error the client raises.

    ``status`` is the HTTP status (0 when no answer arrived), ``code`` the stable
    ``error.code`` from the API (see :data:`ErrorCode`), ``request_id`` the id to quote
    to support. ``doc_url``, ``retryable``, ``param`` and ``allowed`` are None when the API
    did not send them. Failed calls are free.
    """

    def __init__(
        self,
        message: str,
        *,
        status: int = 0,
        code: str = "internal_error",
        request_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        docs: Optional[str] = None,
        retry_after: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
        doc_url: Optional[str] = None,
        retryable: Optional[bool] = None,
        param: Optional[str] = None,
        allowed: Optional[List[str]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.request_id = request_id
        self.details = details
        self.docs = docs
        #: Seconds from the Retry-After header, when the API sent one.
        self.retry_after = retry_after
        self.headers = headers
        #: The docs entry for this ``code``.
        self.doc_url = doc_url
        #: True when the same request can work later, False when something has to change first.
        self.retryable = retryable
        #: On a 400: the parameter that is wrong.
        self.param = param
        #: On a 400: the values ``param`` takes, when that is a closed list.
        self.allowed = allowed

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(status={self.status}, code={self.code!r}, "
            f"message={self.message!r}, request_id={self.request_id!r})"
        )


class InvalidRequestError(HandleHaulError):
    """400: invalid parameters or cursor (``invalid_request``, ``invalid_cursor``). Retrying will not help."""


class AuthenticationError(HandleHaulError):
    """401: missing or invalid API key (``missing_api_key``, ``invalid_api_key``)."""


class InsufficientCreditsError(HandleHaulError):
    """402: out of credits (``insufficient_credits``) or past the free test calls (``promo_limit``)."""


class PermissionDeniedError(HandleHaulError):
    """403: private account, video or post that is not public everywhere, account on hold or suspended, IP not allowed."""


class PrivateAccountError(PermissionDeniedError):
    """403 ``private_account``: the API covers public accounts only. Not charged."""


class NotFoundError(HandleHaulError):
    """404: the account, post, item or transcript is not there."""


class UserNotFoundError(NotFoundError):
    """404 ``user_not_found``: no account with this username or id."""


class RateLimitError(HandleHaulError):
    """429: rate, concurrency or monthly key cap reached. Free."""


class ServerError(HandleHaulError):
    """5xx: temporarily unavailable, at capacity, or timed out. Also raised when a 5xx has no JSON body. Free."""


class OrderUnavailableError(ServerError):
    """503 ``order_unavailable``. The API no longer sends it; the class stays so that existing code keeps working."""


class PlatformDisabledError(ServerError):
    """503 ``platform_disabled``: this platform is not enabled yet. Not retried."""


class HandleHaulConnectionError(HandleHaulError):
    """The request never got an answer (DNS, TLS, connection reset...)."""


class HandleHaulTimeoutError(HandleHaulError):
    """The request took longer than the ``timeout`` option."""


class HandleHaulWarning(UserWarning):
    """A safety warning from the API (``meta.warning``) or the client."""


_BY_CODE: Dict[str, Type[HandleHaulError]] = {
    "private_account": PrivateAccountError,
    "user_not_found": UserNotFoundError,
    "order_unavailable": OrderUnavailableError,
    "platform_disabled": PlatformDisabledError,
}


def parse_retry_after(value: Optional[str]) -> Optional[float]:
    """Retry-After in seconds (number or HTTP date)."""
    if not value:
        return None
    try:
        seconds = float(value)
        return max(0.0, seconds) if math.isfinite(seconds) else None
    except ValueError:
        pass
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if parsed is None:
        return None
    return max(0.0, parsed.timestamp() - time.time())


#: Codes for a 5xx that reached the client without our JSON body (a proxy or gateway answered).
_GATEWAY_CODES = {502: "upstream_unavailable", 503: "service_busy", 504: "upstream_timeout"}


def _class_for(status: int, code: str) -> Type[HandleHaulError]:
    if code in _BY_CODE:
        return _BY_CODE[code]
    if status == 400:
        return InvalidRequestError
    if status == 401:
        return AuthenticationError
    if status == 402:
        return InsufficientCreditsError
    if status == 403:
        return PermissionDeniedError
    if status == 404:
        return NotFoundError
    if status == 429:
        return RateLimitError
    if status >= 500:
        return ServerError
    return HandleHaulError


def error_from_response(status: int, body: Any, headers: Mapping[str, str]) -> HandleHaulError:
    err = body.get("error") if isinstance(body, dict) else None
    err = err if isinstance(err, dict) else {}
    code = err.get("code") or _GATEWAY_CODES.get(status) or ("internal_error" if status >= 500 else "invalid_request")
    message = err.get("message") or f"HandleHaul API answered HTTP {status}"
    if status >= 500 and not err.get("message"):
        message += " without a JSON body. This is usually temporary: try again in a moment."
    doc_url, retryable, param, allowed = (err.get(k) for k in ("doc_url", "retryable", "param", "allowed"))
    cls = _class_for(status, code)
    return cls(
        message,
        status=status,
        code=code,
        request_id=err.get("request_id") or headers.get("x-request-id"),
        details=err.get("details"),
        docs=err.get("docs"),
        retry_after=parse_retry_after(headers.get("retry-after")),
        headers=headers,
        doc_url=doc_url if isinstance(doc_url, str) else None,
        retryable=retryable if isinstance(retryable, bool) else None,
        param=param if isinstance(param, str) else None,
        allowed=[str(v) for v in allowed] if isinstance(allowed, list) else None,
    )
