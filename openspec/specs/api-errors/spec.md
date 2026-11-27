# api-errors Specification

## Purpose

One error shape for the whole API, so the React app can handle every failure with one piece of code that reads the
`code` field, whichever part of the system raised the error.

## Requirements

### Requirement: One error shape
The system SHALL answer every API error, to a client that sends no `Accept` header or accepts `application/json`,
with a JSON body of the form
`{"error": {"code": <string>, "message": <string>}}`, plus a `fields` object for validation errors only: `fields`
MUST NOT appear in any other error. `code` MUST be a stable, machine-readable string; `message` MUST be
human-readable text. The HTTP status code MUST still describe the error (401, 403, 404, 405, 429, 500 and so on).

#### Scenario: Not signed in
- **WHEN** a client calls a protected endpoint without a token
- **THEN** the response is 401 and the body is `{"error": {"code": "not_authenticated", "message": <text>}}`

#### Scenario: Wrong HTTP method
- **WHEN** a client sends `GET` to `/api/v1/auth/login/`
- **THEN** the response is 405 with error code `method_not_allowed`

#### Scenario: Only validation errors have `fields`
- **WHEN** a client causes a 401 (invalid token), a 404 (unknown URL) or a 405 (wrong method)
- **THEN** each error object has exactly the keys `code` and `message`, and no `fields`

#### Scenario: Invalid token carries the same shape
- **WHEN** a client calls a protected endpoint with `Authorization: Bearer hello123`
- **THEN** the response is 401 with error code `token_not_valid` and a text `message`

#### Scenario: Body that is not valid JSON
- **WHEN** a client posts the text `{not json` with `Content-Type: application/json` to `/api/v1/auth/login/`
- **THEN** the response is 400 with error code `parse_error`

#### Scenario: Not found raised by Django code
- **WHEN** code behind an API endpoint raises Django's `Http404`
- **THEN** the response is 404 with error code `not_found`

#### Scenario: Permission denied raised by Django code
- **WHEN** code behind an API endpoint raises Django's `PermissionDenied`
- **THEN** the response is 403 with error code `permission_denied`

### Requirement: Validation errors list the fields
For invalid input the system SHALL answer 400 with error code `validation_error`, the message
`Some fields are invalid.` and a `fields` object that maps each field name to a list of messages. An error that
belongs to no single field MUST appear under the key `non_field_errors`.

#### Scenario: Required fields missing
- **WHEN** a client posts an empty JSON body to `/api/v1/auth/login/`
- **THEN** the response is 400 with code `validation_error` and `fields` has the keys `email` and `password`, each a list of messages

#### Scenario: Error that belongs to no field
- **WHEN** code behind an API endpoint raises Django's `ValidationError("Deal is closed.")` with no field name
- **THEN** the response is 400 with code `validation_error` and `fields` is `{"non_field_errors": ["Deal is closed."]}`

#### Scenario: Error that belongs to a field
- **WHEN** code behind an API endpoint raises Django's `ValidationError({"email": ["Not valid."]})`
- **THEN** the response is 400 with code `validation_error` and `fields` is `{"email": ["Not valid."]}`

### Requirement: Unknown API URLs answer 404 in JSON
The system SHALL answer a `GET`, `POST`, `PUT`, `PATCH` or `DELETE` request to an unknown URL under `/api/`
with status 404 and error code `not_found` in the standard shape. To a client that sends no `Accept` header or
accepts `application/json`, it MUST NOT answer with an HTML page.

#### Scenario: Unknown URL, GET
- **WHEN** a client sends `GET /api/nope/`
- **THEN** the response is 404 with code `not_found` and a JSON body

#### Scenario: Unknown URL under the versioned prefix, POST
- **WHEN** a client sends `POST /api/v1/nope/` with a JSON body
- **THEN** the response is 404 with code `not_found` and a JSON body

### Requirement: Unexpected errors do not leak details
When debug mode is off, the system SHALL answer an unexpected exception (a bug) with status 500, error code
`server_error` and the fixed message `Something went wrong.`. The response MUST NOT contain the exception text,
a traceback or any file path.

#### Scenario: Unexpected exception in production mode
- **WHEN** an endpoint raises an exception that is not an expected API error, while debug mode is off
- **THEN** the response is 500 and the body is exactly `{"error": {"code": "server_error", "message": "Something went wrong."}}`

#### Scenario: Unexpected exception in debug mode
- **WHEN** an endpoint raises an exception that is not an expected API error, while debug mode is on
- **THEN** the API error handler does not build a JSON body, and the exception reaches Django (which shows its debug page)
