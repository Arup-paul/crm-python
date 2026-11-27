"""Auth API: login, refresh via the HttpOnly cookie, /me, logout (Days 8–9)."""

import re
from datetime import timedelta

import pytest
from django.conf import settings
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from conftest import PASSWORD

LOGIN_URL = "/api/v1/auth/login/"
REFRESH_URL = "/api/v1/auth/refresh/"
LOGOUT_URL = "/api/v1/auth/logout/"
ME_URL = "/api/v1/auth/me/"
COOKIE = settings.REFRESH_COOKIE_NAME


def login(client, user, password=PASSWORD):
    return client.post(LOGIN_URL, {"email": user.email, "password": password}, format="json")


def bearer(client, token):
    """Make every later request from this client send `Authorization: Bearer <token>`."""
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def expired_access_token(user):
    token = AccessToken.for_user(user)
    token.set_exp(lifetime=-timedelta(seconds=1))  # expired one second ago
    assert token["exp"] < token["iat"]  # guard: the helper really made an expired token
    return token


# --- login ---


def test_login_returns_access_token_and_sets_refresh_cookie(api_client, make_user):
    response = login(api_client, make_user())

    assert response.status_code == 200
    assert "access" in response.data
    assert "refresh" not in response.data  # Day 9: never in the body
    cookie = response.cookies[COOKIE]
    assert cookie["httponly"]
    assert cookie["path"] == "/api/v1/auth/"
    assert cookie["samesite"] == "Lax"
    assert cookie["max-age"] == 604800  # 7 days, the same as the refresh token's lifetime
    payload = AccessToken(response.data["access"]).payload
    assert payload["exp"] - payload["iat"] == 600  # the access token lives 10 minutes


def test_login_with_wrong_password_fails(api_client, make_user):
    response = login(api_client, make_user(), password="wrong-password")

    assert response.status_code == 401
    assert response.data["error"]["code"] == "no_active_account"
    assert COOKIE not in response.cookies


def _unknown_email(client, user):
    return client.post(LOGIN_URL, {"email": "nobody@example.com", "password": PASSWORD}, format="json")


def _inactive_user(client, user):
    user.is_active = False
    user.save(update_fields=["is_active"])
    return login(client, user)  # the right password, but the account is disabled


@pytest.mark.parametrize("attempt", [_unknown_email, _inactive_user], ids=["unknown_email", "inactive_user"])
def test_failed_login_never_says_why(api_client, make_user, attempt):
    """An unknown email or an inactive user gets the same answer as a wrong password: nobody can probe accounts."""
    user = make_user()
    reference = login(api_client, user, password="wrong-password")  # the answer for a wrong password

    response = attempt(api_client, user)

    assert response.status_code == 401
    assert response.data == reference.data  # same code and same message
    assert response.data["error"]["code"] == "no_active_account"
    assert COOKIE not in response.cookies


def test_login_with_missing_fields_fails(api_client, db):
    response = api_client.post(LOGIN_URL, {}, format="json")

    assert response.status_code == 400
    assert response.data["error"]["code"] == "validation_error"
    assert {"email", "password"} <= set(response.data["error"]["fields"])


def test_login_email_is_case_insensitive(api_client, make_user):
    make_user(email="rahim@example.com")

    response = api_client.post(LOGIN_URL, {"email": "Rahim@Example.COM", "password": PASSWORD}, format="json")

    assert response.status_code == 200


# --- /me ---


def test_me_needs_an_access_token(api_client):
    response = api_client.get(ME_URL)

    assert response.status_code == 401
    assert response.data["error"]["code"] == "not_authenticated"


def test_me_returns_the_logged_in_user(auth_client, make_user):
    user = make_user(role="manager")

    response = auth_client(user).get(ME_URL)

    assert response.status_code == 200
    assert response.data == {  # exact: these values and no other keys
        "id": user.id,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "role": "manager",
    }


def test_me_returns_only_the_public_fields(auth_client, make_user):
    response = auth_client(make_user()).get(ME_URL)

    assert set(response.data) == {"id", "email", "first_name", "last_name", "role"}  # no password hash


def test_me_with_a_junk_token_fails(api_client):
    response = bearer(api_client, "hello123").get(ME_URL)

    assert response.status_code == 401
    assert response.data["error"]["code"] == "token_not_valid"


def test_me_with_an_expired_token_fails(api_client, make_user):
    response = bearer(api_client, expired_access_token(make_user())).get(ME_URL)

    assert response.status_code == 401
    assert response.data["error"]["code"] == "token_not_valid"


def test_me_with_a_refresh_token_fails(api_client, make_user):
    response = bearer(api_client, RefreshToken.for_user(make_user())).get(ME_URL)  # token_type is "refresh"

    assert response.status_code == 401
    assert response.data["error"]["code"] == "token_not_valid"


def test_me_for_an_inactive_user_fails(auth_client, make_user):
    user = make_user()
    client = auth_client(user)  # the token was issued while the user was active
    user.is_active = False
    user.save(update_fields=["is_active"])

    response = client.get(ME_URL)

    assert response.status_code == 401
    assert response.data["error"]["code"] == "authentication_failed"
    assert response.data["error"]["message"] == "User is inactive"  # proves which branch refused it


def test_me_for_a_deleted_user_fails(auth_client, make_user):
    user = make_user()
    client = auth_client(user)
    user.delete()  # the token is still validly signed, but its user_id points at nobody

    response = client.get(ME_URL)

    assert response.status_code == 401
    assert response.data["error"]["code"] == "authentication_failed"
    assert response.data["error"]["message"] == "User not found"


# --- refresh ---


def test_refresh_uses_the_cookie_and_rotates_it(api_client, make_user):
    login(api_client, make_user())  # the client keeps the cookie, like a browser
    old_refresh = api_client.cookies[COOKIE].value

    response = api_client.post(REFRESH_URL)

    assert response.status_code == 200
    assert "access" in response.data
    assert "refresh" not in response.data
    new_cookie = response.cookies[COOKIE]
    assert new_cookie.value != old_refresh
    # the rotated cookie keeps the login cookie's attributes, or the browser would end up with two cookies
    assert new_cookie["httponly"]
    assert new_cookie["path"] == "/api/v1/auth/"
    assert new_cookie["samesite"] == "Lax"
    assert new_cookie["max-age"] == 604800


def test_refresh_without_a_cookie_fails(api_client):
    response = api_client.post(REFRESH_URL)

    assert response.status_code == 401
    assert response.data["error"]["code"] == "not_authenticated"


def test_old_refresh_token_is_rejected_after_rotation(api_client, make_user):
    login(api_client, make_user())
    old_refresh = api_client.cookies[COOKIE].value
    api_client.post(REFRESH_URL)  # rotates: old token goes on the blacklist

    api_client.cookies[COOKIE] = old_refresh  # an attacker replaying a stolen old token
    response = api_client.post(REFRESH_URL)

    assert response.status_code == 401
    assert response.data["error"]["code"] == "token_not_valid"


def test_refresh_with_a_garbage_cookie_fails(api_client):
    api_client.cookies[COOKIE] = "not-a-token"

    response = api_client.post(REFRESH_URL)

    assert response.status_code == 401
    assert response.data["error"]["code"] == "token_not_valid"


def test_refresh_for_an_inactive_user_fails(api_client, make_user):
    user = make_user()
    login(api_client, user)
    user.is_active = False
    user.save(update_fields=["is_active"])

    response = api_client.post(REFRESH_URL)

    assert response.status_code == 401
    assert response.data["error"]["code"] == "no_active_account"


def test_refresh_ignores_the_request_body(api_client, make_user):
    login(api_client, make_user())

    response = api_client.post(REFRESH_URL, {"refresh": "junk"}, format="json")

    assert response.status_code == 200  # the cookie was used, the body was not
    assert "access" in response.data


def test_refresh_works_with_an_expired_access_token(api_client, make_user):
    """The React silent refresh sends the old, expired access token along; /refresh/ must not mind."""
    user = make_user()
    login(api_client, user)
    bearer(api_client, expired_access_token(user))

    response = api_client.post(REFRESH_URL)

    assert response.status_code == 200
    assert "access" in response.data


# --- logout ---


def test_logout_blacklists_the_token_and_clears_the_cookie(api_client, make_user):
    login(api_client, make_user())
    refresh = api_client.cookies[COOKIE].value

    response = api_client.post(LOGOUT_URL)

    assert response.status_code == 204
    assert response.cookies[COOKIE].value == ""  # Set-Cookie with an empty value and max-age=0
    assert response.cookies[COOKIE]["max-age"] == 0
    assert response.cookies[COOKIE]["path"] == "/api/v1/auth/"  # same path as when set, or the browser keeps it
    api_client.cookies[COOKIE] = refresh  # try to use the token after logout
    assert api_client.post(REFRESH_URL).status_code == 401


def test_logout_without_a_cookie_still_succeeds(api_client):
    assert api_client.post(LOGOUT_URL).status_code == 204


def test_logout_with_a_garbage_cookie_succeeds(api_client):
    api_client.cookies[COOKIE] = "not-a-token"

    assert api_client.post(LOGOUT_URL).status_code == 204


def test_logout_with_an_already_blacklisted_token_succeeds(api_client, make_user):
    login(api_client, make_user())
    refresh = api_client.cookies[COOKIE].value
    api_client.post(LOGOUT_URL)  # first logout: the token goes on the blacklist, the jar gets an empty cookie

    api_client.cookies[COOKIE] = refresh  # put the blacklisted token back, or we'd only test the empty cookie
    response = api_client.post(LOGOUT_URL)

    assert response.status_code == 204


def test_logout_works_with_an_expired_access_token(api_client, make_user):
    user = make_user()
    login(api_client, user)
    refresh = api_client.cookies[COOKIE].value
    bearer(api_client, expired_access_token(user))  # the 10 minutes are over

    response = api_client.post(LOGOUT_URL)

    assert response.status_code == 204
    api_client.cookies[COOKIE] = refresh  # prove the token was really revoked
    refreshed = api_client.post(REFRESH_URL)
    assert refreshed.status_code == 401
    assert refreshed.data["error"]["code"] == "token_not_valid"


# --- throttling (Day 11) ---


def test_login_is_throttled_after_5_tries_a_minute(api_client, make_user):
    """Covers the spec scenarios "Sixth attempt in a minute" and "Fifth attempt is still allowed"."""
    user = make_user()
    for _ in range(5):  # the 5th try is still processed normally
        assert login(api_client, user, password="wrong-password").status_code == 401

    response = login(api_client, user)  # even the right password is refused now

    assert response.status_code == 429
    assert response.data["error"]["code"] == "throttled"
    assert "Retry-After" in response.headers
    assert set(response.data) == {"error"}  # no access token in the body
    assert COOKIE not in response.cookies  # and no refresh cookie


def test_correct_logins_count_towards_the_limit(api_client, make_user):
    user = make_user()
    for _ in range(5):
        response = login(api_client, user)
        assert response.status_code == 200
        assert "Retry-After" not in response.headers

    assert login(api_client, user).status_code == 429


def test_other_addresses_have_their_own_allowance(api_client, make_user):
    user = make_user()
    body = {"email": user.email, "password": "wrong-password"}
    for _ in range(5):
        api_client.post(LOGIN_URL, body, format="json", REMOTE_ADDR="10.0.0.1")
    assert api_client.post(LOGIN_URL, body, format="json", REMOTE_ADDR="10.0.0.1").status_code == 429

    response = api_client.post(LOGIN_URL, body, format="json", REMOTE_ADDR="10.0.0.2")

    assert response.status_code == 401  # processed normally, not 429


def test_throttled_response_says_when_to_retry(api_client, make_user):
    user = make_user()
    for _ in range(5):
        login(api_client, user, password="wrong-password")

    response = login(api_client, user)

    assert response.status_code == 429
    assert response.data["error"]["code"] == "throttled"
    assert set(response.data["error"]) == {"code", "message"}
    retry_after = int(response.headers["Retry-After"])
    assert 1 <= retry_after <= 60
    assert re.search(rf"\b{retry_after} seconds\b", response.data["error"]["message"])  # "6" must not match "60"
