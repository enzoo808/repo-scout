# Aider

Aider has no skill or `AGENTS.md` layer (none is documented). It does have
read-only context files: teach repo-scout by loading a small instructions
file into the chat, and run the search with its shell command.

## Prerequisites

- Python 3.9 or newer (`python` on Windows, `python3` on Linux/macOS).
- Optional: `gh` logged in or `GH_TOKEN`/`GITHUB_TOKEN` in the environment
  (30 instead of 10 search requests per minute).

## Install

Save the snippet
[`integrations/agents-md/AGENTS.snippet.md`](../../integrations/agents-md/AGENTS.snippet.md)
as `repo-scout.md` next to your project, then start aider with it as a
read-only file (read-only files are cached when prompt caching is on):

```bash
# bash / zsh
aider --read repo-scout.md
```

```powershell
# PowerShell
aider --read repo-scout.md
```

To always load it, add it to `.aider.conf.yml`:

```yaml
read: [repo-scout.md]
```

In an existing chat, `/read-only` adds the file the same way.

## How it runs

Ask:

> does a repo for this already exist: a CLI that converts markdown to PDF
> with custom fonts?

Aider follows the instructions it read: write the plan JSON, run the
script once, answer in 12 lines or fewer. The shell step uses aider's
`/run` command (alias `!`), which runs a shell command and can add its
output to the chat; the answer contract is
[`skill/SKILL.md`](../../skill/SKILL.md) (paths in the snippet are relative
to where you keep `scout.py`).

## Verify

- `/run python <REPO_SCOUT_DIR>/scout.py --version` prints a version.
- Ask the question above; the python call and its compact JSON should
  appear, then the answer.

## Troubleshooting

- **Snippet not in chat** - check `aider --read repo-scout.md` was used
  (or the `read:` config); `/ls` lists the files in the chat.
- **Rate limits** - 30 per minute authenticated, 10 anonymous. Exit code 3
  means partial results; the answer repeats the warning.
- **python not found** - install Python 3.9+ or use `py`.

## Uninstall

Delete `repo-scout.md` and drop the `--read` / `read:` entry.

## Limitations

Document-based: aider is not installed on the machine these docs were
verified on, and no aider session was run. AGENTS.md support in aider was
not verified and is not claimed. The `scout.py` commands themselves were
executed on Windows 11, Python 3.13 (see [generic.md](generic.md)).

Sources: https://aider.chat/docs/usage/conventions.html (`--read`, `/read`,
`read:` config), https://aider.chat/docs/usage/commands.html (`/run`,
`/read-only`, `/ls`), read: 2026-11-19.
Status: document-based (not run here).
