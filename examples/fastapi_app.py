"""FastAPI endpoint: GET /recent-follows/{username}

    pip install handlehaul fastapi uvicorn
    HANDLEHAUL_API_KEY=hh_test_... uvicorn examples.fastapi_app:app --reload

The API key stays on the server. Browser code calls this endpoint, never the
HandleHaul API directly. The endpoint is not an open proxy: one route, validated input.
Rows are the latest follows only when "order" is "newest_first"; the list does not promise it.
"""

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Dict

from fastapi import FastAPI, HTTPException, Path

from handlehaul import AsyncHandleHaul, HandleHaulError


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # One client for the whole app (connection pooling), closed on shutdown.
    app.state.hh = AsyncHandleHaul()  # reads HANDLEHAUL_API_KEY
    yield
    await app.state.hh.close()


app = FastAPI(lifespan=lifespan)


@app.get("/recent-follows/{username}")
async def recent_follows(username: str = Path(pattern=r"^[A-Za-z0-9._]{1,30}$")) -> Dict[str, Any]:
    hh: AsyncHandleHaul = app.state.hh
    try:
        page = await hh.instagram.following(username)
    except HandleHaulError as e:
        status = e.status if e.code in ("private_account", "user_not_found") else 502
        raise HTTPException(status_code=status, detail=e.code) from e
    return {
        "username": username,
        "order": page.meta.get("order"),
        "recent_follows": [
            {"position": u["position"], "username": u["username"], "full_name": u["full_name"]} for u in page.data[:25]
        ],
    }
