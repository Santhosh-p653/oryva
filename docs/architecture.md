# Architecture

> Owns system diagrams, module boundaries, metric definitions, and security rules. [high-level-design.md](high-level-design.md) and [low-level-design.md](low-level-design.md) link here instead of repeating these facts.

## System overview (v3.0)

Legend: indigo = frontend, dark indigo = FastAPI hub, teal = domain modules / AI layer, dark teal = database, dashed = external or planned, amber = secrets/config.

```mermaid
%%{init: {'theme':'base','themeVariables':{'lineColor':'#475569','fontFamily':'Inter, sans-serif','clusterBkg':'#F8FAFC','clusterBorder':'#E2E8F0'}}}%%
flowchart TD
    B([🌐 Browser]):::ext --> FE[▲ Next.js 15 frontend<br/>middleware, skeletons, next/dynamic]:::fe
    FE -- "/api/* (same-origin rewrite)" --> API[⚡ FastAPI: main.py]:::be

    subgraph CORE [Core backend]
        TM[📄 text_metrics.py]:::mod
        QZ[❓ quiz.py]:::mod
        OR[🗣️ oral_reading.py]:::mod
        AL[🧠 active_learning/]:::mod
        AF[🛠️ ai_features.py]:::mod
        LG[🌐 languages/]:::mod
        US[₹ ai_usage.py]:::mod
    end

    API --> TM & QZ & AL & AF
    AF --> OR & US
    AL --> LG & US
    AL --> SV[🤖 ai/sarvam/]:::ai
    AF --> SV
    US --> DB[(🗄️ SQLite<br/>SQLAlchemy + Alembic)]:::db
    API --> DB
    ENV[🔑 .env / OS env]:::secret --> CFG[⚙️ config.py<br/>only key reader]:::secret
    CFG --> SV
    SV -. "HTTPS / WSS signed URL" .-> SARVAM[(☁️ Sarvam AI APIs)]:::ext

    classDef fe fill:#EEF2FF,stroke:#4F46E5,color:#0F172A,stroke-width:2px
    classDef be fill:#4F46E5,stroke:#312E81,color:#FFFFFF,stroke-width:2px
    classDef mod fill:#F0FDFA,stroke:#0F766E,color:#0F172A,stroke-width:1.5px
    classDef db fill:#0F766E,stroke:#134E4A,color:#FFFFFF,stroke-width:2px
    classDef ai fill:#F0FDFA,stroke:#0F766E,color:#0F172A,stroke-width:2px
    classDef ext fill:#FFFFFF,stroke:#475569,color:#0F172A,stroke-dasharray:4 3
    classDef secret fill:#FFFBEB,stroke:#B45309,color:#0F172A,stroke-width:2px
```

## As-built Sarvam integration map (v3.0)

Every outbound Sarvam call lives exclusively inside `backend/app/ai/sarvam/` and reads `SARVAM_API_KEY` through `config.py`.

```mermaid
%%{init: {'theme':'base','themeVariables':{'lineColor':'#475569','fontFamily':'Inter, sans-serif'}}}%%
flowchart LR
    af[ai_features.py] --> tts[tts_client.py<br/>bulbul:v4-flash]
    af --> tr[translate_client.py<br/>mayura:v1]
    af --> tlit[transliterate_client.py<br/>/transliterate]
    af --> docai[doc_ai_client.py<br/>/doc-ai/v1/job/parse]
    af --> stt[stt_client.py<br/>saaras:v4 batch]
    af --> dub[dubbing_client.py<br/>content studio dubbing]
    af --> sam[samvaad_client.py<br/>signed-URL proxy]
    af --> gp[generation_pipeline.py]

    al[active_learning/] --> dict[dictate_client.py<br/>/v2/dictate]
    al --> eval[evaluation.py]
    al --> scr[screening.py]

    gp --> chat[client.py<br/>sarvam-105b + open-weight]
    eval --> chat
    gp --> prism[decisions_client.py<br/>sarvam-prism]
    scr --> prism

    cfg[config.py] --> tts & tr & tlit & docai & stt & dub & sam & dict & chat & prism
    tts & tr & tlit & docai & stt & dub & sam & dict & chat & prism -.-> X[(Sarvam AI)]
```

## CI/CD, video & Lightsail HTTPS pipeline (v7)

```mermaid
flowchart LR
    PR([PR / branch push]) --> FCI["fast-ci.yml<br/>(affected tests only)"]
    MAIN([master push]) --> DOC["docker.yml<br/>(full CI → GHCR backend + frontend)"]
    MANUAL([workflow_dispatch]) --> FULL["full-ci.yml → ci.yml<br/>(full backend + frontend suite)"]
    MANUAL --> VID["release-video.yml<br/>(~80s 1080p + Bulbul EN/TA)"]
    TAG([v* tag push]) --> SHOTS["screenshots.yml<br/>(10 PNGs → docs/screenshots/)"]
    DOC --> LS["AWS Lightsail (Mumbai)<br/>Caddy HTTPS · https://oryva.duckdns.org"]
```

Planned (not yet implemented under `backend/app/modules/`): `cognitive_training` / guided pace (Phase 6), `analytics` and `personalization` (Phase 7), and optional RAG/knowledge-base retrieval.

## Voice Agent (Samvaad) signed-URL flow (v3.0)

The browser uses the official `@sarvam/voice-agents-sdk/browser` (`ConversationAgent` + `BrowserAudioInterface`) with `apiKey: ""` and `baseUrl: "/api/sarvam/"`. `SARVAM_API_KEY` never leaves the FastAPI server.

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser (SamvaadVoiceAssistant)
    participant N as Next.js (/api rewrite)
    participant A as FastAPI (ai_features.py)
    participant S as samvaad_client.py
    participant X as Sarvam App Runtime

    B->>N: GET /api/sarvam/config
    N->>A: Forward with session cookie
    A-->>B: { configured, org_id, workspace_id, app_id, user_identifier }
    Note over B,A: No API key ever returned

    B->>N: GET /api/sarvam/orgs/{org}/workspaces/{ws}/apps/{app}/url?interaction_type=call
    N->>A: Forward with session cookie
    A->>A: Auth + strict ID allowlist + rate limit + budget check
    A->>S: get_signed_url(...)
    S->>X: GET /api/app-runtime/orgs/.../url (Header: X-API-Key)
    X-->>S: { url: "wss://...", reference_id }
    S-->>A: Validated SamvaadSession (logs usage only)
    A-->>B: { url, reference_id }
    B->>X: Connect WSS directly with single-use signed URL (16 kHz PCM)
```

## Voice and evaluation flow (Phase 5)

Voice processing and evaluation are separate requests: the transcribe route returns text only, and the activity route takes text only ([ADR-007](adr/ADR-007-active-learning-evaluation.md)).

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser
    participant A as active_learning/
    participant D as dictate_client.py
    participant E as evaluation.py
    participant X as Sarvam API

    B->>A: POST /transcribe (raw audio, <=30 s)
    A->>D: clip + passage language code
    D->>X: POST /v2/dictate (style none)
    X-->>D: text, transcript, degraded
    D-->>A: result (audio not stored)
    A-->>B: editable text for the reader
    B->>A: POST /activities (final text)
    A->>A: save attempt first
    A->>E: passage, references, reader text
    E->>X: POST /v2/chat/completions (sarvam-105b)
    X-->>E: JSON feedback
    E->>E: validate schema, check quotes, cap level, check language
    E-->>A: grounded feedback or error code
    A-->>B: saved attempt + feedback
```

## Module boundaries

- **Single key reader:** only `backend/app/config.py` reads `SARVAM_API_KEY` (and the non-secret Samvaad identifiers `SARVAM_ORG_ID`, `SARVAM_WORKSPACE_ID`, `SARVAM_APP_ID`).
- **Single Sarvam gateway:** only `backend/app/ai/sarvam/` makes outbound requests to Sarvam, sharing `call_with_retry`, error mapping, `family_limiter()`, and `UsageEvent` emission.
- **Metric isolation:** `active_learning`, `listening_sessions`, `oral_readings`, and `/api/tools/*` (Document AI, Transliterate, Samvaad) never mutate `quiz_attempts`, `baselines`, or silent-reading `wpm`.
- **Same-origin browser calls:** the frontend talks only to `/api/*` via Next.js rewrites (`next.config.mjs`, 120 s proxy timeout).
- **Advance page loading:** `middleware.ts` redirects unauthenticated app routes to `/login?next=`, `RequireAuth` renders skeletons, and heavy interactive components load via `next/dynamic`.
- **Passages stay untranslated:** source passages are never overwritten by machine translation ([ADR-006](adr/ADR-006-multilingual-generation.md), [ADR-007](adr/ADR-007-active-learning-evaluation.md)).

## Metric definitions

Full rules live in [ADR-002](adr/ADR-002-word-counting-and-wpm.md), [ADR-005](adr/ADR-005-effective-wpm-and-baseline.md), and [ADR-008](adr/ADR-008-sarvam-products.md).

- **WPM** = words read / active minutes (pauses and tab-hide excluded). Paragraph mode counts the whole passage (labelled an estimate); RSVP counts words shown.
- **MCQ accuracy** = correct answers / total questions (all passage questions required).
- **Effective WPM** = `round(WPM × MCQ accuracy, 1)`.
- **Baseline calibration:** per user, per language, from 3 distinct paragraph readings with quizzes (median WPM & Effective WPM, mean accuracy).
- **Controlled comparison:** shown only for paragraph practice in the same language.
- **Assisted readings:** any sentence/feedback translation marks the session `assisted`, excluding it from baselines and comparisons.
- **Oral WPM** = matched words / audio minutes from word-level Levenshtein alignment (`oral_reading.py`). Reported separately as a lower bound.

## Security and privacy

- `.env` is git-ignored; only `.env.example` is tracked. Zero Sarvam secrets are stored in GitHub Actions or baked into Docker images.
- `SARVAM_API_KEY` is wrapped in `SecretStr` (`repr`/`str`/`format` return `***`), redacted by a logging filter, and revealed only inside `backend/app/ai/sarvam/`.
- Browser code never holds `SARVAM_API_KEY`. The Samvaad proxy validates `(org_id, workspace_id, app_id)` strictly against server configuration to prevent SSRF or cross-app probing.
- State-changing requests enforce an `Origin` check; sessions use argon2 password hashes and `HttpOnly` `SameSite=Lax` cookies ([ADR-003](adr/ADR-003-sessions-and-csrf.md)).
- Uploaded audio clips (Dictate, oral reading) and documents (Document AI) are processed via temporary files and deleted in `finally` blocks—never persisted. Logs never contain user text, transcripts, audio, document bytes, keys, or signed WebSocket URLs.
- Every Sarvam call emits an `ai_usage` record and is gated by per-family rate limiters and the per-user daily budget (`ORYVA_AI_DAILY_BUDGET_INR`, default ₹5).
