# Setup

Note: `backend/` code and tests are not created yet. Steps 5 and 6 work after the scaffold task is implemented.

1. Install Python 3.10+ and Git.
2. Create a virtual environment.
   - Windows: `python -m venv .venv` then `.venv\Scripts\Activate.ps1`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
3. Install dependencies: `pip install python-dotenv pytest`
4. Put your key in the root `.env`, after `SARVAM_API_KEY=`. Edit the file yourself. Never paste the key into chat, issues, commits or screenshots.
5. Run tests from `backend/`: `python -m pytest`
6. Check configuration from the repo root: `python scripts/check_env.py`. Expected output: `SARVAM_API_KEY: configured` or `SARVAM_API_KEY: missing`.

`.env` is git-ignored. Only `.env.example` is tracked.
