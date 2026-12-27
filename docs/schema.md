# Schema

> Phase 1 to 5 and ADR-008 tables are implemented in `backend/app/models.py` and migrations `0001_initial` to `0007_support_language`. Language columns hold one of the 11 codes `en`, `hi`, `bn`, `ta`, `te`, `kn`, `ml`, `mr`, `gu`, `pa`, `or` (`frontend/src/lib/settings.ts`). Older diagrams below that say "en | ta" predate the 11-language change. Later tables are planned.

## Implemented (Phase 1 and 2)

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#EEF2FF','primaryBorderColor':'#4F46E5','primaryTextColor':'#0F172A','secondaryColor':'#F0FDFA','tertiaryColor':'#FFFFFF','lineColor':'#0F766E','fontFamily':'Inter, sans-serif'}}}%%
erDiagram
    users ||--|| user_settings : has
    users ||--o{ auth_sessions : has
    users ||--o{ reading_sessions : reads
    passages ||--o{ reading_sessions : "read in"
    passages {
        string id PK "slug, e.g. en-aesop-lion-and-mouse"
        string language "en | ta"
        string title
        text text "NFC, zero-width removed"
        int word_count "ADR-002, computed"
        int letter_count "Tamil only, cross-check"
        string source_title
        string source_author
        string source_url "archive.org"
        string license
        string review_status "reviewed | UNREVIEWED"
    }
    reading_sessions {
        string id PK "UUID"
        string user_id FK
        string passage_id FK
        string mode "paragraph | rsvp"
        datetime started_at
        datetime finished_at "null until finished"
        int active_ms "1 s to 4 h, pauses excluded"
        int words_read "whole passage, or RSVP words shown"
        float wpm "estimate in paragraph mode"
    }
    users {
        string id PK "UUID"
        string email UK "lower-case"
        string password_hash "argon2, never returned"
        datetime created_at
    }
    user_settings {
        string user_id PK, FK
        string language_preference "en | ta"
        string goal "general | study | work | research"
        string font_family "allow-list"
        int font_size "14-36"
        float line_height "1.2-2.4"
        float letter_spacing "-0.05-0.3 em"
        string orientation "auto | portrait | landscape"
        string theme "system | light | dark"
        string default_mode "paragraph | rsvp"
        int target_wpm "50-1500, user-set only"
        bool onboarding_completed
        datetime updated_at
    }
    auth_sessions {
        string token_hash PK "SHA-256 of cookie token"
        string user_id FK
        datetime created_at
        datetime expires_at
    }
```

Deleting a user cascades to settings, auth sessions, reading sessions, quiz attempts and baselines. Passages and questions are never deleted, because sessions refer to them.

## Implemented (Phase 3, migration `0003_quiz_baseline`)

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#EEF2FF','primaryBorderColor':'#4F46E5','primaryTextColor':'#0F172A','secondaryColor':'#F0FDFA','tertiaryColor':'#FFFFFF','lineColor':'#0F766E','fontFamily':'Inter, sans-serif'}}}%%
erDiagram
    passages ||--o{ questions : has
    reading_sessions ||--o{ quiz_attempts : "answered in"
    users ||--o{ quiz_attempts : takes
    users ||--o{ baselines : "has one per language"
    questions {
        string id PK "e.g. en-aesop-lion-and-mouse-q1"
        string passage_id FK
        int position "order within the passage"
        text prompt
        json options "list of strings"
        int answer_index "never sent before answering"
        string review_status "reviewed | draft | UNREVIEWED"
        text explanation "nullable; set for generated questions (0004)"
    }
    quiz_attempts {
        string id PK "UUID"
        string user_id FK
        string reading_session_id FK
        string kind "immediate; delayed_recall later"
        json answers "question id -> option index"
        int correct
        int total
        float accuracy "correct / total"
        float effective_wpm "wpm x accuracy (ADR-005)"
        datetime created_at
    }
    baselines {
        string id PK "UUID"
        string user_id FK
        string language "en | ta, unique with user"
        float wpm "median"
        float accuracy "mean"
        float effective_wpm "median"
        int passages_used "3"
        datetime calibrated_at
    }
```

`reading_sessions` gained `purpose` (`practice` or `calibration`, default `practice`). `quiz_attempts` is unique on (`reading_session_id`, `kind`).

Migration `0004_question_explanation` adds the nullable `questions.explanation` column. Curated questions leave it empty.

## Implemented (Phase 5, migration `0005_active_learning`)

Rules in [ADR-007](adr/ADR-007-active-learning-evaluation.md).

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#EEF2FF','primaryBorderColor':'#4F46E5','primaryTextColor':'#0F172A','secondaryColor':'#F0FDFA','tertiaryColor':'#FFFFFF','lineColor':'#0F766E','fontFamily':'Inter, sans-serif'}}}%%
erDiagram
    passages ||--o{ passage_key_ideas : has
    users ||--o{ activity_attempts : writes
    reading_sessions ||--o{ activity_attempts : "followed by"
    questions ||--o{ activity_attempts : "recalled in"
    passage_key_ideas ||--o{ activity_attempts : "explained in"
    activity_attempts ||--o{ activity_attempts : "revised as"
    passage_key_ideas {
        string id PK "{passage_id}-k{position}"
        string passage_id FK
        int position "unique with passage_id"
        string kind "central | supporting | evidence | concept"
        text text "in the passage language"
        string review_status "UNREVIEWED | reviewed"
        datetime created_at
    }
    activity_attempts {
        string id PK "UUID"
        string user_id FK "cascade"
        string reading_session_id FK "cascade, must be finished"
        string kind "outline | analogy | recall"
        string question_id FK "recall only"
        string concept_id FK "analogy, model concept"
        text concept_text "analogy, chosen or typed"
        string language "copied from the passage"
        text response_text "original, never updated"
        string input_method "text | voice"
        text raw_transcript "Dictate transcript, voice only"
        string dictate_degraded "Dictate reason, if any"
        string revision_of FK "self"
        json evaluation "validated, grounded; no score"
        string evaluation_status "pending | ok | failed"
        string evaluation_error "error code only"
        string model
        datetime created_at
    }
```

No audio is stored. Activity attempts do not touch `quiz_attempts` or `baselines`.

## Implemented (ADR-008, migrations `0006_ai_products` and `0007_support_language`)

Rules in [ADR-008](adr/ADR-008-sarvam-products.md).

```mermaid
erDiagram
    users ||--o{ ai_usage : "spends"
    users ||--o{ listening_sessions : listens
    users ||--o{ oral_readings : "reads aloud"
    passages ||--o{ listening_sessions : "heard in"
    passages ||--o{ oral_readings : "read in"
    ai_usage {
        string id PK "UUID"
        string user_id FK "nullable, cascade"
        string product "chat | prism | tts | translate | stt_batch | dictate"
        string model
        float units "tokens, characters or audio seconds"
        string unit "tokens | chars | seconds"
        float cost_inr
        int latency_ms
        string status "ok or a short error code"
        datetime created_at
    }
    listening_sessions {
        string id PK "UUID"
        string user_id FK
        string passage_id FK
        string speaker
        float pace
        datetime started_at
        datetime finished_at
        int listened_ms
    }
    oral_readings {
        string id PK "UUID"
        string user_id FK
        string passage_id FK
        string status "processing | done | failed"
        string error
        string job_id
        float audio_seconds
        int words_total
        int words_matched
        int words_skipped
        int words_substituted
        int words_inserted
        float oral_wpm
        datetime created_at
        datetime finished_at
    }
    translation_cache {
        string key PK "sha256 of model, source, target, text"
        string model
        string source_language
        string target_language
        text translated_text
        datetime created_at
    }
```

Columns added to existing tables:

- `0006`: `questions.model` and `questions.prompt_version` (nullable; set only for AI-drafted questions).
- `0007`: `user_settings.support_language` (default `en`) and `reading_sessions.assisted` (default false).

`ai_usage` never stores text, audio, prompts or the key. No audio is stored, except the text-to-speech cache on disk (`ORYVA_AUDIO_CACHE_DIR`).

## Planned (later phases)

| Table | Purpose | Phase |
|---|---|---|
| `passages.difficulty` | Difficulty level for controlled comparisons | Before more content is added |

Fields for planned tables are defined when the phase starts.
