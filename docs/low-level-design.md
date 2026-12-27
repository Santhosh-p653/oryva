# Low-Level Design

> Scope: key interfaces, signatures, API contracts, algorithms, and settled edge cases. Diagrams and security rules live in [architecture.md](architecture.md); component flows live in [high-level-design.md](high-level-design.md).

## `backend/app/config.py`

```python
ENV_VAR_NAME = "SARVAM_API_KEY"
PLACEHOLDER_VALUE = "your_sarvam_api_key_here"

class AINotConfiguredError(RuntimeError): ...
class SecretStr:
    def reveal(self) -> str: ...      # repr/str/format always return "***"

@dataclass(frozen=True)
class Settings:
    sarvam_api_key: SecretStr | None
    ai_configured: bool               # property
    def require_sarvam_api_key(self) -> SecretStr: ...

@dataclass(frozen=True)
class AppConfig:
    database_url: str
    allowed_origins: tuple[str, ...]
    cookie_secure: bool
    session_days: int
    ai_daily_budget_inr: float = 5.0
    audio_cache_dir: str = ""
    samvaad_org_id: str = ""          # SARVAM_ORG_ID
    samvaad_workspace_id: str = ""    # SARVAM_WORKSPACE_ID
    samvaad_app_id: str = ""          # SARVAM_APP_ID
    samvaad_configured: bool          # property
```

`load_settings()` and `load_app_config()` load root `.env` with `override=False` (real environment variables always win). Empty, whitespace, or placeholder keys normalize to `None`.

## `backend/app/text_metrics.py` ([ADR-002](adr/ADR-002-word-counting-and-wpm.md))

```python
def normalize(text: str) -> str: ...            # NFC, zero-width characters removed
def words(text: str) -> list[str]: ...           # whitespace tokens with a letter, mark or number
def word_count(text: str) -> int: ...
def tamil_letter_count(text: str) -> int: ...    # one per Tamil base letter (category Lo)
def words_per_minute(words_read: int, active_ms: int) -> float: ...
```

## `backend/app/quiz.py` ([ADR-005](adr/ADR-005-effective-wpm-and-baseline.md))

```python
CALIBRATION_PASSAGES = 3

def score(questions: Sequence[QuestionKey], answers: dict[str, int]) -> list[Review]: ...
def accuracy(reviews: Sequence[Review]) -> float: ...
def effective_wpm(wpm: float, acc: float) -> float: ...                 # round(wpm * acc, 1)
def latest_per_passage(results) -> list[CalibrationResult]: ...        # newest first
def compute_baseline(results) -> BaselineValues | None: ...            # None until 3 passages
def change_percent(value: float, baseline: float) -> float | None: ...
```

## `v3.0` Sarvam clients (`backend/app/ai/sarvam/`)

### `doc_ai_client.py`
```python
DOC_AI_MODEL = "doc-ai-parse"
MIN_POLL_SECONDS = 5.0
DEFAULT_JOB_TIMEOUT_SECONDS = 90.0

@dataclass(frozen=True)
class ParsedDocument:
    job_id: str; text: str; language_code: str; pages: int; cost_inr: float

class SarvamDocAIClient:
    def parse_file(
        self, path: Path, *, language: str,
        content_type: str = "application/pdf", job_timeout: float = 90.0,
    ) -> ParsedDocument: ...
```
- Uses `sdk.doc_ai.parse`, polls `get_status` every ≥5 s until terminal status, fetches `get_results(job_id, format="md")`.
- Sorts `pages` by `page_num` and `blocks` by `reading_order`, NFC-normalizes text, emits `UsageEvent("doc_ai", ..., pages, "pages", ...)`.

### `transliterate_client.py`
```python
TRANSLITERATE_MODEL = "transliterate"
MAX_CHARS = 1000

@dataclass(frozen=True)
class Transliteration:
    text: str; source_code: str; target_code: str
    characters: int; cost_inr: float; request_id: str | None

class SarvamTransliterateClient:
    def transliterate(self, text: str, *, source: str, target: str) -> Transliteration: ...
```
- Uses `sdk.text.transliterate(...)` with `api_code("transliterate", ...)` (Odia is `od-IN`). Rejects empty input, >1,000 chars, or identical source/target.

### `samvaad_client.py`
```python
SAMVAAD_BASE_URL = "https://apps.sarvam.ai/api/app-runtime/"
ALLOWED_INTERACTION_TYPES = frozenset({"call", "chat"})

@dataclass(frozen=True)
class SamvaadSession:
    url: str; reference_id: str

class SamvaadClient:
    def get_signed_url(
        self, *, org_id: str, workspace_id: str, app_id: str,
        interaction_type: str = "call", version: int | None = None,
    ) -> SamvaadSession: ...
```
- Calls upstream `GET .../orgs/{org_id}/workspaces/{workspace_id}/apps/{app_id}/url` with `X-API-Key` header via `httpx`.
- Rejects any response whose `url` does not start with `wss://` or lacks a non-empty `reference_id`. Never logs keys or signed URLs.

## `v3.0` API contracts (`backend/app/ai_features.py`)

| Method & path | Input | Output | Errors |
|---|---|---|---|
| `POST /api/tools/doc-parse?language=<code>` | Raw body (`application/pdf`, `image/png`, `image/jpeg`, `image/tiff`), ≤5 MB | `{ text, language, language_code, pages, cost_inr, truncated_for_transliterate }` | 401, 413, 415, 422, 429, 502, 503 |
| `POST /api/tools/transliterate` | `{ text, source_language, target_language }` (≤1,000 chars) | `{ text, source_language, target_language, source_code, target_code, characters, cost_inr }` | 401, 422, 429, 502, 503 |
| `GET /api/sarvam/config` | Authenticated session cookie | `{ configured, org_id, workspace_id, app_id, user_identifier }` | 401 |
| `GET /api/sarvam/orgs/{org_id}/workspaces/{workspace_id}/apps/{app_id}/url` | Optional `interaction_type`, `version` | `{ url, reference_id }` | 401, 403 (allowlist mismatch), 422, 429, 502, 503 |

## Settled edge cases

- **Active time bounds:** below 1 s, above 4 h, or exceeding elapsed time (+2 s tolerance) → `422`.
- **Quiz integrity:** missing, extra, or out-of-range answers → `422`; before finish or duplicate quiz → `409`.
- **Calibration:** requires 3 distinct passages per language in paragraph mode; RSVP calibration is rejected.
- **Document AI temp files:** always deleted in a `finally` block regardless of parse success, timeout, or error.
- **Samvaad proxy security:** requesting any `(org_id, workspace_id, app_id)` other than the server's configured tuple returns `403 samvaad_app_forbidden`.
- **Browser audio security:** `SamvaadVoiceAssistant` checks `window.isSecureContext` (HTTPS or `localhost`) and handles `NotAllowedError`, `NotFoundError`, `NotReadableError`, auth, rate-limit, and server errors gracefully.
- **`@sarvam/voice-agents-sdk@0.0.42` packaging quirk:** its `peerDependencies` mistakenly lists `"node": ">=18.0.0"`, pulling `node@26` into `node_modules/.bin/node`. Both `.github/workflows/ci.yml` and `frontend/Dockerfile` remove `node_modules/node node_modules/.bin/node` so CI and Docker run on Node 22.
