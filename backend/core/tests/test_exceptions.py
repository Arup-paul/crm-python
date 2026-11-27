"""The API error shape (ADR 005), tested through HTTP and by calling the handler directly (spec: api-errors)."""

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from rest_framework import exceptions as drf_exceptions

from core.exceptions import api_exception_handler

LOGIN_URL = "/api/v1/auth/login/"
ME_URL = "/api/v1/auth/me/"


def handle(exc):
    """Call the handler directly for an error it must turn into a response (never None here)."""
    response = api_exception_handler(exc, {})
    assert response is not None
    return response


# --- through HTTP ---


@pytest.mark.parametrize(
    "method,url",
    [
        ("get", "/api/nope/"),
        ("post", "/api/v1/nope/"),
        ("put", "/api/v1/nope/"),
        ("patch", "/api/v1/nope/"),
        ("delete", "/api/v1/nope/"),
    ],
)
def test_unknown_api_url_returns_json_404(api_client, method, url):
    response = getattr(api_client, method)(url, {}, format="json")

    assert response.status_code == 404
    assert response["Content-Type"] == "application/json"
    assert response.json()["error"]["code"] == "not_found"


def test_wrong_method_returns_405(api_client):
    response = api_client.get(LOGIN_URL)

    assert response.status_code == 405
    assert response.data["error"]["code"] == "method_not_allowed"


def test_malformed_json_returns_parse_error(api_client):
    response = api_client.post(LOGIN_URL, data="{not json", content_type="application/json")

    assert response.status_code == 400
    assert response.data["error"]["code"] == "parse_error"


@pytest.mark.parametrize(
    "method,url,token,status",
    [
        ("get", ME_URL, None, 401),  # no token
        ("get", ME_URL, "hello123", 401),  # junk token
        ("get", "/api/nope/", None, 404),
        ("get", LOGIN_URL, None, 405),
    ],
    ids=["401-no-token", "401-junk-token", "404", "405"],
)
def test_only_validation_errors_have_fields(api_client, method, url, token, status):
    if token:
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    response = getattr(api_client, method)(url)

    assert response.status_code == status
    assert set(response.data) == {"error"}
    assert set(response.data["error"]) == {"code", "message"}  # no "fields"
    assert isinstance(response.data["error"]["message"], str)


# --- validation errors ---


def test_validation_error_lists_the_fields(api_client):
    response = api_client.post(LOGIN_URL, {}, format="json")

    error = response.data["error"]
    assert response.status_code == 400
    assert error["code"] == "validation_error"
    assert error["message"] == "Some fields are invalid."
    assert all(isinstance(error["fields"][name], list) for name in ("email", "password"))


@pytest.mark.parametrize(
    "exc",
    [ValidationError("Deal is closed."), drf_exceptions.ValidationError("Deal is closed.")],
    ids=["django", "drf"],  # DRF's version arrives as a list: this is the case the handler's wrap exists for
)
def test_validation_error_without_a_field_goes_to_non_field_errors(exc):
    response = handle(exc)

    assert response.status_code == 400
    assert response.data["error"]["code"] == "validation_error"
    assert response.data["error"]["fields"] == {"non_field_errors": ["Deal is closed."]}


def test_django_validation_error_with_a_field_keeps_the_field_name():
    response = handle(ValidationError({"email": ["Not valid."]}))

    assert response.status_code == 400
    assert response.data["error"]["code"] == "validation_error"
    assert response.data["error"]["fields"] == {"email": ["Not valid."]}


# --- Django exceptions and bugs ---


def test_http404_becomes_not_found():
    response = handle(Http404())

    assert response.status_code == 404
    assert response.data["error"]["code"] == "not_found"


def test_permission_denied_becomes_403():
    response = handle(PermissionDenied())

    assert response.status_code == 403
    assert response.data["error"]["code"] == "permission_denied"


def test_unexpected_error_is_a_generic_500(settings, caplog):
    settings.DEBUG = False  # production mode, for this test only

    response = handle(ValueError("secret detail"))

    assert response.status_code == 500
    assert response.data == {"error": {"code": "server_error", "message": "Something went wrong."}}
    assert "secret detail" not in str(response.data)
    assert "Unhandled API error" in caplog.text  # the details go to the log, not to the client


def test_unexpected_error_in_debug_mode_reaches_django(settings):
    settings.DEBUG = True

    assert api_exception_handler(ValueError("secret detail"), {}) is None  # Django shows its debug page
