# Schema

> Expected, subject to change per phase. Phase 1 tables are implemented in `backend/app/models.py` and `backend/migrations/versions/0001_initial.py`. Later tables are planned.

## Implemented (Phase 1)

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#EEF2FF','primaryBorderColor':'#4F46E5','primaryTextColor':'#0F172A','secondaryColor':'#F0FDFA','tertiaryColor':'#FFFFFF','lineColor':'#0F766E','fontFamily':'Inter, sans-serif'}}}%%
erDiagram
    users ||--|| user_settings : has
    users ||--o{ auth_sessions : has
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

Deleting a user cascades to settings and sessions.

## Planned (later phases)

| Table | Purpose | Phase |
|---|---|---|
| `Passage` | Curated or generated text, language, word count, difficulty, source and license | 2, 3 |
| `ReadingSession` | One reading of a passage: mode, active time, displayed WPM | 2 |
| `Question` | MCQ for a passage, with answer key | 3, 4 |
| `QuizAttempt` | Answers and score. `kind` field: `immediate` or `delayed_recall` | 3 |
| `Baseline` | Calibrated WPM and accuracy **per user per language** | 3 |
| `AIUsage` | Tokens, latency and cost estimate per Sarvam call | 0, 4 |

Fields for planned tables are defined when the phase starts.
