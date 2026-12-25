<div align="center">

# 📖 Oryva

### Read Faster. Understand Deeper. Remember Longer.

**An open-source reading speed and comprehension trainer for English and Tamil readers, powered by [Sarvam AI](https://www.sarvam.ai/).**

<p>
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/License-Apache%202.0-4F46E5?style=for-the-badge"></a>
  <img alt="Status: Phase 1" src="https://img.shields.io/badge/Status-Phase%201%20in%20progress-0F766E?style=for-the-badge">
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

[Why Oryva](#-why-oryva) · [Features](#-features) · [How it works](#-how-it-works) · [Quick start](#-quick-start) · [Docs](#-documentation) · [Author](#-built-by)

</div>

---

> [!NOTE]
> **Early project.** Accounts, onboarding and reading-comfort settings are built. Their tests are written but not yet run. Reading, quiz and analytics features are planned. See the [implementation plan](docs/implementation-plan.md).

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
| 📄 Reading engine | Paragraph and RSVP modes, timing, WPM | 2 |
| 📚 Curated content and baseline | Calibrated starting point per language | 3 |
| 🤖 AI question generation | Sarvam-powered questions with validation | 4 |
| 🧠 Reverse outlining and analogy | Memory techniques | 5 |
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
    F -. "planned" .-> S[🤖 Sarvam AI]:::ai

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
| [📝 ADRs](docs/adr/context.md) | Decision records |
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
