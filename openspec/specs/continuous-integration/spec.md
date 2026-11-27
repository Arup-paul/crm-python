# continuous-integration Specification

## Purpose

Run the project's backend checks automatically on every push and pull request, in a clean environment with no
real secrets, so a commit that breaks any check is visibly marked as failed before anyone relies on it.

## Requirements

### Requirement: Backend checks run on every push and pull request
The repository SHALL run the backend checks automatically for every push to any branch and for every pull request
into `main`, and SHALL mark the commit as passed or failed. The checks MUST be exactly the backend checks of the
`quality-checks` capability, in the order `CLAUDE.md` lists them. A failure MUST show which check failed.

#### Scenario: A clean push passes
- **WHEN** a commit on which every backend check passes is pushed to any branch
- **THEN** the checks run without anyone starting them, and the commit is marked as passed

#### Scenario: A pull request is checked
- **WHEN** a pull request into `main` is opened
- **THEN** the checks run on its latest commit, and the result is shown on the pull request

#### Scenario: A failing check fails the commit
- **WHEN** a pushed commit has a test that passes with `DJANGO_DEBUG=True` but fails with `DJANGO_DEBUG=False`
- **THEN** the commit is marked as failed, the run shows the `DJANGO_DEBUG=False` test check as the one that failed, and the checks before it as passed

### Requirement: A clean, matching environment
The checks SHALL run against a fresh PostgreSQL 17 and a fresh Redis 7, with the same Python minor version as the
development image. They MUST NOT depend on any developer's database, cache or `.env`.

#### Scenario: Fresh services
- **WHEN** the checks run
- **THEN** the tests use a database and a cache created for that run only, and the run passes without any `.env` file

#### Scenario: Python version drift
- **WHEN** the development image's Python minor version and the CI Python version differ
- **THEN** a reviewer can see it, because each file names the other next to its version

### Requirement: No real secrets, read-only access
The checks SHALL configure Django, PostgreSQL and Redis with throwaway values written in the workflow file, MUST NOT
read repository secrets, and MUST run with a token that can only read the repository contents. Every third-party
action MUST be pinned to a full commit SHA.

#### Scenario: Throwaway configuration
- **WHEN** the workflow file is read
- **THEN** every setting the checks need is a fixed, non-secret value in that file, and no `secrets.` reference appears

#### Scenario: No write access
- **WHEN** the workflow file is read
- **THEN** it grants only `contents: read`, so a step cannot push to the repository or change it through the API

#### Scenario: An action moved to new code
- **WHEN** the owner of an action moves its version tag to different code
- **THEN** our checks keep running the code they were pinned to, because each action is referenced by a 40-character commit SHA
