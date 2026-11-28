# Claude (Claude Code) Config

**Platform**: Anthropic Claude Code

**Config file**: `~/.claude/settings.json`

| Setting | Value |
|---|---|
| Theme | auto |
| Configured model | `claude-opus-5-5` (session default) |

## Skills installed

Synced from Claude Code marketplace. See `skills/` for SKILL.md snapshots:

- `built-in-browser` — Built-in browser automation
- `chrome-browser` — Chromium/Playwright browser control  
- `computer-use` — Computer use (desktop GUI)
- `deep-research` — Multi-source deep research with report writing
- `docs` — Documentation generation
- `docx` / `pptx` / `xlsx` / `pdf` — Office & PDF file manipulation
- `google-workspace` — Google Docs/Sheets/Drive integration
- `import-memory` — Memory import workflows
- `morning` — Morning briefing automation
- `skill-creator` — Create new skills

## Role on Martin's team

Implementation agent and architecture reviewer. Used via Claude Code (remote execution environment with Playwright/Chromium pre-installed). Can commit/push to GitHub when GH_TOKEN is set.
