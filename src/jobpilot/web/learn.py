"""`jobpilot learn`: GoLearn behind the site's password.

GoLearn runs code and a shell, so it lives in its own container with no internet and no published port.
This process is the only way in: it checks the site's session cookie and passes requests through,
presenting them to GoLearn as if they came from localhost, which is all GoLearn accepts.
"""
from __future__ import annotations

import asyncio
import logging
import os

import aiohttp
from aiohttp import web

from ..config import Config
from .app import COOKIE, load_secret, valid_token

log = logging.getLogger(__name__)

UPSTREAM_HOST = "127.0.0.1:7070"
HOP_HEADERS = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailer",
               "transfer-encoding", "upgrade", "host", "cookie", "content-length"}
SECRET = web.AppKey("secret", bytes)
UPSTREAM = web.AppKey("upstream", str)
CLIENT = web.AppKey("client", aiohttp.ClientSession)


def _site_port() -> str:
    return os.environ.get("WEB_PUBLISH", "8080").rsplit(":", 1)[-1]


def _upstream_headers(request: web.Request) -> dict[str, str]:
    headers = {k: v for k, v in request.headers.items() if k.lower() not in HOP_HEADERS}
    headers["Host"] = UPSTREAM_HOST
    # GoLearn compares Origin with Host; only our own origin is translated, anything else stays and is refused.
    if headers.get("Origin") == f"{request.scheme}://{request.host}":
        headers["Origin"] = f"http://{UPSTREAM_HOST}"
    # Coming here from the site's menu is a same-site navigation (other port, same host). GoLearn refuses
    # same-site requests, so the header is dropped for plain page loads only, never for API calls.
    if headers.get("Sec-Fetch-Site") == "same-site" and headers.get("Sec-Fetch-Mode") == "navigate" \
            and request.method == "GET":
        del headers["Sec-Fetch-Site"]
    return headers


async def proxy(request: web.Request) -> web.StreamResponse:
    if not valid_token(request.app[SECRET], request.cookies.get(COOKIE)):
        if request.path.startswith("/api/"):
            return web.json_response({"error": "login"}, status=401)
        raise web.HTTPFound(f"{request.scheme}://{request.url.host}:{_site_port()}/login?next=/learn")
    url = request.app[UPSTREAM] + request.path_qs
    headers = _upstream_headers(request)
    if request.headers.get("Upgrade", "").lower() == "websocket":
        return await _websocket(request, url, headers)
    async with request.app[CLIENT].request(request.method, url, headers=headers, data=await request.read(),
                                           allow_redirects=False) as upstream:
        body = await upstream.read()
        response = web.Response(status=upstream.status, body=body)
        for key, value in upstream.headers.items():
            if key.lower() not in HOP_HEADERS:
                response.headers.add(key, value)
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Cache-Control", "no-store")
    return response


async def _websocket(request: web.Request, url: str, headers: dict[str, str]) -> web.WebSocketResponse:
    headers = {k: v for k, v in headers.items() if not k.lower().startswith("sec-websocket")}
    origin = headers.pop("Origin", None)
    async with request.app[CLIENT].ws_connect(url.replace("http", "ws", 1), headers=headers,
                                              origin=origin) as upstream:
        browser = web.WebSocketResponse()
        await browser.prepare(request)

        async def pump(src, dst) -> None:
            async for msg in src:
                if msg.type == aiohttp.WSMsgType.BINARY:
                    await dst.send_bytes(msg.data)
                elif msg.type == aiohttp.WSMsgType.TEXT:
                    await dst.send_str(msg.data)
                else:
                    break

        tasks = [asyncio.create_task(pump(browser, upstream)), asyncio.create_task(pump(upstream, browser))]
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in tasks:
            task.cancel()
        await browser.close()
    return browser


def build_app(secret: bytes, upstream: str) -> web.Application:
    app = web.Application(client_max_size=2 * 1024 * 1024)
    app[SECRET] = secret
    app[UPSTREAM] = upstream.rstrip("/")

    async def client(app: web.Application):
        app[CLIENT] = aiohttp.ClientSession(auto_decompress=False, timeout=aiohttp.ClientTimeout(total=None))
        yield
        await app[CLIENT].close()

    app.cleanup_ctx.append(client)
    app.router.add_route("*", "/{tail:.*}", proxy)
    return app


def main() -> None:
    cfg = Config.from_env(need_telegram=False)
    upstream = os.environ.get("LEARN_UPSTREAM", "http://learn:7070")
    port = int(os.environ.get("LEARN_PORT", "7070"))
    log.info("GoLearn gate on port %d -> %s", port, upstream)
    web.run_app(build_app(load_secret(cfg.data_dir), upstream), host=os.environ.get("WEB_HOST", "0.0.0.0"),
                port=port, access_log=None, print=None)
