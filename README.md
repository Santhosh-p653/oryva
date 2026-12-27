<div align="center">

# 📖 Oryva

### Read Faster. Understand Deeper. Remember Longer.

**An open-source reading speed and comprehension trainer for English and 10 Indian languages, powered by [Sarvam AI](https://www.sarvam.ai/).**

<p>
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/License-Apache%202.0-4F46E5?style=for-the-badge"></a>
  <img alt="Release: v1.0" src="https://img.shields.io/badge/Release-v1.0-0F766E?style=for-the-badge">
  <img alt="Languages: English and Tamil" src="https://img.shields.io/badge/Languages-English%20%7C%20தமிழ்-4F46E5?style=for-the-badge">
</p>

<p>
  <img alt="Next.js" src="https://img.shields.io/badge/Next.js-000000?style=flat-square&logo=nextdotjs&logoColor=white">
  <img alt="React" src="https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB">
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white">
  <img alt="SQLAlchemy" src="https://img.shields.io/badge/SQLAlchemy-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white">
  <img alt="Sarvam AI" src="https://img.shields.io/badge/AI-Sarvam-0F766E?style=flat-square">
  <img alt="Accessibility: WCAG AA" src="https://img.shields.io/badge/a11y-WCAG%20AA-4F46E5?style=flat-square">
</p>

<p>
  <a href="https://github.com/Santhosh-p653/oryva/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/Santhosh-p653/oryva?style=social"></a>
  <a href="https://github.com/Santhosh-p653/oryva/commits/master"><img alt="Last commit" src="https://img.shields.io/github/last-commit/Santhosh-p653/oryva?color=4F46E5"></a>
  <a href="https://github.com/Santhosh-p653/oryva/issues"><img alt="Open issues" src="https://img.shields.io/github/issues/Santhosh-p653/oryva?color=0F766E"></a>
</p>

[Demo](#-demo) · [Why Oryva](#-why-oryva) · [What is done](#-what-is-done) · [Features](#-features) · [How it works](#-how-it-works) · [Quick start](#-quick-start) · [Docs](#-documentation) · [Author](#-built-by)

</div>

---

> [!NOTE]
> **Early project.** Accounts, onboarding, reading-comfort settings, the reading engine (paragraph and RSVP modes), comprehension quizzes, Effective WPM and per-language baseline calibration work in 11 languages. Active learning (Phase 5) and the Sarvam product features (listen, translate, oral reading, AI-drafted questions) are built and tested against mocks; only chat with `sarvam-105b` has been confirmed against the real API so far. See the [implementation plan](docs/implementation-plan.md) for the full checklist.

## 🎬 Demo

**[▶ Watch the 20-second demo (WebM)](docs/demo/oryva-demo.webm)**

Recorded with Playwright in Microsoft Edge at 1280×720, with a fake user. It shows registering, onboarding (Tamil, serif font, larger text in the live preview), the dashboard with a baseline for each of the 11 languages, the passage picker switching between Hindi, English and Tamil, and a Tamil passage page. Page loading was trimmed and the clip plays at about 1.8× speed. There is no audio and no AI step.

## ✅ What is done

| Area | Status | Where |
|---|---|---|
| Key handling | Done. Masked key, env wins over file, log redaction, `/health` shows only `ai_configured` | [`config.py`](backend/app/config.py), [`check_env.py`](scripts/check_env.py) |
| Database | Done. SQLite through SQLAlchemy 2 and Alembic, PostgreSQL-compatible | [Schema](docs/schema.md), [ADR-004](docs/adr/ADR-004-database-layer.md) |
| Auth API | Done. Register, login, logout, current user. argon2, cookie sessions, Origin check, rate limits | [ADR-003](docs/adr/ADR-003-sessions-and-csrf.md) |
| Settings API | Done. Server-side validation, defaults, reset for display settings | [`main.py`](backend/app/main.py) |
| Frontend screens | Done. Welcome, register, login, onboarding, dashboard, settings, reading, quiz, results, calibration. Plain CSS, light and dark themes | [`frontend/src`](frontend/src), [UI style guide](docs/ui-style-guide.md) |
| Sarvam client | Done. Timeout, retry with backoff, rate limiter, response checks, usage records. Mock-tested and confirmed once against the real API | [`ai/sarvam`](backend/app/ai/sarvam/context.md), [ADR-001](docs/adr/ADR-001-sarvam-integration.md) |
| `verify_sarvam.py` | Done. Run by the owner with a real key: English and Tamil checks passed | [`scripts`](scripts/context.md) |
| Word counting and WPM | Done. NFC, whitespace tokens, Tamil letter count as a cross-check, pause-aware active time | [ADR-002](docs/adr/ADR-002-word-counting-and-wpm.md), [`text_metrics.py`](backend/app/text_metrics.py) |
| Reading engine | Done. Paragraph mode (WPM estimate) and RSVP mode (WPM measured), result screen, history | [`frontend/src`](frontend/src), [Schema](docs/schema.md) |
| Curated passages | Done. 3 English (Aesop, 1919) and 3 Tamil (Ponniyin Selvan), public domain, from Internet Archive | [`content/curated`](content/curated/context.md) |
| Comprehension quiz | Done. 24 multiple-choice questions, one at a time, scored on the server, answers shown after submitting | [`questions.json`](content/curated/questions.json), [ADR-005](docs/adr/ADR-005-effective-wpm-and-baseline.md) |
| Effective WPM and baseline | Done. Effective WPM = WPM × accuracy. 3-passage calibration per language; results compared with the baseline | [ADR-005](docs/adr/ADR-005-effective-wpm-and-baseline.md), [`quiz.py`](backend/app/quiz.py) |
| 11 languages | Done. English, Hindi, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi, Odia: settings, pickers, fonts, word and grapheme counts, baselines per language, 3 passages each. The 27 new passages are original and marked reviewed at the owner's request; no native-speaker review yet | [`content/curated`](content/curated/context.md), [ADR-002](docs/adr/ADR-002-word-counting-and-wpm.md) |
| Multilingual question generation | Built and mock-tested. All 11 languages verified with `verify_sarvam_languages.py` (owner, 2026-12-26) | [`languages`](backend/app/languages/context.md), [ADR-006](docs/adr/ADR-006-multilingual-generation.md) |
| Active learning (Phase 5) | Built and mock-tested. Reverse outline, analogy and recall with grounded feedback from `sarvam-105b`; voice answers through Dictate | [ADR-007](docs/adr/ADR-007-active-learning-evaluation.md) |
| Sarvam products | Built and mock-tested, not yet confirmed live: Bulbul v4 Flash (listen), Mayura (translate), Saaras v4 batch (oral reading), Prism and open-weight models (checked AI-drafted questions), usage table and daily budget | [`ai/sarvam`](backend/app/ai/sarvam/context.md) |
| Demo video | Done. 20-second clip, see [Demo](#-demo) | [`docs/demo`](docs/demo/context.md) |
| Automated tests | Last runs: frontend 77 passed and `tsc --noEmit` clean (2026-12-26). Backend 351 passed, 1 failed (since fixed). Sarvam product tests 29 passed, 1 failed (token count in an owner-script test). Full suite not re-run since | [`backend/tests`](backend/tests/context.md) |

**Next:** confirm the Sarvam products and the reasoning-off evaluation live with the owner-run verify scripts ([ADR-008](docs/adr/ADR-008-sarvam-products.md)), then Phase 6 (guided pace).

**v1.0:** Phases 0 to 3, with manual accessibility checks, reviewed English and Tamil content, a confirmed Effective WPM formula and Sarvam prices and limits recorded. **Not done yet:** the eval set (before Phase 4). The [implementation plan](docs/implementation-plan.md) tracks each item.

## 💡 Why Oryva

Most speed-reading tools count only how fast your eyes move. Skimming at 600 WPM while retaining nothing is not reading. Oryva ties speed to understanding.

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>⚡ Effective WPM</h3>
      Reading speed adjusted by comprehension accuracy. One honest number.
    </td>
    <td width="50%" valign="top">
      <h3>🎯 Personal baseline</h3>
      Progress compared with your own calibrated starting point, per language.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🌏 English and தமிழ்</h3>
      Built for Tamil readers that mainstream tools overlook.
    </td>
    <td width="50%" valign="top">
      <h3>🎙️ Voice-ready</h3>
      Labelled controls, language tags and focus management, ready for voice access.
    </td>
  </tr>
</table>

## ✨ Features

| Area | What it does | Phase |
|---|---|:---:|
| 🔐 Accounts and onboarding | Sign up, language and goal, typography with live preview | ✅ 1 |
| 🎙️ Voice-ready interface | Labelled controls, `lang` tags, focus management, screen-reader friendly | ✅ 1 |
| 📄 Reading engine | Paragraph and RSVP modes, pause-aware timing, WPM, public-domain English and Tamil passages | ✅ 2 |
| 📚 Comprehension quiz and baseline | Questions after each reading, Effective WPM, 3-passage calibration per language | ✅ 3 |
| 🤖 AI question generation | `sarvam-105b` through Sarvam Token Factory, with validation and human review | 4 |
| 🧠 Reverse outlining and analogy | Spoken answers through Sarvam Dictate, graded by `sarvam-105b` | 5 |
| 🧭 Guided pace | Controlled comparisons | 6 |
| 📈 Analytics and personalization | Effective WPM, progress, adaptation | 7 |
| 🗣️ Voice commands and read-aloud | Sarvam speech-to-text and text-to-speech | Later |

## 🔄 How it works

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#EEF2FF','primaryTextColor':'#0F172A','primaryBorderColor':'#4F46E5','lineColor':'#475569','fontFamily':'Inter, sans-serif'}}}%%
flowchart LR
    A([🧑 Reader]):::user --> B[📄 Read a passage]:::step
    B --> C[❓ Answer questions]:::step
    C --> D{{⚡ Effective WPM}}:::metric
    D --> E[🎯 Compare with baseline]:::step
    E --> F[🧠 Adapt training]:::ai
    F --> B

    classDef user fill:#4F46E5,stroke:#312E81,color:#FFFFFF,stroke-width:2px
    classDef step fill:#EEF2FF,stroke:#4F46E5,color:#0F172A,stroke-width:1.5px
    classDef metric fill:#0F766E,stroke:#134E4A,color:#FFFFFF,stroke-width:2px
    classDef ai fill:#F0FDFA,stroke:#0F766E,color:#0F172A,stroke-width:1.5px,stroke-dasharray:4 3
```

<details>
<summary><b>🏗️ System at a glance</b></summary>

```mermaid
%%{init: {'theme':'base','themeVariables':{'lineColor':'#475569','fontFamily':'Inter, sans-serif'}}}%%
flowchart LR
    U([🌐 Browser]):::user --> N[▲ Next.js frontend]:::fe
    N -- "/api (same origin)" --> F[⚡ FastAPI backend]:::be
    F --> D[(🗄️ SQLite)]:::db
    F -. "client built, no feature calls it yet" .-> S[🤖 Sarvam AI]:::ai

    classDef user fill:#4F46E5,stroke:#312E81,color:#FFFFFF
    classDef fe fill:#EEF2FF,stroke:#4F46E5,color:#0F172A
    classDef be fill:#F0FDFA,stroke:#0F766E,color:#0F172A
    classDef db fill:#0F766E,stroke:#134E4A,color:#FFFFFF
    classDef ai fill:#FFFFFF,stroke:#0F766E,color:#0F172A,stroke-dasharray:4 3
```

Full diagrams: [architecture](docs/architecture.md) · [schema](docs/schema.md).
</details>

## 🚀 Quick start

```bash
git clone https://github.com/Santhosh-p653/oryva.git
cd oryva
cp .env.example .env    # then add your Sarvam key locally. Never commit it.
```

Then follow [SETUP.md](SETUP.md) to run the backend (port 8000) and frontend (port 3000).

## 📚 Documentation

| Document | Purpose |
|---|---|
| [💡 Idea](docs/idea.md) | Vision and principles |
| [❗ Problem](docs/problem.md) | What is broken today |
| [🏗️ Architecture](docs/architecture.md) | Diagrams, metrics, security rules |
| [🧩 High-level design](docs/high-level-design.md) | Components and data flow |
| [🔧 Low-level design](docs/low-level-design.md) | Interfaces and algorithms |
| [🎨 Design guide](docs/design-guide.md) | Brand, colors, design tokens |
| [🖼️ UI style guide](docs/ui-style-guide.md) | Components, layout, accessibility |
| [🗄️ Schema](docs/schema.md) | Database tables |
| [📝 ADRs](docs/adr/context.md) | Decision records (001 Sarvam, 002 word counting, 003 sessions, 004 database, 005 Effective WPM, 006 multilingual generation, 007 active learning, 008 Sarvam products) |
| [🎬 Demo](docs/demo/context.md) | Demo video and how to re-record it |
| [⚙️ Setup](SETUP.md) | Install, run and test commands |
| [🗺️ Implementation plan](docs/implementation-plan.md) | Phases and status |
| [🤖 Agent rules](AGENTS.md) | Rules for AI coding agents |

## 🎨 Brand colors

| | Name | Hex |
|:---:|---|---|
| ![#4F46E5](https://img.shields.io/badge/-%20%20%20%20-4F46E5?style=flat-square) | Oryva Indigo (primary) | `#4F46E5` |
| ![#0F766E](https://img.shields.io/badge/-%20%20%20%20-0F766E?style=flat-square) | Oryva Teal (secondary) | `#0F766E` |

## 🤝 Contributing

Contributions and feedback are welcome while the project is young. Open an issue to discuss an idea before sending a pull request. Read [AGENTS.md](AGENTS.md) if you use an AI coding agent.

## 👤 Built by

<div align="center">

**Santhosh P**

<a href="https://github.com/Santhosh-p653"><img alt="GitHub" src="https://img.shields.io/badge/GitHub-Santhosh--p653-181717?style=for-the-badge&logo=github&logoColor=white"></a>
<a href="mailto:santhosh11042007@gmail.com"><img alt="Email" src="https://img.shields.io/badge/Email-santhosh11042007%40gmail.com-EA4335?style=for-the-badge&logo=gmail&logoColor=white"></a>

⭐ If Oryva interests you, star the repository and share it with someone who reads a lot.

</div>

## 📄 License

Licensed under the [Apache License 2.0](LICENSE).

<!--
SEO keywords: speed reading app, reading comprehension trainer, Effective WPM, words per minute,
Tamil reading, English reading, Sarvam AI, open source reading trainer, reading speed test
-->
