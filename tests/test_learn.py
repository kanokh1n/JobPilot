import asyncio

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from jobpilot.web import learn
from jobpilot.web.app import COOKIE, Site

SECRET = b"s" * 32


def _token():
    return Site(db=None, password="x", secret=SECRET, tz="UTC", accounts_path=None).make_token()


async def _echo(request: web.Request) -> web.Response:
    return web.json_response({"host": request.host, "origin": request.headers.get("Origin"),
                              "cookie": request.headers.get("Cookie"),
                              "fetch_site": request.headers.get("Sec-Fetch-Site"),
                              "path": request.path_qs, "body": await request.text()})


async def _shell(request: web.Request) -> web.WebSocketResponse:
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    await ws.send_str("origin " + request.headers.get("Origin", ""))
    async for msg in ws:
        await ws.send_bytes(b"echo " + msg.data)
    return ws


def _run(scenario):
    async def main():
        upstream = web.Application()
        upstream.router.add_get("/api/lesson/a/b/terminal", _shell)
        upstream.router.add_route("*", "/{tail:.*}", _echo)
        async with TestServer(upstream) as up:
            async with TestClient(TestServer(learn.build_app(SECRET, str(up.make_url(""))))) as client:
                await scenario(client)

    asyncio.run(main())


def test_needs_the_site_login():
    async def scenario(client):
        r = await client.get("/", allow_redirects=False)
        assert r.status == 302 and r.headers["Location"].endswith(":8080/login?next=/learn")
        r = await client.post("/api/lesson/a/b/run", json={"code": "x"})
        assert r.status == 401
        client.session.cookie_jar.update_cookies({COOKIE: "1.forged"})
        r = await client.get("/", allow_redirects=False)
        assert r.status == 302

    _run(scenario)


def test_passes_requests_as_localhost():
    async def scenario(client):
        client.session.cookie_jar.update_cookies({COOKIE: _token()})
        own = f"http://{client.host}:{client.port}"
        r = await client.post("/api/lesson/a/b/run?x=1", json={"code": "package main"},
                              headers={"Origin": own})
        data = await r.json()
        assert data["host"] == "127.0.0.1:7070" and data["origin"] == "http://127.0.0.1:7070"
        assert data["cookie"] is None and data["path"] == "/api/lesson/a/b/run?x=1"
        assert "package main" in data["body"]

        r = await client.post("/api/lesson/a/b/run", json={}, headers={"Origin": "http://evil.example"})
        assert (await r.json())["origin"] == "http://evil.example"

        r = await client.get("/", headers={"Sec-Fetch-Site": "same-site", "Sec-Fetch-Mode": "navigate"})
        assert (await r.json())["fetch_site"] is None
        r = await client.post("/api/x", json={}, headers={"Sec-Fetch-Site": "same-site", "Sec-Fetch-Mode": "cors"})
        assert (await r.json())["fetch_site"] == "same-site"

    _run(scenario)


def test_terminal_websocket():
    async def scenario(client):
        client.session.cookie_jar.update_cookies({COOKIE: _token()})
        own = f"http://{client.host}:{client.port}"
        async with client.ws_connect("/api/lesson/a/b/terminal", origin=own) as ws:
            assert (await ws.receive_str()) == "origin http://127.0.0.1:7070"
            await ws.send_bytes(b"ls")
            assert (await ws.receive_bytes()) == b"echo ls"

    _run(scenario)
