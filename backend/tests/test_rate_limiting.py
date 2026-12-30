import asyncio

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response

from app.rate_limiting import AuthenticationRateLimitMiddleware, _digest


class FakeRedis:
    def __init__(self, count: int):
        self.count = count
        self.keys: list[str] = []

    async def eval(self, script, number_of_keys, key, window):
        assert number_of_keys == 1
        self.keys.append(key)
        return self.count


def make_request(app, *, path="/auth/login", body=b'{"email":"Person@Example.com"}'):
    sent = False

    async def receive():
        nonlocal sent
        if sent:
            return {"type": "http.request", "body": b"", "more_body": False}
        sent = True
        return {"type": "http.request", "body": body, "more_body": False}

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "https",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [
            (b"host", b"remit.example"),
            (b"content-type", b"application/json"),
        ],
        "client": ("203.0.113.10", 12345),
        "server": ("remit.example", 443),
        "app": app,
    }
    return Request(scope, receive)


def test_auth_rate_limiter_uses_hashed_ip_and_account_keys():
    async def run():
        app = Starlette()
        redis = FakeRedis(count=1)
        app.state.rate_limit_redis = redis
        middleware = AuthenticationRateLimitMiddleware(app, production=True)

        async def call_next(_request):
            return Response("ok", status_code=200)

        response = await middleware.dispatch(make_request(app), call_next)

        assert response.status_code == 200
        assert len(redis.keys) == 2
        assert all("Person@Example.com" not in key for key in redis.keys)
        assert any(_digest("person@example.com") in key for key in redis.keys)
        assert any(_digest("203.0.113.10") in key for key in redis.keys)

    asyncio.run(run())


def test_auth_rate_limiter_returns_429_after_limit():
    async def run():
        app = Starlette()
        app.state.rate_limit_redis = FakeRedis(count=11)
        middleware = AuthenticationRateLimitMiddleware(app, production=True)

        async def call_next(_request):
            return Response("should not be called", status_code=200)

        response = await middleware.dispatch(make_request(app), call_next)

        assert response.status_code == 429
        assert response.headers["Retry-After"] == "900"

    asyncio.run(run())


def test_auth_rate_limiter_fails_closed_in_production_without_redis():
    async def run():
        app = Starlette()
        app.state.rate_limit_redis = None
        middleware = AuthenticationRateLimitMiddleware(app, production=True)

        async def call_next(_request):
            return Response("should not be called", status_code=200)

        response = await middleware.dispatch(make_request(app), call_next)

        assert response.status_code == 503

    asyncio.run(run())


def test_auth_rate_limiter_fails_open_in_development_without_redis():
    async def run():
        app = Starlette()
        app.state.rate_limit_redis = None
        middleware = AuthenticationRateLimitMiddleware(app, production=False)

        async def call_next(_request):
            return Response("ok", status_code=200)

        response = await middleware.dispatch(make_request(app), call_next)

        assert response.status_code == 200

    asyncio.run(run())
