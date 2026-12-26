# Schema

> Expected, subject to change per phase. Phase 1 to 3 tables are implemented in `backend/app/models.py` and migrations `0001_initial`, `0002_reading`, `0003_quiz_baseline` and `0004_question_explanation`. Later tables are planned.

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

## Planned (later phases)

| Table | Purpose | Phase |
|---|---|---|
| `passages.difficulty` | Difficulty level for controlled comparisons | Before more content is added |
| `AIUsage` | Tokens, latency and cost estimate per Sarvam call | 4 |
| Spoken answers | Dictate `text` and raw `transcript` for reverse outlines and analogies, with grading | 5 |

Fields for planned tables are defined when the phase starts.
