"""Prints whether SARVAM_API_KEY is configured. Never prints the value."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.config import ENV_VAR_NAME, load_settings  # noqa: E402


def main() -> int:
    configured = load_settings().ai_configured
    print(f"{ENV_VAR_NAME}: {'configured' if configured else 'missing'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
