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

## Planned algorithms (signatures only, formulas defined in `architecture.md`)

```python
def words_per_minute(word_count: int, seconds: float) -> float: ...
def mcq_accuracy(correct: int, answered: int) -> float: ...
def effective_wpm(wpm: float, accuracy: float) -> float: ...
def calibrate_baseline(attempts: list[Attempt], language: str) -> Baseline: ...
```

Edge cases to settle before coding:
- `seconds <= 0` or `answered == 0`: raise or return None (TODO: decide).
- Very short passages: reject for baseline use.
- Tamil word counting: depends on ADR-002.
- Baseline needs a minimum number of attempts per language (TODO: choose N).
