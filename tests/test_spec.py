"""Every operation in the OpenAPI snapshot has a method that calls the right path, sync and async."""

from __future__ import annotations

import inspect
import json
import pathlib
import re
import sys
from typing import Any, Callable, Dict, List, Set, Tuple

import httpx
import pytest
import respx
from conftest import BASE, empty_page

import handlehaul
from handlehaul import AsyncHandleHaul, HandleHaul, _platform_types, _types
from handlehaul._errors import ErrorCode

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = json.loads((ROOT / "scripts" / "openapi.json").read_text())
sys.path.insert(0, str(ROOT / "scripts"))
from generate import PLATFORMS, ROUTES  # noqa: E402

OPERATIONS: List[Tuple[str, str, Dict[str, Any]]] = [
    (path, op["operationId"], op) for path, item in SPEC["paths"].items() for op in item.values()
]


def test_spec_snapshot_has_routes() -> None:
    assert len(OPERATIONS) >= 98
    assert SPEC["servers"][0]["url"] == BASE


def test_every_operation_is_mapped() -> None:
    assert sorted(ROUTES) == sorted(op_id for _, op_id, _ in OPERATIONS)


def test_every_platform_has_a_namespace() -> None:
    in_spec = {path.split("/")[1] for path, _, _ in OPERATIONS} - {"account", "status"}
    assert set(PLATFORMS) == in_spec
    hh = HandleHaul(api_key="kd_test_x")
    for name, (cls, _, _) in PLATFORMS.items():
        assert type(getattr(hh, name)).__name__ == cls
        assert cls in handlehaul.__all__ and "Async" + cls in handlehaul.__all__


def _fields(schema: Dict[str, Any]) -> Set[str]:
    if "$ref" in schema:
        schema = SPEC["components"]["schemas"][schema["$ref"].rsplit("/", 1)[-1]]
    names = set(schema.get("properties", {}))
    for part in schema.get("allOf", []):
        names |= _fields(part)
    return names


def test_types_have_every_field_in_the_spec() -> None:
    missing = {}
    checked = 0
    for name, schema in SPEC["components"]["schemas"].items():
        cls = getattr(_platform_types, name, None) or getattr(_types, name, None)
        if not hasattr(cls, "__total__"):
            continue
        checked += 1
        have = set(cls.__annotations__)
        if _fields(schema) - have:
            missing[name] = sorted(_fields(schema) - have)
    assert missing == {}
    assert checked > 50


def test_api_md_lists_every_method() -> None:
    doc = (ROOT / "api.md").read_text(encoding="utf-8")
    for namespace, name in ROUTES.values():
        assert f"`{namespace + '.' if namespace else ''}{name}(" in doc


def test_error_codes_match_spec() -> None:
    spec_codes = set(SPEC["components"]["schemas"]["Error"]["properties"]["error"]["properties"]["code"]["enum"])
    assert spec_codes <= set(ErrorCode.__args__)  # type: ignore[attr-defined]


def _target(client: Any, op_id: str) -> Callable[..., Any]:
    namespace, name = ROUTES[op_id]
    owner = getattr(client, namespace) if namespace else client
    return getattr(owner, name)  # type: ignore[no-any-return]


def _call_args(fn: Callable[..., Any]) -> Tuple[List[str], Dict[str, str]]:
    """Fill every required argument with a dummy value."""
    args: List[str] = []
    kwargs: Dict[str, str] = {}
    for p in inspect.signature(fn).parameters.values():
        if p.default is not inspect.Parameter.empty:
            continue
        if p.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD:
            args.append("v1")
        elif p.kind is inspect.Parameter.KEYWORD_ONLY:
            kwargs[p.name] = "v2"
    return args, kwargs


def _path_regex(path: str) -> str:
    return "^" + re.sub(r"\{[^}]+\}", "[^/]+", re.escape(path).replace(r"\{", "{").replace(r"\}", "}")) + "$"


def _check(request: httpx.Request, path: str, op: Dict[str, Any]) -> None:
    rel = request.url.path[len("/v1") :]
    assert re.match(_path_regex(path), rel), (rel, path)
    for p in op.get("parameters", []):
        if p["in"] == "query" and p.get("required"):
            assert p["name"] in request.url.params, (path, p["name"])
    if op.get("security") == []:
        assert "x-api-key" not in request.headers
    else:
        assert request.headers["x-api-key"] == "kd_test_x"


@pytest.mark.parametrize("path,op_id,op", OPERATIONS, ids=[o for _, o, _ in OPERATIONS])
@respx.mock
def test_sync_method_hits_spec_path(path: str, op_id: str, op: Dict[str, Any]) -> None:
    route = respx.get(url__startswith=BASE).mock(return_value=httpx.Response(200, json=empty_page()))
    fn = _target(HandleHaul(api_key="kd_test_x"), op_id)
    args, kwargs = _call_args(fn)
    fn(*args, **kwargs)
    assert route.call_count == 1
    _check(route.calls.last.request, path, op)
    if hasattr(fn, "iterate"):
        assert list(fn.iterate(*args, **kwargs)) == []


@pytest.mark.parametrize("path,op_id,op", OPERATIONS, ids=[o for _, o, _ in OPERATIONS])
@respx.mock
async def test_async_method_hits_spec_path(path: str, op_id: str, op: Dict[str, Any]) -> None:
    route = respx.get(url__startswith=BASE).mock(return_value=httpx.Response(200, json=empty_page()))
    async with AsyncHandleHaul(api_key="kd_test_x") as hh:
        fn = _target(hh, op_id)
        args, kwargs = _call_args(fn)
        await fn(*args, **kwargs)
        _check(route.calls.last.request, path, op)
        if hasattr(fn, "iterate"):
            assert [x async for x in fn.iterate(*args, **kwargs)] == []


def test_paginated_routes_have_iterators() -> None:
    hh = HandleHaul(api_key="kd_test_x")
    for _, op_id, op in OPERATIONS:
        has_cursor = any(p["name"] == "cursor" for p in op.get("parameters", []))
        assert hasattr(_target(hh, op_id), "iterate") == has_cursor, op_id
