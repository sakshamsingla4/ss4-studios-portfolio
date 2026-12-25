import os
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from database import initialize_database
from tools.catalog import (
    browse_catalog,
    get_latest_releases,
    get_ss4_info,
    search_ss4,
)
from tools.community import (
    bookmark_project,
    get_my_bookmarks,
    submit_fan_feedback,
)


BASE_DIR = Path(__file__).resolve().parent
mcp = FastMCP("SS4 Studios Connector")
allowed_hosts = ["localhost:*", "127.0.0.1:*", "[::1]:*"]
configured_hosts = os.environ.get("SS4_ALLOWED_HOSTS", "")
render_host = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "")
allowed_hosts.extend(host.strip() for host in configured_hosts.split(",") if host.strip())
if render_host:
    allowed_hosts.append(render_host)
allowed_origins = [
    "http://localhost:*",
    "http://127.0.0.1:*",
    "http://[::1]:*",
]
allowed_origins.extend(
    origin.strip()
    for origin in os.environ.get("SS4_ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
)
if render_host:
    allowed_origins.append(f"https://{render_host}")
mcp.settings.transport_security = TransportSecuritySettings(
    allowed_hosts=allowed_hosts,
    allowed_origins=allowed_origins,
)

for tool in (
    get_ss4_info,
    browse_catalog,
    search_ss4,
    get_latest_releases,
    bookmark_project,
    get_my_bookmarks,
    submit_fan_feedback,
):
    mcp.tool()(tool)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="SS4 Studios MCP Connector",
    description="Public SS4 Studios discovery and optional community tools.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.get("/", response_class=HTMLResponse)
async def landing_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"request": request},
    )


@app.get("/health")
async def health() -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "SS4 Studios MCP Connector"})


# FastMCP's app already serves its configured /mcp route. Mounting at the root
# after FastAPI's routes preserves that exact URL without a nested /mcp/mcp path.
app.mount("/", mcp.streamable_http_app())


if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8000")),
        proxy_headers=True,
    )
