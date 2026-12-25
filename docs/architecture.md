# Architecture

> Draft. Owns diagrams, module boundaries, metric definitions and security rules. `high-level-design.md` and `low-level-design.md` link here and do not repeat them.

## System overview

Legend: indigo = frontend, teal = backend, dark teal = data store, dashed = planned or external, amber = secrets.

The module boxes are the target design. As built (Phases 2 and 3), reading and comprehension live in `text_metrics.py` and `quiz.py` with routes in `main.py`; `cognitive_training`, `analytics` and `personalization` are not built yet. See [high-level-design.md](high-level-design.md).

```mermaid
%%{init: {'theme':'base','themeVariables':{'lineColor':'#475569','fontFamily':'Inter, sans-serif','clusterBkg':'#F8FAFC','clusterBorder':'#E2E8F0'}}}%%
flowchart TD
    FE[▲ Next.js frontend]:::fe --> API[⚡ FastAPI backend API]:::be
    subgraph MODULES [Backend modules]
        RE[📄 reading_engine]:::mod
        CE[❓ comprehension_engine]:::mod
        CT[🧩 cognitive_training]:::mod
        AN[📈 analytics]:::mod
        PE[🎯 personalization]:::mod
    end
    API --> RE & CE & CT & AN & PE
    API --> DB[(🗄️ SQLite)]:::db
    CE --> AI[🤖 ai/sarvam]:::ai
    PE --> AI
    AI -.-> SARVAM[(☁️ Sarvam API)]:::ext
    ENV[🔑 .env / OS env]:::secret --> CFG[⚙️ config.py]:::secret
    CFG --> AI

    classDef fe fill:#EEF2FF,stroke:#4F46E5,color:#0F172A,stroke-width:2px
    classDef be fill:#4F46E5,stroke:#312E81,color:#FFFFFF,stroke-width:2px
    classDef mod fill:#F0FDFA,stroke:#0F766E,color:#0F172A,stroke-dasharray:4 3
    classDef db fill:#0F766E,stroke:#134E4A,color:#FFFFFF,stroke-width:2px
    classDef ai fill:#F0FDFA,stroke:#0F766E,color:#0F172A,stroke-width:2px,stroke-dasharray:4 3
    classDef ext fill:#FFFFFF,stroke:#475569,color:#0F172A,stroke-dasharray:4 3
    classDef secret fill:#FFFBEB,stroke:#B45309,color:#0F172A,stroke-width:2px
```

## Module dependency map

```mermaid
%%{init: {'theme':'base','themeVariables':{'lineColor':'#475569','fontFamily':'Inter, sans-serif'}}}%%
flowchart LR
    reading_engine[📄 reading_engine]:::mod --> analytics[📈 analytics]:::hub
    comprehension_engine[❓ comprehension_engine]:::mod --> analytics
    cognitive_training[🧩 cognitive_training]:::mod --> analytics
    analytics --> personalization[🎯 personalization]:::mod
    comprehension_engine --> ai[🤖 ai/sarvam]:::ai
    personalization --> ai

    classDef mod fill:#EEF2FF,stroke:#4F46E5,color:#0F172A,stroke-width:1.5px
    classDef hub fill:#4F46E5,stroke:#312E81,color:#FFFFFF,stroke-width:2px
    classDef ai fill:#0F766E,stroke:#134E4A,color:#FFFFFF,stroke-width:2px
```

## AI call flow

```mermaid
%%{init: {'theme':'base','themeVariables':{'actorBkg':'#EEF2FF','actorBorder':'#4F46E5','actorTextColor':'#0F172A','signalColor':'#475569','signalTextColor':'#0F172A','noteBkgColor':'#F0FDFA','noteBorderColor':'#0F766E','activationBkgColor':'#F0FDFA','activationBorderColor':'#0F766E','fontFamily':'Inter, sans-serif'}}}%%
sequenceDiagram
    autonumber
    participant M as 🧩 Module
    participant S as 🤖 ai/sarvam
    participant C as ⚙️ config.py
    participant X as ☁️ Sarvam API
    M->>+S: request
    S->>C: get key (reveal)
    Note over S,C: Key never logged or returned
    S->>+X: call with timeout
    X-->>-S: response or error
    rect rgb(240, 253, 250)
        S->>S: retry with backoff, validate
    end
    S-->>-M: validated result or error
```

## Module boundaries

- Only `ai/sarvam/` calls Sarvam. Other modules call it through its interface. The chat client exists (see [ADR-001](adr/ADR-001-sarvam-integration.md)); no module uses it yet.
- Only `config.py` reads `SARVAM_API_KEY`.
- Modules do not import each other's internals; shared data goes through `analytics` and the schema.
- The frontend never receives the key.

## Metric definitions

Implemented in Phases 2 and 3. Full rules in [ADR-002](adr/ADR-002-word-counting-and-wpm.md) and [ADR-005](adr/ADR-005-effective-wpm-and-baseline.md).

- **WPM** = words read / active minutes (pauses excluded). Paragraph mode counts the whole passage and is labelled an estimate; RSVP counts words shown. Word counting rules per language: ADR-002.
- **MCQ accuracy** = correct answers / questions. Every question of the passage must be answered.
- **Effective WPM** = WPM × MCQ accuracy, rounded to 0.1. (Owner to confirm the formula against the brief; see ADR-005.)
- **Baseline calibration**: per user per language, from 3 different passages read in paragraph mode with a quiz. Median WPM and Effective WPM, mean accuracy.
- **Controlled comparison**: the change against the baseline is shown only for paragraph practice in the same language. Passage difficulty is not controlled yet (planned `passages.difficulty`).

## Security and privacy

- `.env` is git-ignored; only `.env.example` is tracked.
- The key is wrapped so `repr`, `str` and formatting give `***`; `.reveal()` is for the Sarvam client only.
- A logging filter redacts the key.
- Reading text and results are personal data. Send Sarvam only what the feature needs. (TODO: retention policy.)
- Sarvam calls use timeouts, retries and response validation.
