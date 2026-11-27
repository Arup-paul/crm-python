# health Specification

## Purpose

A public endpoint that monitoring tools and load balancers call to learn whether the API and the services it needs
(database and Redis) are working.

## Requirements

### Requirement: Health check
The system SHALL answer `GET /api/health/` without any authentication. The body MUST be a JSON object with the
keys `db` and `redis`, each `"ok"` or `"error"`. The status MUST be 200 when both are `"ok"` and 503 when either is
`"error"`. Any method other than `GET` (and `OPTIONS`, which the framework answers itself) MUST get 405.

#### Scenario: Everything works
- **WHEN** an anonymous client calls `GET /api/health/` while Postgres and Redis both answer
- **THEN** the response is 200 and the body is `{"db": "ok", "redis": "ok"}`

#### Scenario: Redis is down
- **WHEN** an anonymous client calls the health endpoint while Redis does not answer and the database does
- **THEN** the response is 503 and the body is `{"db": "ok", "redis": "error"}`

#### Scenario: Database is down
- **WHEN** an anonymous client calls the health endpoint while the database does not answer and Redis does
- **THEN** the response is 503 and the body is `{"db": "error", "redis": "ok"}`

#### Scenario: Bad token does not matter
- **WHEN** a client calls the health endpoint with `Authorization: Bearer hello123`
- **THEN** the response is the same as for an anonymous client (200 when healthy), not a 401

#### Scenario: Wrong method
- **WHEN** a client sends `POST` or `HEAD` to `/api/health/`
- **THEN** the response is 405 (for `POST`, with error code `method_not_allowed`)
