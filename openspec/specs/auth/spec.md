# auth Specification

## Purpose

How a user signs in to the CRM API, stays signed in, learns who they are, and signs out. The access token travels
in the response body and the Authorization header; the refresh token lives only in an HttpOnly cookie.

## Requirements

### Requirement: Login with email and password
The system SHALL let a user sign in with `POST /api/v1/auth/login/` using their email and password. On success it
MUST return 200 with a short-lived `access` token in the JSON body (valid for 10 minutes) and MUST set the refresh
token in an HttpOnly cookie named `refresh_token`, scoped to the path `/api/v1/auth/`, with `SameSite=Lax`, valid
for 7 days. The refresh token MUST NOT appear in the response body. Email matching MUST ignore letter case.

#### Scenario: Successful login
- **WHEN** an active user posts their correct email and password
- **THEN** the response is 200, the body has an `access` key and no `refresh` key
- **AND** the response sets a `refresh_token` cookie that is HttpOnly, has path `/api/v1/auth/` and `SameSite=Lax`
- **AND** the cookie's maximum age is 7 days (604800 seconds)
- **AND** the `access` token expires 10 minutes (600 seconds) after it was issued

#### Scenario: Email in different letter case
- **WHEN** a user whose email is stored as `rahim@example.com` posts `Rahim@Example.COM` with the correct password
- **THEN** the response is 200

#### Scenario: Wrong password
- **WHEN** a client posts a known email with a wrong password
- **THEN** the response is 401 with error code `no_active_account` and no `refresh_token` cookie is set

#### Scenario: Unknown email
- **WHEN** a client posts an email that no user has, with any password
- **THEN** the response is 401 with error code `no_active_account`, the same status, code and message as for a wrong password

#### Scenario: Inactive user
- **WHEN** a user whose account is inactive posts their correct email and password
- **THEN** the response is 401 with error code `no_active_account`, the same status, code and message as for a wrong password

#### Scenario: Missing fields
- **WHEN** a client posts an empty JSON body to the login endpoint
- **THEN** the response is 400 with error code `validation_error`
- **AND** `fields` has an entry for `email` and one for `password`

### Requirement: Current user
The system SHALL return the signed-in user from `GET /api/v1/auth/me/` when the request carries a valid access
token in the header `Authorization: Bearer <token>`. The response MUST contain exactly `id`, `email`,
`first_name`, `last_name` and `role`, and nothing else. A request without a valid access token for an active user
MUST be answered 401.

#### Scenario: Valid access token
- **WHEN** an active user with the role `manager` calls `/me/` with a valid access token
- **THEN** the response is 200 with that user's `id`, `email`, `first_name`, `last_name` and `role` equal to `manager`
- **AND** the body has no other keys, so no password or hash is exposed

#### Scenario: No token
- **WHEN** a client calls `/me/` without an Authorization header
- **THEN** the response is 401 with error code `not_authenticated`

#### Scenario: Token that is not a valid token
- **WHEN** a client calls `/me/` with `Authorization: Bearer hello123`
- **THEN** the response is 401 with error code `token_not_valid`

#### Scenario: Expired access token
- **WHEN** a client calls `/me/` with an access token whose lifetime has ended
- **THEN** the response is 401 with error code `token_not_valid`

#### Scenario: Refresh token used as an access token
- **WHEN** a client sends a refresh token in the Authorization header of `/me/`
- **THEN** the response is 401 with error code `token_not_valid`

#### Scenario: User became inactive
- **WHEN** a client calls `/me/` with a valid access token that was issued to a user who is now inactive
- **THEN** the response is 401 with error code `authentication_failed`

#### Scenario: User was deleted
- **WHEN** a client calls `/me/` with a valid access token whose user no longer exists
- **THEN** the response is 401 with error code `authentication_failed`

### Requirement: Refresh through the cookie
The system SHALL issue a new access token from `POST /api/v1/auth/refresh/`, reading the refresh token from the
`refresh_token` cookie and ignoring the request body. On success it MUST return 200 with a new `access` token in
the body and MUST set a new, different refresh token in the cookie (rotation); the refresh token MUST NOT appear in
the body. A refresh token that has been used once MUST NOT work again.

#### Scenario: Successful refresh
- **WHEN** a client with a valid `refresh_token` cookie posts to `/refresh/`
- **THEN** the response is 200 with an `access` key and no `refresh` key in the body
- **AND** the response sets a `refresh_token` cookie whose value differs from the old one
- **AND** the new cookie has the same attributes as the login cookie (HttpOnly, path `/api/v1/auth/`, `SameSite=Lax`, maximum age 7 days)

#### Scenario: Expired access token in the header
- **WHEN** a client with a valid `refresh_token` cookie posts to `/refresh/` with an expired access token in the Authorization header
- **THEN** the response is 200 with a new `access` key

#### Scenario: Request body is ignored
- **WHEN** a client with a valid `refresh_token` cookie posts to `/refresh/` with a body `{"refresh": "junk"}`
- **THEN** the response is 200: the cookie is used, not the body

#### Scenario: No cookie
- **WHEN** a client posts to `/refresh/` without a `refresh_token` cookie
- **THEN** the response is 401 with error code `not_authenticated`

#### Scenario: Already-rotated token
- **WHEN** a client posts to `/refresh/` with a refresh token that was already exchanged for a new one
- **THEN** the response is 401 with error code `token_not_valid`

#### Scenario: Garbage in the cookie
- **WHEN** a client posts to `/refresh/` with a `refresh_token` cookie that is not a token
- **THEN** the response is 401 with error code `token_not_valid`

#### Scenario: User became inactive
- **WHEN** a client posts to `/refresh/` with a valid refresh token that was issued to a user who is now inactive
- **THEN** the response is 401 with error code `no_active_account`

### Requirement: Logout
The system SHALL end a session with `POST /api/v1/auth/logout/`. It MUST make the refresh token in the cookie
unusable, MUST tell the browser to delete the cookie, and MUST answer 204. It MUST work without an access token
and MUST answer 204 even when there is nothing to revoke.

#### Scenario: Logout after login
- **WHEN** a signed-in client posts to `/logout/`
- **THEN** the response is 204 and clears the `refresh_token` cookie (empty value, maximum age 0)
- **AND** posting the old refresh token to `/refresh/` afterwards gets 401

#### Scenario: Logout without a cookie
- **WHEN** a client with no `refresh_token` cookie posts to `/logout/`
- **THEN** the response is 204

#### Scenario: Logout with a token that is garbage or already revoked
- **WHEN** a client posts to `/logout/` with a `refresh_token` cookie that is not a valid token, or was already blacklisted
- **THEN** the response is 204

#### Scenario: Logout with an expired access token
- **WHEN** a client posts to `/logout/` with an expired access token in the Authorization header and a valid refresh cookie
- **THEN** the response is 204 and the refresh token is revoked
