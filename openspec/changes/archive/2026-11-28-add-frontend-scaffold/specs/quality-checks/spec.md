# Spec Delta

## ADDED Requirements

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
