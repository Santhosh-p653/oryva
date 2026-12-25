# Low-Level Design

> Draft.
> Scope: interfaces, signatures, algorithms and edge cases.
> Not here: definitions of metrics and security rules (`architecture.md`), component flow (`high-level-design.md`).

## Implemented interface: `backend/app/config.py`

```python
ENV_VAR_NAME = "SARVAM_API_KEY"
PLACEHOLDER_VALUE = "your_sarvam_api_key_here"

class AINotConfiguredError(RuntimeError): ...

class SecretStr:
    def reveal(self) -> str: ...      # repr/str/format return "***"

@dataclass(frozen=True)
class Settings:
    sarvam_api_key: SecretStr | None
    ai_configured: bool               # property
    def require_sarvam_api_key(self) -> SecretStr: ...

def project_root() -> Path: ...
def normalize_key(raw: str | None) -> str | None: ...
def load_settings(env_file: Path | None = None) -> Settings: ...
def get_settings() -> Settings: ...
def install_log_redaction(secret: str | None = None) -> None: ...
```

Algorithm: `load_dotenv(root/.env, override=False)`, read `os.environ`, `normalize_key`, wrap in `SecretStr`. Missing, empty, whitespace or placeholder gives `None`. Full pseudocode is in the spec `design.md`.

## Implemented interface: `backend/app/text_metrics.py` (ADR-002)

```python
def normalize(text: str) -> str: ...            # NFC, zero-width characters removed
def words(text: str) -> list[str]: ...           # whitespace tokens with a letter, mark or number
def word_count(text: str) -> int: ...
def tamil_letter_count(text: str) -> int: ...    # one per Tamil base letter (category Lo)
def words_per_minute(words_read: int, active_ms: int) -> float: ...  # raises ValueError if active_ms <= 0
```

## Implemented interface: `backend/app/quiz.py` (ADR-005)

```python
CALIBRATION_PASSAGES = 3

@dataclass(frozen=True)
class QuestionKey: id: str; answer_index: int; option_count: int
@dataclass(frozen=True)
class Review: question_id: str; chosen_index: int; answer_index: int  # .correct property
@dataclass(frozen=True)
class CalibrationResult: passage_id: str; wpm: float; accuracy: float; effective_wpm: float; at: datetime
@dataclass(frozen=True)
class BaselineValues: wpm: float; accuracy: float; effective_wpm: float; passages_used: int

class AnswerError(ValueError): ...

def score(questions: Sequence[QuestionKey], answers: dict[str, int]) -> list[Review]: ...
def accuracy(reviews: Sequence[Review]) -> float: ...
def effective_wpm(wpm: float, acc: float) -> float: ...                 # round(wpm * acc, 1)
def latest_per_passage(results) -> list[CalibrationResult]: ...        # newest first
def compute_baseline(results) -> BaselineValues | None: ...            # None until 3 passages
def change_percent(value: float, baseline: float) -> float | None: ...
```

## Edge cases (settled)

- Active time below 1 s or above 4 h, or longer than the time since the session started (plus 2 s tolerance): rejected with 422.
- `words_per_minute` with `active_ms <= 0`: raises; the API never reaches it because of the check above.
- Quiz with missing, extra or out-of-range answers, or no questions: rejected with 422 (`AnswerError`). Nothing is saved.
- Quiz before the reading is finished, or a second quiz for the same session: 409. The database also enforces one quiz per session and kind.
- Very short passages: the content check requires at least 50 words.
- Baseline: needs 3 different passages per language; the newest result per passage counts, and the 3 most recently calibrated passages are used.
- Calibration in RSVP mode: rejected, because the reader sets the pace.
