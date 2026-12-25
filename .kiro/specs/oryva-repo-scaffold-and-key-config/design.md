# Design Document: Oryva Repo Scaffold and Key Configuration

## Overview

This feature creates the Oryva repository skeleton (documentation, per-folder `context.md` files, agent rules) and a secure configuration layer for the single `SARVAM_API_KEY` variable. It writes no Phase 0 code: no Sarvam client, no network calls.

The key is read in exactly one place, `backend/app/config.py`. It is held in a wrapper that prints `***` everywhere except through an explicit `.reveal()`, and a logging filter redacts it. The app starts without the key; only AI features report "not configured".

Notation: Python (the brief specifies `python-dotenv`, pytest and `python scripts/check_env.py`).

### Scope tension (flagged)

Brief section 0 says "no verification script yet", while section 4 requires `scripts/check_env.py` and pytest tests. Resolution: `scripts/check_env.py` and the config tests are in scope because they verify the credentials task. They make no network calls. The Phase 0 verification script (Sarvam API check) stays out of scope.

### Open items

1. `docs/implementation-plan.md` must reproduce the approved plan v2, which is not available in this session. The file is created as a clearly marked placeholder, and the user is asked to supply the text.
2. `.env` already exists in the workspace. It must not be read, printed or overwritten (see "Env file handling").
3. ADR-002 (English/Tamil counting) does not exist yet. `AGENTS.md` rule 15 refers to it conditionally, and `docs/adr/context.md` marks it as planned.

#### Assumptions added for the ten-document request (user to confirm)

The user asked for ten documents drafted first: problem, idea, architecture, low-level design, high-level design, context, readme, setup, license, agent.

4. **Names.** Files use standard kebab-case names: `docs/problem.md`, `docs/idea.md`, `docs/architecture.md`, `docs/low-level-design.md`, `docs/high-level-design.md`, root `context.md`, `README.md`, `SETUP.md`, `LICENSE`, `AGENTS.md`. The user's spellings (`lowleveldesign.md`, `high level design.md`, `readme.md`, `agent.md`) are treated as informal variants of these names. Confirm or give different names.
5. **"agent.md" means the existing `AGENTS.md`** (rules for the coding agent). No separate `agent.md` is created. Confirm.
6. **`problem.md`, `idea.md`, `architecture.md`, root `context.md`** were already in the plan under `docs/` (and root). They are unchanged.
7. **New: `docs/high-level-design.md` and `docs/low-level-design.md`**, scoped as described in "Documentation set" below.
8. **New root files: `README.md`, `SETUP.md`, `LICENSE`.**
9. **License is Apache-2.0** (user's choice), using the standard unmodified text. The **copyright holder name is open**: the GitHub owner is `Santhosh-p653`, but the legal name is unconfirmed, so the implementer does not invent one. The `LICENSE` file keeps the unmodified Apache-2.0 text. The appendix boilerplate (`[yyyy] [name of copyright owner]`) stays as the template placeholder until the user supplies the name.
10. **The existing repo's remote and branch name are unverified.** See "Publishing".

## Architecture

```mermaid
graph TD
    ENVFILE[".env (root, git-ignored)"] -->|python-dotenv, override=False| CFG["backend/app/config.py"]
    OSENV["OS environment"] -->|takes precedence| CFG
    CFG -->|"Settings.sarvam_api_key: SecretStr or None"| SARVAM["backend/app/ai/sarvam (future)"]
    CFG -->|"is_configured"| CHECK["scripts/check_env.py"]
    CFG -->|install_redaction| LOG["logging handlers"]
    TESTS["backend/tests/test_config.py"] --> CFG
```

Repository layout (exactly as the brief; folders without code get only `context.md`):

```
oryva/
├── AGENTS.md  context.md  README.md  SETUP.md  LICENSE  .gitignore  .env  .env.example
├── docs/        context.md idea.md problem.md implementation-plan.md architecture.md
│   │            high-level-design.md low-level-design.md schema.md
│   └── adr/     context.md
├── backend/     context.md
│   ├── app/     context.md config.py
│   │   ├── modules/ context.md + reading_engine, comprehension_engine,
│   │   │            cognitive_training, analytics, personalization (each context.md)
│   │   └── ai/      context.md, sarvam/context.md
│   └── tests/   test_config.py   (see note)
├── frontend/    context.md, src/context.md
├── eval/        context.md
├── content/curated/context.md
└── scripts/     context.md, check_env.py
```

Note on `backend/tests/`: the brief says "Do not create any other file in `backend/` except what this brief lists", and section 4 requires pytest tests without a location. Tests need a home, so `backend/tests/test_config.py` and its `backend/tests/context.md` are added and flagged as a necessary addition. Alternatives (root `tests/`) would add a folder not in the tree too; `backend/tests/` keeps tests next to the code. Pytest also needs `python-dotenv` and `pytest`; dependencies are listed in `backend/context.md` with reasons, and no `requirements.txt` is created unless approved (flagged). Test imports use `sys.path` set via a `conftest`-free approach: tests run from `backend/` with `python -m pytest`, so `app` is importable (requires `backend/app/__init__.py`; see Open decision below).

Open decision: `backend/app/__init__.py` and `backend/tests/__init__.py` are not in the brief's list. With `python -m pytest` run from `backend/`, the current directory is on `sys.path` and namespace packages work, so no `__init__.py` files are needed. The design uses namespace packages and creates none.

## Components and Interfaces

### Component 1: `backend/app/config.py`

**Purpose**: single reader of `SARVAM_API_KEY`; the only module that touches `os.environ` for it.

```python
ENV_VAR_NAME: str = "SARVAM_API_KEY"
PLACEHOLDER_VALUE: str = "your_sarvam_api_key_here"

class AINotConfiguredError(RuntimeError):
    """Raised when an AI feature is used without a key. Message names the variable, never a value."""

class SecretStr:
    def __init__(self, value: str) -> None: ...
    def reveal(self) -> str: ...          # only for the future Sarvam client
    def __repr__(self) -> str: ...        # "***"
    def __str__(self) -> str: ...         # "***"
    def __format__(self, spec: str) -> str: ...  # "***" (covers f-strings)
    def __eq__(self, other) -> bool: ...  # compares secrets without exposing them
    def __hash__(self) -> int: ...        # hash of a constant, not the value
    def __reduce__(self): ...             # blocks pickling the secret

@dataclass(frozen=True)
class Settings:
    sarvam_api_key: SecretStr | None
    @property
    def ai_configured(self) -> bool: ...
    def require_sarvam_api_key(self) -> SecretStr: ...   # raises AINotConfiguredError

def project_root() -> Path: ...                          # Path(__file__).resolve().parents[2]
def load_settings(env_file: Path | None = None) -> Settings: ...
def get_settings() -> Settings: ...                      # cached load_settings()
def normalize_key(raw: str | None) -> str | None: ...    # None for missing/empty/whitespace/placeholder
class RedactingFilter(logging.Filter): ...
def install_log_redaction(secret: str | None = None) -> None: ...
```

**Responsibilities**:
- Load the root `.env` with `load_dotenv(path, override=False)` so real environment variables win.
- Resolve the `.env` path from `__file__` (`backend/app/config.py` → root is `parents[2]`), never from the working directory.
- Treat missing, empty, whitespace-only and placeholder values as missing.
- Never raise at import or startup when the key is absent.
- Redact the key in log records (message and args).

### Component 2: `scripts/check_env.py`

**Purpose**: tells the user whether the key is configured, without revealing anything.

```python
def main() -> int:
    """Prints exactly 'SARVAM_API_KEY: configured' or 'SARVAM_API_KEY: missing'. Exit 0 either way."""
```

It adds `backend/` to `sys.path` (resolved from `__file__`), imports `app.config`, and prints only the status line. It never prints the value, its length, or any prefix.

### Component 3: Documentation set

`AGENTS.md`, root `context.md`, `README.md`, `SETUP.md`, `LICENSE`, and `docs/*.md` with the content specified in the brief plus the additions below. Every folder has one `context.md`. The root `context.md` folder map lists the new root files (`README.md`, `SETUP.md`, `LICENSE`) and the two new `docs/` files, and `docs/context.md` lists all `docs/*.md` files. New folder-level files stay covered by the rule: a folder's `context.md` must mention every file in that folder. Template:

```
# <folder name>
Purpose: ...
Contents: ...
Depends on: ...
Used by: ...
Rules: ...
Status: Not started / In progress (phase) / Done (phase).
Last updated: <date> and phase.
```

`backend/context.md` and `frontend/context.md` also describe the internal layout and test commands. `backend/app/ai/sarvam/context.md` states: only this folder talks to Sarvam; timeouts, retries and response validation are mandatory; the key is read only via `config.py`. Folders without code say "Planned, not implemented. Phase N."

#### The ten drafted documents

| # | Document | Path | Content |
|---|---|---|---|
| 1 | Problem | `docs/problem.md` | Who is affected and what fails today. |
| 2 | Idea | `docs/idea.md` | The product idea and why it addresses the problem. |
| 3 | Architecture | `docs/architecture.md` | Diagrams, module boundaries, metric definitions, security rules. |
| 4 | Low-level design | `docs/low-level-design.md` | Module interfaces, function signatures, algorithms for WPM, MCQ accuracy, Effective WPM and baseline calibration. |
| 5 | High-level design | `docs/high-level-design.md` | Product-level components, modules, data flow, AI call flow. |
| 6 | Context | `context.md` (root) | Project map, folder map, status, reading order. |
| 7 | Readme | `README.md` | Project summary, status, pointer to `docs/`. |
| 8 | Setup | `SETUP.md` | See below. |
| 9 | License | `LICENSE` | Apache-2.0, unmodified standard text. |
| 10 | Agent | `AGENTS.md` | Rules for the coding agent. |

**How the three design documents avoid duplication.** Each fact has one owning document; the others link to it.

| Topic | Owner | Other documents |
|---|---|---|
| Diagrams of system structure, module boundaries | `architecture.md` | HLD links to them, does not redraw |
| Metric definitions (what WPM, MCQ accuracy, Effective WPM, baseline mean in words) | `architecture.md` | LLD links to the definition and adds only the computation |
| Security rules (key handling, redaction, trust boundaries) | `architecture.md` | HLD and LLD link, never restate |
| Components, modules, data flow, AI call flow (what talks to what, in what order) | `high-level-design.md` | LLD links for context |
| Interfaces, signatures, algorithms, edge cases, formulas as code | `low-level-design.md` | HLD names the module only |

Each of the three opens with a "Scope and non-scope" paragraph naming what it leaves to the other two. A fact found in two places is a defect to fix by deleting one copy and adding a link. This is checked in review (see Testing Strategy).

**`SETUP.md` content:**
1. Prerequisites: Python 3.10+, Git.
2. Create and activate a virtual environment (Windows and macOS/Linux commands).
3. Install `python-dotenv` and `pytest` with `pip`.
4. Fill in `.env` locally: open the root `.env` in an editor and put the key after `SARVAM_API_KEY=`. Do not paste the key into chat, issues, commits or screenshots.
5. Run `python -m pytest` from `backend/`.
6. Run `python scripts/check_env.py` from the repo root; expected output is `SARVAM_API_KEY: configured` or `SARVAM_API_KEY: missing`.
7. No key is ever committed: `.env` is git-ignored; only `.env.example` is tracked.

**`README.md` content:** project summary (taken from `docs/idea.md`, not rewritten), current status (Phase 0 scaffold, no features), and a pointer to `docs/` and `SETUP.md`. It does not repeat the design.

**`LICENSE` content:** the standard Apache License 2.0 text, unmodified. The implementer fetches it from the official source (apache.org) and does not retype or edit it. The copyright holder is an open item (see Open items 9). `README.md` states the license by name only.

### Env file handling

| File | Content | Rule |
|---|---|---|
| `.env.example` | exactly `SARVAM_API_KEY=your_sarvam_api_key_here` | committed |
| `.env` | exactly `SARVAM_API_KEY=` | git-ignored; user fills it in |
| `.gitignore` | `.env`, `.env.*`, `!.env.example`, plus basic Python and Node entries | nothing else |

`.env` already exists. The implementer must not read it. To satisfy "contents exactly `SARVAM_API_KEY=`" without risking a user's value, the implementer checks only whether the file is non-empty by size (`list_directory` shows size) and, if it is non-empty, leaves it untouched and reports that. If it is empty (0 bytes), it writes `SARVAM_API_KEY=`. The repository `.git` already exists, so `git init` is skipped.

## Data Models

```python
Settings(sarvam_api_key: SecretStr | None)
SecretStr(_value: str)    # private, never in repr/str/format/pickle
```

**Validation rules**:
- `normalize_key(raw)`: strip whitespace (also surrounding quotes are NOT stripped; `python-dotenv` already handles quoting). Return `None` if the result is empty or equals `PLACEHOLDER_VALUE`.
- A `SecretStr` is never constructed from a value that `normalize_key` rejects.

## Algorithmic Pseudocode

### load_settings

```pascal
ALGORITHM load_settings(env_file)
INPUT: env_file: Path or null
OUTPUT: Settings

BEGIN
  path ← env_file IF env_file ≠ null ELSE project_root() / ".env"
  IF path.is_file() THEN
    load_dotenv(path, override = false)      // OS env keeps precedence
  END IF
  raw ← os.environ.get("SARVAM_API_KEY")
  key ← normalize_key(raw)
  IF key = null THEN
    RETURN Settings(sarvam_api_key = null)
  END IF
  RETURN Settings(sarvam_api_key = SecretStr(key))
END
```

**Preconditions:** none (a missing file or variable is a valid state).
**Postconditions:**
- Never raises for absent, empty, whitespace or placeholder keys.
- `result.sarvam_api_key ≠ null` iff the effective value is non-blank and not the placeholder.
- An existing OS variable is never overwritten by the file.

**Test-isolation note:** `load_dotenv` mutates `os.environ`. Tests use `monkeypatch` to set or delete the variable and then restore it, and a helper that parses the file with `dotenv_values` is not used because the brief requires the precedence behavior of `load_dotenv`. Tests call `monkeypatch.delenv("SARVAM_API_KEY", raising=False)` before loading a temp file, and register `monkeypatch.setenv` afterward so the value loaded by `load_dotenv` is cleaned up (setting then deleting through monkeypatch guarantees restore).

### require_sarvam_api_key

```pascal
ALGORITHM require_sarvam_api_key(settings)
BEGIN
  IF settings.sarvam_api_key = null THEN
    RAISE AINotConfiguredError("SARVAM_API_KEY is not configured. Set it in the root .env file or the environment.")
  END IF
  RETURN settings.sarvam_api_key
END
```

**Postcondition:** the error message contains `SARVAM_API_KEY` and never any key value.

### RedactingFilter

```pascal
ALGORITHM filter(record)
BEGIN
  secret ← current secret value (from get_settings() or explicit)
  IF secret = null THEN RETURN true END IF
  msg ← record.getMessage()
  IF secret IN msg THEN
    record.msg ← msg.replace(secret, "***")
    record.args ← null
  END IF
  FOR each string value v IN record.args (before formatting) DO ... END FOR
  RETURN true
END
```

Implementation detail: call `record.getMessage()` once, replace the secret, set `record.msg` to the redacted text and `record.args = None`. This covers message text and `%`-style args. Exception text (`exc_info`) is handled by also redacting `record.exc_text` after formatting is not possible in a filter, so the design installs the filter on handlers (`install_log_redaction` attaches it to every root handler and to the root logger) and documents that a handler-level `Formatter` wrapper is out of scope for this task. This is a stated limitation.

**Loop invariant (arg scan):** every argument visited so far has had the secret replaced.

## Example Usage

```python
from app.config import get_settings, AINotConfiguredError

settings = get_settings()
print(settings.sarvam_api_key)            # "***" or None
print(f"{settings.sarvam_api_key}")       # "***"

try:
    key = settings.require_sarvam_api_key()
    headers = {"api-subscription-key": key.reveal()}   # future Sarvam client only
except AINotConfiguredError as e:
    print(e)                               # names SARVAM_API_KEY, no value
```

```text
$ python scripts/check_env.py
SARVAM_API_KEY: missing
```

## Correctness Properties

1. For all strings `s`: `repr(SecretStr(s))`, `str(SecretStr(s))` and `f"{SecretStr(s)}"` equal `"***"` and contain `s` only when `s` is a substring of `"***"`. Tests use `test-key-do-not-use`.
2. For all `s` in {`None`, `""`, whitespace-only, `PLACEHOLDER_VALUE`}: `normalize_key(s) is None`.
3. If the OS variable is set to a valid value `a` and the file holds `b`, the loaded key reveals `a`.
4. If only the file holds a valid value `b`, the loaded key reveals `b`.
5. `load_settings` never raises for any combination of file presence and variable state.
6. For any log call whose message or args contain the secret, the emitted output does not contain the secret.
7. `AINotConfiguredError` text contains `SARVAM_API_KEY` and never contains a key value.
8. `check_env.py` stdout is exactly one of the two permitted lines.
9. `.env` is ignored by git and `.env.example` is tracked.
10. Every folder in the layout contains exactly one `context.md`, and that file mentions every file in its folder (including `README.md`, `SETUP.md`, `LICENSE`, `high-level-design.md`, `low-level-design.md`).
11. `LICENSE` is the unmodified Apache-2.0 text.
12. `git status` and `git ls-files` never show `.env` as staged or tracked.
13. No metric definition, security rule or diagram appears in more than one of `architecture.md`, `high-level-design.md` and `low-level-design.md`.

## Error Handling

- **Key missing/blank/placeholder**: `Settings.sarvam_api_key is None`; app starts; `require_sarvam_api_key()` raises `AINotConfiguredError`. Recovery: the user fills in `.env`.
- **`.env` missing**: treated as no file; no error.
- **`.env` malformed**: `python-dotenv` ignores bad lines; the key is treated as missing.
- **`python-dotenv` not installed**: import error with a message naming the dependency (listed in `backend/context.md`).
- **Secret in a log record**: redacted by `RedactingFilter`.

## Testing Strategy

### Unit tests (`backend/tests/test_config.py`, pytest, fake key `test-key-do-not-use`)
- load from environment; load from a temporary `.env` (`tmp_path`); environment precedence over file
- missing, empty, whitespace and placeholder handling
- no key in `repr`, `str`, f-strings, `%` formatting, or captured log output (`caplog`)
- `AINotConfiguredError` message names the variable and not a value
- `reveal()` returns the value; pickling raises

### Property-based tests
Optional. Library if approved: `hypothesis`. This adds a dependency, so the default is parametrized pytest cases, with `hypothesis` deferred until the user approves it (AGENTS.md rule 5).

### Verification commands (no network)
- `git check-ignore -v .env` shows the rule
- `git ls-files` does not list `.env` and lists `.env.example`
- `python -m pytest` in `backend/`
- `python scripts/check_env.py`
- every ten-document path exists; every `context.md` lists the files in its folder
- `LICENSE` first lines read "Apache License, Version 2.0" and match the official text
- manual review of `architecture.md`, `high-level-design.md`, `low-level-design.md` for duplicated definitions, diagrams and security rules
- grep of tracked files for key-like strings finds nothing (searched with a pattern for long token-like values and `SARVAM_API_KEY=\S`, excluding the placeholder and test fake)

Anything that cannot be verified (for example, a real key in the user's `.env`) is reported as unverified.

## Security Considerations

- The key is never requested, printed, stored in the repo, or placed in tests (only the fake `test-key-do-not-use`).
- `SecretStr` blocks accidental exposure through `repr`, `str`, `format`, and pickling. It cannot stop deliberate `reveal()` calls; the rule is "future Sarvam client only".
- Only `config.py` reads the variable; frontend code never receives it.
- Redaction limitation: exception tracebacks formatted by handlers are not covered.
- The user should revoke and regenerate any key that was shared in chat.

## Publishing

Target: https://github.com/Santhosh-p653/oryva. The agent cannot push. The existing repo's remote and branch name are unverified; the implementer checks with `git remote -v` and `git branch --show-current` and reports the result.

Rules:
- The implementer prepares a commit only after the user approves the drafted files.
- Pushing is never done without explicit user confirmation, and `.env` is never staged.
- Staging uses named paths only, never `git add .` or `git add -A`.

Commands the implementer gives the user to run (replace `<branch>` with the verified branch name):

```text
git remote -v
git remote add origin https://github.com/Santhosh-p653/oryva.git    # only if no remote exists
git add AGENTS.md context.md README.md SETUP.md LICENSE .gitignore .env.example docs backend frontend eval content scripts
git status                                                           # confirm .env is NOT listed under "Changes to be committed"
git commit -m "Scaffold repo docs and key configuration"
git push -u origin <branch>
```

If `git status` shows `.env` staged, stop and run `git restore --staged .env` before committing.

## Dependencies

- `python-dotenv` (load root `.env`)
- `pytest` (tests)
- Python 3.10+ (union type syntax); the implementer confirms the installed version before writing code.
- Git (already initialized)
