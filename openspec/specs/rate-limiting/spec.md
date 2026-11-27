# rate-limiting Specification

## Purpose

Slow down password guessing by limiting how often one client address may try to log in, and tell a refused client
when it may try again.

## Requirements

### Requirement: Login attempts are limited
The system SHALL accept at most 5 requests per minute to `POST /api/v1/auth/login/` from one client address, for
requests that carry no forwarding header. Every request counts, whether the credentials were right or wrong.
Further requests from that address within the minute MUST be refused without checking the credentials. Each
client address MUST have its own allowance.

#### Scenario: Sixth attempt in a minute
- **WHEN** one client address sends 5 login requests with a wrong password and then a 6th with the correct password, within one minute
- **THEN** the 6th response is 429 with error code `throttled` and a `Retry-After` header, and no tokens are issued

#### Scenario: Correct logins count too
- **WHEN** one client address logs in successfully 5 times within a minute and then tries a 6th time
- **THEN** the 6th response is 429 with error code `throttled`

#### Scenario: Fifth attempt is still allowed
- **WHEN** one client address sends its 5th login request within a minute
- **THEN** the request is processed normally (200 for correct credentials, 401 for wrong ones)

#### Scenario: Another address is not affected
- **WHEN** one client address has used up its 5 attempts and a request arrives from a different address
- **THEN** the request from the different address is processed normally

### Requirement: A refused request says when to retry
A request refused by a rate limit SHALL be answered 429 with the standard error shape and error code `throttled`.
The `message` MUST state how many seconds to wait, and the response MUST carry a `Retry-After` header with that
number of seconds.

#### Scenario: Throttled response
- **WHEN** a login request is refused by the rate limit
- **THEN** the body is `{"error": {"code": "throttled", "message": <text containing the seconds to wait>}}` and the `Retry-After` header is a whole number of seconds between 1 and 60

#### Scenario: Allowed request has no Retry-After
- **WHEN** a login request is within the limit
- **THEN** the response has no `Retry-After` header
