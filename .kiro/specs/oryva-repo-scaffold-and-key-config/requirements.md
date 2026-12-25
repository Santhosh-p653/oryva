# Requirements Document

## Introduction

Derived from design.md. Creates the Oryva documentation and folder structure, and a secure configuration layer for `SARVAM_API_KEY`. No Phase 0 code, no network or API calls.

## Requirements

### Requirement 1: Repository structure

**User Story:** As a developer, I want a documented folder skeleton, so that each module has a clear home.

#### Acceptance Criteria
1. THE repo SHALL contain the folders and files listed in design.md, and no empty code files or stubs.
2. WHEN a folder holds no code, THE folder's `context.md` SHALL state "Planned, not implemented. Phase N."
3. THE repo SHALL contain exactly one `context.md` in every folder, using the template (Purpose, Contents, Depends on, Used by, Rules, Status, Last updated).
4. `backend/context.md` and `frontend/context.md` SHALL also describe the internal layout and how to run tests.
5. `backend/app/ai/sarvam/context.md` SHALL state that only that folder talks to Sarvam, that it uses timeouts, retries and validation, and that the key is read only through `config.py`.
6. THE only files created in `backend/` SHALL be those in the brief plus `backend/tests/` (test file and its `context.md`).

### Requirement 2: Agent rules and project documents

**User Story:** As the user, I want written rules and project docs, so that the coding agent stays within scope.

#### Acceptance Criteria
1. `AGENTS.md` SHALL contain the fifteen rules from the brief.
2. Root `context.md` SHALL contain a one-paragraph summary, a one-line-per-folder map, the current phase and status, and pointers to `AGENTS.md` and `docs/`.
3. `docs/idea.md` SHALL contain the vision, tagline, eight techniques with MVP marking, target users, product principles and the Sarvam requirement, taken from the user's brief.
4. `docs/problem.md` SHALL state the problem and the explicit non-goals.
5. `docs/architecture.md` SHALL contain mermaid diagrams (system overview, module dependency map, AI call flow), module boundaries, metric definitions (WPM, MCQ accuracy, Effective WPM, baseline calibration, controlled comparisons), and security and privacy rules.
6. `docs/schema.md` SHALL list the nine tables with fields, types and relations, a mermaid ER diagram, the `kind` field on `QuizAttempt`, per-language baseline storage, and the label "expected, subject to change per phase".
7. `docs/implementation-plan.md` SHALL be a clearly marked placeholder, because plan v2 is unavailable, and the final report SHALL ask the user to supply it. THE agent SHALL NOT invent plan content.
8. `docs/adr/context.md` SHALL note that ADR-002 (language counting) is planned.

### Requirement 3: Secure key configuration files

**User Story:** As the user, I want the API key kept out of git, so that it cannot leak.

#### Acceptance Criteria
1. THE `.gitignore` SHALL contain `.env`, `.env.*`, `!.env.example`, and basic Python and Node entries.
2. THE `.env.example` SHALL contain exactly `SARVAM_API_KEY=your_sarvam_api_key_here`.
3. THE root `.env` SHALL contain exactly `SARVAM_API_KEY=`, AND IF `.env` already has content, THEN THE agent SHALL leave it unchanged without reading or printing it.
4. THE agent SHALL run `git init` only if the folder is not already a repository.
5. THE agent SHALL NOT request, print, store or commit the API key.

### Requirement 4: Config loader

**User Story:** As a developer, I want one safe place that reads the key, so that the app starts without it and never exposes it.

#### Acceptance Criteria
1. `backend/app/config.py` SHALL load the root `.env` using a path derived from the file's location, via `python-dotenv`, then read `os.environ.get("SARVAM_API_KEY")`.
2. WHEN a real environment variable and the file both define the key, THE environment value SHALL win.
3. IF the value is missing, empty, whitespace-only or the placeholder, THEN THE loader SHALL treat the key as missing.
4. THE key SHALL be held in a wrapper whose `repr`, `str` and format output are `***`, with an explicit `.reveal()` method.
5. WHEN the key is missing, THE app SHALL still start, AND only AI features SHALL raise `AINotConfiguredError`, whose message names `SARVAM_API_KEY` and never a value.
6. A logging filter SHALL replace the key with `***` in log messages and arguments.

### Requirement 5: Verification

**User Story:** As the user, I want evidence that the setup is safe, so that I can trust it.

#### Acceptance Criteria
1. `git check-ignore -v .env` SHALL show the ignore rule; `git ls-files` SHALL omit `.env` and include `.env.example`.
2. pytest tests, using fake keys such as `test-key-do-not-use`, SHALL cover: environment loading, temporary `.env` loading, environment precedence, missing/empty/placeholder handling, no key in `repr`/`str`/f-strings/logs, and the `AINotConfiguredError` message.
3. `scripts/check_env.py` SHALL print only `SARVAM_API_KEY: configured` or `SARVAM_API_KEY: missing`.
4. A grep of tracked files for key-like strings SHALL find nothing.
5. THE tests and scripts SHALL make no network calls.
6. THE final report SHALL list the created tree, actual output of each command and the pytest results, anything unverified, and limitations, then stop with "Phase 0 awaits the user's approval."

### Requirement 6: Scope control

**User Story:** As the user, I want no work beyond this task.

#### Acceptance Criteria
1. THE agent SHALL NOT write a Sarvam client, Phase 0 verification script, or any API call.
2. `scripts/check_env.py` and the config tests SHALL be treated as in scope (flagged tension with the "no verification script yet" rule).
3. THE agent SHALL add no dependency beyond `python-dotenv` and `pytest` without a stated reason.
