"""GET /api/health/: public monitoring check (spec: health). Needs the compose `db` and `redis` services."""

from types import SimpleNamespace

import pytest
import redis
from django.db import OperationalError

HEALTH_URL = "/api/health/"


def _raise(error):
    def _fail(*args, **kwargs):
        raise error

    return _fail


def test_health_is_ok_when_everything_works(api_client, db):
    response = api_client.get(HEALTH_URL)  # real Postgres, real Redis

    assert response.status_code == 200
    assert response.data == {"db": "ok", "redis": "ok"}


def test_health_is_503_when_redis_is_down(api_client, db, monkeypatch):
    # Break the I/O call, not our helper, so the view's own `except redis.RedisError` really runs.
    monkeypatch.setattr(redis.Redis, "ping", _raise(redis.ConnectionError("down")))

    response = api_client.get(HEALTH_URL)

    assert response.status_code == 503
    assert response.data == {"db": "ok", "redis": "error"}


def test_health_is_503_when_the_database_is_down(api_client, db, monkeypatch):
    # Swap only the view module's `connection` for a stand-in whose cursor() fails, the way Postgres does when it is
    # gone (OperationalError is a DatabaseError). Patching the real connection would also break pytest-django's
    # rollback at teardown, which runs before monkeypatch undoes its changes.
    broken = SimpleNamespace(cursor=_raise(OperationalError("down")))
    monkeypatch.setattr("core.views.connection", broken)

    response = api_client.get(HEALTH_URL)

    assert response.status_code == 503
    assert response.data == {"db": "error", "redis": "ok"}


def test_health_ignores_a_bad_token(api_client, db):
    api_client.credentials(HTTP_AUTHORIZATION="Bearer hello123")

    response = api_client.get(HEALTH_URL)

    assert response.status_code == 200  # no authenticator runs on this view
    assert response.data == {"db": "ok", "redis": "ok"}  # the same answer as for an anonymous client


@pytest.mark.parametrize("method", ["post", "head"])
def test_health_rejects_other_methods(api_client, db, method):
    response = getattr(api_client, method)(HEALTH_URL)

    assert response.status_code == 405
    if method != "head":  # a HEAD response carries no body on the wire
        assert response.data["error"]["code"] == "method_not_allowed"
