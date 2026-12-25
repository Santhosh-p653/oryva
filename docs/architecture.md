# Architecture

> Draft. Owns diagrams, module boundaries, metric definitions and security rules. `high-level-design.md` and `low-level-design.md` link here and do not repeat them.

## System overview

```mermaid
graph TD
    FE[Frontend] --> API[Backend API]
    API --> RE[reading_engine]
    API --> CE[comprehension_engine]
    API --> CT[cognitive_training]
    API --> AN[analytics]
    API --> PE[personalization]
    CE --> AI[ai/sarvam]
    PE --> AI
    AI --> SARVAM[(Sarvam API)]
    CFG[config.py] --> AI
    ENV[.env / OS env] --> CFG
```

## Module dependency map

```mermaid
graph LR
    reading_engine --> analytics
    comprehension_engine --> analytics
    cognitive_training --> analytics
    analytics --> personalization
    comprehension_engine --> ai
    personalization --> ai
```

## AI call flow

```mermaid
sequenceDiagram
    participant M as Module
    participant S as ai/sarvam
    participant C as config.py
    participant X as Sarvam API
    M->>S: request
    S->>C: get key (reveal)
    S->>X: call with timeout
    X-->>S: response or error
    S->>S: retry, validate
    S-->>M: validated result or error
```

## Module boundaries

- Only `ai/sarvam/` calls Sarvam. Other modules call it through its interface.
- Only `config.py` reads `SARVAM_API_KEY`.
- Modules do not import each other's internals; shared data goes through `analytics` and the schema.
- The frontend never receives the key.

## Metric definitions

- **WPM** = words read / reading time in minutes. Word counting rules per language are in ADR-002 (planned).
- **MCQ accuracy** = correct answers / questions answered.
- **Effective WPM** = WPM x MCQ accuracy. (TODO: confirm formula against the brief.)
- **Baseline calibration**: the reader's baseline WPM and accuracy per language, taken from initial calibration passages and stored per language.
- **Controlled comparison**: compare only passages of similar length, difficulty and language, and the same `kind` of attempt.

## Security and privacy

- `.env` is git-ignored; only `.env.example` is tracked.
- The key is wrapped so `repr`, `str` and formatting give `***`; `.reveal()` is for the Sarvam client only.
- A logging filter redacts the key.
- Reading text and results are personal data. Send Sarvam only what the feature needs. (TODO: retention policy.)
- Sarvam calls use timeouts, retries and response validation.
