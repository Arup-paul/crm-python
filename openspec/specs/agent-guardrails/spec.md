# agent-guardrails Specification

## Purpose

Rules the development harness enforces automatically around the coding agent's own edits, so they hold even
when the agent forgets an instruction.

## Requirements

### Requirement: Edited backend Python files are formatted
After the agent writes or edits a backend Python file, the harness SHALL format that file with the project's
formatter, using the project's configuration. Generated migrations and files outside the backend MUST be left
unchanged. The formatting step MUST NOT block or fail the agent's edit, even when the formatter cannot run.

#### Scenario: Badly formatted edit
- **WHEN** the agent saves a backend Python file that is not in the formatter's style
- **THEN** right after the edit the file is in the formatter's style, and its behaviour is unchanged

#### Scenario: File outside the backend
- **WHEN** the agent edits a Markdown file or a file outside `backend/`
- **THEN** the file is left exactly as the agent wrote it

#### Scenario: Migration file
- **WHEN** the agent edits a file in a `migrations/` folder
- **THEN** the file is left exactly as the agent wrote it

#### Scenario: Formatter unavailable
- **WHEN** the containers cannot run (Docker is stopped) or the file has a syntax error
- **THEN** the edit still succeeds, and the agent is told in one line that the file was not formatted
