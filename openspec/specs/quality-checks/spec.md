# quality-checks Specification

## Purpose

A fixed set of backend checks that every change must pass before it lands, each runnable with one command in
the development container, so a broken lint rule, format, type, system check, migration or test is caught the
same way every time.

## Requirements

### Requirement: Backend checks
The project SHALL provide seven backend checks, each run with one documented command in the development
container: lint, format check, type check, Django system check, missing-migration check, and the tests run with
`DJANGO_DEBUG=True` and again with `DJANGO_DEBUG=False`. Each MUST exit 0 on success and non-zero on failure,
naming the file (and line, where there is one) that caused it.

#### Scenario: Clean code passes every check
- **WHEN** the developer runs every backend check on the code of this change
- **THEN** each command exits with status 0

#### Scenario: Lint violation
- **WHEN** a backend file contains an unused import
- **THEN** the lint check exits non-zero and names the file and line

#### Scenario: Unformatted file
- **WHEN** a backend file is not in the formatter's style (for example single quotes or a wrongly wrapped line)
- **THEN** the format check exits non-zero and names the file

#### Scenario: Wrong return type
- **WHEN** a function annotated to return `str` returns an `int`
- **THEN** the type check exits non-zero and names the file and line

#### Scenario: System check error
- **WHEN** a model has a `ForeignKey` to a model that does not exist
- **THEN** the system check exits non-zero and prints the check id

#### Scenario: Missing migration
- **WHEN** a model field is changed without a migration
- **THEN** the missing-migration check exits non-zero

#### Scenario: Test fails only with the production setting
- **WHEN** a test passes with `DJANGO_DEBUG=True` but fails with `DJANGO_DEBUG=False`
- **THEN** the test run with `DJANGO_DEBUG=False` exits non-zero

### Requirement: Application code is annotated
Every function in the application code SHALL carry type annotations, and the type check MUST fail when one does
not. Test code is type-checked but MUST NOT need annotations.

#### Scenario: Missing annotations
- **WHEN** an application function has no type annotations
- **THEN** the type check exits non-zero and names the file and line

#### Scenario: Missing annotations in a test are allowed
- **WHEN** a test function has no type annotations
- **THEN** the type check still exits with status 0

### Requirement: Generated migrations are exempt from lint and format
The lint and format checks SHALL skip generated migration files, also when a migration file is named on the
command line. Every other Python file in the backend MUST be checked.

#### Scenario: Migration with a violation
- **WHEN** a migration file contains an unused import or single quotes
- **THEN** the lint and format checks still exit with status 0, also when that file is passed to them by name

#### Scenario: Same violation outside migrations
- **WHEN** the same unused import is in a non-migration file
- **THEN** the lint check exits non-zero

### Requirement: Frontend checks
The project SHALL provide four frontend checks, each run with one documented command in the frontend container:
type check (strict TypeScript, no emit), lint (type-aware rules, explicit `any` forbidden), format check, and the
unit tests. Each MUST exit 0 on success and non-zero on failure, naming the file (and line, where there is one).

#### Scenario: Clean frontend passes every check
- **WHEN** the developer runs the four frontend checks on the code of this change
- **THEN** each command exits with status 0

#### Scenario: Type error
- **WHEN** a frontend file assigns a `number` to a variable typed `string`, or reads a property that may be `undefined` without checking it
- **THEN** the type check exits non-zero and names the file and line

#### Scenario: Explicit any
- **WHEN** a frontend file declares a value with the type `any`
- **THEN** the lint check exits non-zero and names the file and line

#### Scenario: Unformatted file
- **WHEN** a frontend file is not in the formatter's style
- **THEN** the format check exits non-zero and names the file

#### Scenario: Failing test
- **WHEN** a frontend unit test fails
- **THEN** the test command exits non-zero and names the failing test
