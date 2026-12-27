# Architecture

> Draft. Owns diagrams, module boundaries, metric definitions and security rules. `high-level-design.md` and `low-level-design.md` link here and do not repeat them.

## System overview

Legend: indigo = frontend, teal = backend, dark teal = data store, dashed = planned or external, amber = secrets.

The module boxes are the target design. As built: reading and comprehension live in `text_metrics.py` and `quiz.py` with routes in `main.py` (Phases 2 and 3); the language registry is `languages/` (Phase 4); active learning is `active_learning/` with its own router (Phase 5); listening, translation, oral reading, AI-drafted questions and usage are in `ai_features.py`, `oral_reading.py` and `ai_usage.py` (ADR-008). `cognitive_training`, `analytics` and `personalization` are not built yet. See [high-level-design.md](high-level-design.md) and the [as-built module map](#as-built-module-map-phase-5).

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

## As-built module map (Phase 5)

Solid boxes exist. Arrows are imports. Only `ai/sarvam` reaches Sarvam; only `config.py` reads the key.

```mermaid
%%{init: {'theme':'base','themeVariables':{'lineColor':'#475569','fontFamily':'Inter, sans-serif'}}}%%
flowchart LR
    main[⚡ main.py routes]:::be --> tm[📄 text_metrics.py]:::mod
    main --> quiz[❓ quiz.py]:::mod
    main --> al[🧠 active_learning/ router, service, schemas]:::mod
    al --> eval[🤖 ai/sarvam/evaluation.py]:::ai
    al --> dict[🎙️ ai/sarvam/dictate_client.py]:::ai
    al --> langs[🌐 languages/ registry, validation, dictate codes]:::mod
    gen[🤖 ai/sarvam/question_generation.py]:::ai --> langs
    eval --> chat[🤖 ai/sarvam/client.py: chat + call_with_retry]:::ai
    gen --> chat
    dict --> chat
    chat --> cfg[⚙️ config.py]:::secret
    dict --> cfg
    chat -.-> CC[(☁️ /v2/chat/completions)]:::ext
    dict -.-> DD[(☁️ /v2/dictate)]:::ext

    classDef be fill:#4F46E5,stroke:#312E81,color:#FFFFFF,stroke-width:2px
    classDef mod fill:#EEF2FF,stroke:#4F46E5,color:#0F172A,stroke-width:1.5px
    classDef ai fill:#F0FDFA,stroke:#0F766E,color:#0F172A,stroke-width:2px
    classDef ext fill:#FFFFFF,stroke:#475569,color:#0F172A,stroke-dasharray:4 3
    classDef secret fill:#FFFBEB,stroke:#B45309,color:#0F172A,stroke-width:2px
```

## As-built additions (ADR-008)

```mermaid
flowchart LR
    main[main.py] --> af[ai_features.py]
    main --> al[active_learning/]
    af --> tts[tts_client.py: bulbul:v4-flash]
    af --> tr[translate_client.py: mayura:v1]
    af --> stt[stt_client.py: saaras:v4 batch]
    af --> orl[oral_reading.py: word alignment, oral WPM]
    af --> gp[generation_pipeline.py]
    gp --> chat[client.py: sarvam-105b, open-weight]
    gp --> prism[decisions_client.py: sarvam-prism]
    al --> scr[screening.py: Prism screen]
    scr --> prism
    af --> usage[ai_usage.py: ai_usage rows, daily budget]
    al --> usage
    tts & tr & stt & chat & prism -.-> X[(Sarvam API)]
```

Translation marks the reading session `assisted`, which keeps it out of baselines. Listening sessions and oral readings have their own tables and never feed silent-reading WPM, Effective WPM or baselines. Rules: [ADR-008](adr/ADR-008-sarvam-products.md).

`active_learning` reads `Passage`, `Question` and `ReadingSession` but never writes them, and never touches `quiz_attempts` or `baselines`. Frontend: `ActivityHub`, `VoiceInput` and `EvaluationView` under `/activities/[sessionId]`, linked from the quiz result.

## Voice and evaluation flow (Phase 5)

Voice processing and evaluation are separate requests. The transcribe route returns text only; the activity route takes text only. Rules: [ADR-007](adr/ADR-007-active-learning-evaluation.md).

```mermaid
%%{init: {'theme':'base','themeVariables':{'actorBkg':'#EEF2FF','actorBorder':'#4F46E5','actorTextColor':'#0F172A','signalColor':'#475569','signalTextColor':'#0F172A','noteBkgColor':'#F0FDFA','noteBorderColor':'#0F766E','fontFamily':'Inter, sans-serif'}}}%%
sequenceDiagram
    autonumber
    participant B as ▲ Browser
    participant A as ⚡ active_learning
    participant D as 🎙️ Dictate client
    participant E as 🤖 evaluation
    participant X as ☁️ Sarvam
    B->>A: POST /transcribe (raw audio, 30 s or less)
    A->>D: clip + language from the passage
    D->>X: /v2/dictate (style none)
    X-->>D: text, transcript, degraded
    D-->>A: result (audio not stored)
    A-->>B: text for the reader to check and edit
    B->>A: POST /activities (reader's final text)
    A->>A: save attempt first (original kept)
    A->>E: passage, references, reader text
    E->>X: /v2/chat/completions (sarvam-105b)
    X-->>E: JSON reply
    E->>E: validate, check quotes, cap level, check language
    E-->>A: grounded feedback or error code
    A-->>B: attempt with feedback, or saved + retry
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

- Only `ai/sarvam/` calls Sarvam. Other modules call it through its interface. The chat client ([ADR-001](adr/ADR-001-sarvam-integration.md)) and the Dictate client share one retry and limiter helper; `active_learning` uses both ([ADR-007](adr/ADR-007-active-learning-evaluation.md)).
- AI evaluation is separate from the reading engine, and voice processing is separate from evaluation.
- Passages are never translated (ADR-006, ADR-007).
- Only `config.py` reads `SARVAM_API_KEY`.
- Modules do not import each other's internals; shared data goes through `analytics` and the schema.
- The frontend never receives the key.

## Metric definitions

Implemented in Phases 2 and 3. Full rules in [ADR-002](adr/ADR-002-word-counting-and-wpm.md) and [ADR-005](adr/ADR-005-effective-wpm-and-baseline.md).

- **WPM** = words read / active minutes (pauses excluded). Paragraph mode counts the whole passage and is labelled an estimate; RSVP counts words shown. Word counting rules per language: ADR-002.
- **MCQ accuracy** = correct answers / questions. Every question of the passage must be answered.
- **Effective WPM** = WPM × MCQ accuracy, rounded to 0.1. Confirmed by the owner for v1.0 ([implementation-plan.md](implementation-plan.md#v10-tagged-2026-12-25-open-items-closed)).
- **Assisted readings** (any translation used) are excluded from baselines and from the baseline comparison.
- **Oral WPM** = matched words / audio minutes, from a word-level alignment of the Saaras transcript to the passage. Reported on its own (ADR-008).
- **Baseline calibration**: per user per language, from 3 different passages read in paragraph mode with a quiz. Median WPM and Effective WPM, mean accuracy.
- **Controlled comparison**: the change against the baseline is shown only for paragraph practice in the same language. Passage difficulty is not controlled yet (planned `passages.difficulty`).

## Security and privacy

- `.env` is git-ignored; only `.env.example` is tracked.
- The key is wrapped so `repr`, `str` and formatting give `***`; `.reveal()` is for the Sarvam client only.
- A logging filter redacts the key.
- Reading text and results are personal data. Send Sarvam only what the feature needs. (TODO: retention policy.)
- Audio clips go through our server to Dictate and are never stored. Activity answers and transcripts are stored per user; logs never hold them.
- Sarvam calls use timeouts, retries and response validation.
