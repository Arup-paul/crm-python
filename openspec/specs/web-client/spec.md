# web-client Specification

## Purpose

The browser app: how it is served during development, how it reaches the backend API from the same origin, and
what its start page shows about the backend's health.

## Requirements

### Requirement: Development server with an API proxy
In development the web app SHALL be served at `http://localhost:5173`, SHALL apply changes to a component's source without a
full page reload, and SHALL forward every request whose path starts with `/api/` to the backend unchanged. The browser MUST
only talk to the web app's origin, so the backend needs no cross-origin (CORS) configuration.

#### Scenario: The app loads
- **WHEN** the development stack is running and a browser opens `http://localhost:5173/`
- **THEN** the start page is shown

#### Scenario: An API call goes through the web app's origin
- **WHEN** the browser requests `http://localhost:5173/api/health/`
- **THEN** the response is the backend's own response (status code and JSON body), and no cross-origin request is made

#### Scenario: Unknown API path
- **WHEN** the browser requests `http://localhost:5173/api/nope/`
- **THEN** the response is the backend's JSON 404 with error code `not_found`, not the web app's HTML page

#### Scenario: Editing a component
- **WHEN** a developer changes the start page's source while it is open in the browser
- **THEN** the page shows the change without a full reload

### Requirement: Start page shows the backend's health
The start page SHALL call `GET /api/health/` when it opens and SHALL show one of four states: loading, **ok** (200),
**degraded** (503, naming each service that is not `ok`) or **unreachable** (no usable answer). The degraded and
unreachable states MUST offer a way to try again.

#### Scenario: Loading
- **WHEN** the start page opens and the health call has not answered yet
- **THEN** a loading message is shown and announced to screen readers

#### Scenario: Backend healthy
- **WHEN** the health call answers 200 with `{"db": "ok", "redis": "ok"}`
- **THEN** the page says the backend is ok and lists both services as ok

#### Scenario: A service is down
- **WHEN** the health call answers 503 with `{"db": "ok", "redis": "error"}`
- **THEN** the page says the backend is degraded, names Redis as the service that is down, and offers "Try again"

#### Scenario: Backend unreachable
- **WHEN** the health call fails (the backend is stopped, the answer is not JSON or not the health shape, or the status is neither 200 nor 503)
- **THEN** the page says the backend cannot be reached and offers "Try again"

#### Scenario: Backend hangs
- **WHEN** the health call has not answered after 5 seconds
- **THEN** the page says the backend cannot be reached and offers "Try again"

#### Scenario: Trying again
- **WHEN** the user activates "Try again" with the mouse or the keyboard
- **THEN** the page shows the loading state and calls the health endpoint again

### Requirement: Start page is accessible and works on small screens
Every state of the start page SHALL be announced to screen readers, every control MUST be operable with the keyboard
alone, and the page MUST be usable without horizontal scrolling at 375 px and at 1280 px wide.

#### Scenario: Keyboard only
- **WHEN** a keyboard user presses Tab until "Try again" has focus and then presses Enter
- **THEN** the focus is visible on the button, and the health call runs again

#### Scenario: Narrow screen
- **WHEN** the start page is shown at 375 px wide in any of its states
- **THEN** all text is readable and the page does not scroll sideways
