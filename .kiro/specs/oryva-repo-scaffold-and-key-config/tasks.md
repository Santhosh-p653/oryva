# Implementation Plan: Oryva Repo Scaffold and Key Configuration

- [ ] 1. Secure key configuration files
  - [ ] 1.1 Create `.gitignore` (`.env`, `.env.*`, `!.env.example`, basic Python and Node entries)
    - _Requirements: 3.1_
  - [ ] 1.2 Create `.env.example` with exactly `SARVAM_API_KEY=your_sarvam_api_key_here`
    - _Requirements: 3.2_
  - [ ] 1.3 Handle root `.env` without reading it: if 0 bytes, write `SARVAM_API_KEY=`; otherwise leave unchanged and report
    - _Requirements: 3.3, 3.5_
  - [ ] 1.4 Skip `git init` (repository exists); confirm with `git status`
    - _Requirements: 3.4_

- [ ] 2. Config loader
  - [ ] 2.1 Write `backend/app/config.py` (`SecretStr`, `Settings`, `normalize_key`, `load_settings`, `AINotConfiguredError`, `RedactingFilter`, `install_log_redaction`)
    - _Requirements: 4.1-4.6_
  - [ ] 2.2 Write `backend/tests/test_config.py` with the fake key `test-key-do-not-use`
    - Cover env loading, temp `.env`, precedence, missing/empty/whitespace/placeholder, no leak in repr/str/f-string/logs, error message
    - _Requirements: 5.2, 5.5_
  - [ ]* 2.3 Property tests for secret non-disclosure (only if the user approves `hypothesis`)
    - _Requirements: 4.4, 6.3_
  - [ ] 2.4 Write `scripts/check_env.py`
    - _Requirements: 5.3_
  - [ ] 2.5 Run `python -m pytest` in `backend/` and `python scripts/check_env.py`; record real output
    - _Requirements: 5.2, 5.3_

- [ ] 3. Documentation
  - [ ] 3.1 Write `AGENTS.md` (15 rules) and root `context.md`
    - _Requirements: 2.1, 2.2_
  - [ ] 3.2 Write `docs/idea.md` and `docs/problem.md`
    - _Requirements: 2.3, 2.4_
  - [ ] 3.3 Write `docs/implementation-plan.md` as a marked placeholder
    - _Requirements: 2.7_
  - [ ] 3.4 Write `docs/architecture.md` and `docs/schema.md` with mermaid diagrams
    - _Requirements: 2.5, 2.6_

- [ ] 4. Folder `context.md` files
  - [ ] 4.1 Create `context.md` in every folder using the template; "Planned, not implemented. Phase N." for code-less folders
    - _Requirements: 1.1-1.6, 2.8_
  - [ ] 4.2 Confirm that each folder has exactly one `context.md`

- [ ] 5. Verification and report
  - [ ] 5.1 Run `git check-ignore -v .env`, `git ls-files`, and the grep for key-like strings in tracked files
    - _Requirements: 5.1, 5.4_
  - [ ] 5.2 Produce the final report (tree, real outputs, unverified items, limitations, request for plan v2) and stop: "Phase 0 awaits the user's approval."
    - _Requirements: 5.6, 6.1, 6.2_
