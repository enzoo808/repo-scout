# repo-scout

<p align="center">
  <img src="docs/assets/hero.svg" alt="repo-scout banner: a Claude Code skill and CLI that search GitHub for existing repositories" width="1280">
</p>

**Before you build it, find out who already did.**

A Claude Code skill and a plain CLI that search GitHub before you start building.

[![CI - build and unit tests, Ubuntu and Windows](https://github.com/enzoo808/repo-scout/actions/workflows/ci.yml/badge.svg)](https://github.com/enzoo808/repo-scout/actions/workflows/ci.yml) [![License - MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![Python - 3.9 or newer, standard library only](https://img.shields.io/badge/python-3.9%2B-blue.svg)](.github/workflows/ci.yml) [![A Claude Code skill - Agent Skills open standard](https://img.shields.io/badge/Claude_Code-skill-7c3aed.svg)](skill/SKILL.md)

[Install](#install) · [Example](#example) · [Other agents](docs/agents/README.md) · [Türkçe](README.tr.md)

- Searches GitHub for you and surfaces popular projects and lesser-known gems, not only the first page of results.
- Gives you a clear verdict in 12 lines or fewer: **REUSE, ADAPT or BUILD**, with real links.
- Safe by design: it only reads public GitHub data and never downloads or runs anything.

## Example

<p align="center">
  <img src="docs/assets/terminal.svg" alt="Terminal running repo-scout: a command and one compact JSON result listing real repositories" width="800">
</p>
<p align="center"><sub>real output, live run 2026-11-19, shortened</sub></p>

## Install

**Prerequisite:** Python 3.9+ (standard library only) and, optionally, a logged-in `gh` CLI or `GH_TOKEN`/`GITHUB_TOKEN` - it raises the search budget from 10 to 30 requests/minute, and everything works without either.

**1. Clone the repository**

```bash
git clone https://github.com/enzoo808/repo-scout.git
```

No git? Use the green **Code** button > **Download ZIP** and copy its skill folder.

**2. Copy the skill folder** - re-running this replaces files in place and never creates `repo-scout/repo-scout`.

PowerShell (Windows):

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills\repo-scout" | Out-Null
Copy-Item -Recurse -Force .\repo-scout\skill\* "$env:USERPROFILE\.claude\skills\repo-scout"
```

macOS / Linux (bash or zsh):

```bash
mkdir -p ~/.claude/skills/repo-scout
cp -r repo-scout/skill/. ~/.claude/skills/repo-scout/
```

**3. Ask in Claude Code** - start a new session in any project:

```text
does a repo for this already exist: a CLI that converts markdown to PDF with custom fonts?
```

It works when Claude Code runs `python .../scout.py --plan ...` and answers with `REUSE`, `ADAPT` or `BUILD` plus real repository lines. You can also type `/repo-scout`.

Another agent (Codex, OpenCode, Cursor, Copilot, ...) or CLI only? → [docs/agents/](docs/agents/README.md)

## Learn more

**[How it works](docs/how-it-works.md):** the pipeline, scoring and CLI contract · [vs `gh search repos`](docs/comparison.md)
**[Limits & safety](docs/limits-and-privacy.md):** rate limits, privacy and the security model · [FAQ](docs/faq.md)

## Contributing

Small PRs welcome - see [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md). The four offline checks run in CI on Ubuntu and Windows, Python 3.9 and 3.13.

## License

MIT - see [LICENSE](LICENSE). Product names in this repository's docs are the trademarks of their respective owners; this project is not affiliated with, or endorsed by, any of them.

If repo-scout saved you a weekend of duplicate work, a star helps other people find it.
