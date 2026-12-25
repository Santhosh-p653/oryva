# Oryva: Read Faster, Understand More

**Oryva is an open-source reading speed and comprehension trainer for English and Tamil readers.** It measures words per minute (WPM) and quiz accuracy together, then reports one honest number, Effective WPM, against your own baseline. AI features are powered by [Sarvam AI](https://www.sarvam.ai/).

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache%202.0-4F46E5.svg)](LICENSE)
![Status: Phase 0](https://img.shields.io/badge/status-phase%200%20scaffold-0F766E)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-4F46E5)
![Languages: English | Tamil](https://img.shields.io/badge/languages-English%20%7C%20Tamil-0F766E)

> **Project status:** early. Documentation and configuration are in place. The reading, quiz and analytics features are planned, not built. See the [Phase 1 plan](docs/implementation-plan.md).

## Why Oryva

Most speed-reading tools count only how fast your eyes move. Skimming at 600 WPM while retaining nothing is not reading. Oryva ties speed to understanding:

- **Effective WPM:** reading speed adjusted by comprehension accuracy.
- **Personal baseline:** progress is compared with your own calibrated starting point, per language.
- **English and Tamil:** built for readers that mainstream tools overlook.
- **Honest metrics:** no inflated scores, and no claims beyond what evaluation shows.

## Planned features

| Area | What it does | Phase |
|---|---|---|
| Reading engine | Serves passages, records reading time, computes WPM | 1 |
| Comprehension engine | Multiple-choice questions and accuracy scoring | 1 |
| Analytics | Effective WPM, baseline, progress history | 1 |
| Cognitive training | Exercises that build reading skill | Later |
| Personalization | Adapts difficulty using your history | Later |
| AI question generation | Sarvam-powered questions with validation | Later |

## Quick start

```bash
git clone https://github.com/Santhosh-p653/oryva.git
cd oryva
```

Then follow [SETUP.md](SETUP.md). Your API key goes in a local `.env` file, which is git-ignored. Never commit it.

## Documentation

| Document | Purpose |
|---|---|
| [Idea](docs/idea.md) | Vision and principles |
| [Problem](docs/problem.md) | What is broken today |
| [Architecture](docs/architecture.md) | Diagrams, metrics, security rules |
| [High-level design](docs/high-level-design.md) | Components and data flow |
| [Low-level design](docs/low-level-design.md) | Interfaces and algorithms |
| [Design guide](docs/design-guide.md) | Brand, colors, design tokens |
| [UI style guide](docs/ui-style-guide.md) | Components, layout, accessibility |
| [Phase 1 plan](docs/implementation-plan.md) | What gets built first |
| [Agent rules](AGENTS.md) | Rules for AI coding agents |

## Contributing

Contributions and feedback are welcome while the project is young. Open an issue to discuss an idea before sending a pull request. Read [AGENTS.md](AGENTS.md) if you use an AI coding agent.

## Built by

**Santhosh P**

- GitHub: [@Santhosh-p653](https://github.com/Santhosh-p653)
- Email: [santhosh11042007@gmail.com](mailto:santhosh11042007@gmail.com)

If Oryva interests you, star the repository and share it with someone who reads a lot.

## License

Licensed under the [Apache License 2.0](LICENSE).

<!--
SEO keywords: speed reading app, reading comprehension trainer, Effective WPM, words per minute,
Tamil reading, English reading, Sarvam AI, open source reading trainer, reading speed test
-->
