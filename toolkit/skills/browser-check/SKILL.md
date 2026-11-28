---
name: browser-check
description: Look at a web page in a real Chromium on this host — screenshots (desktop, mobile, dark), console errors, failed requests. Use after any UI/frontend change, to verify a deployed page, or when asked to "look at the page". Uses the shared Playwright; never install Playwright or browsers.
---

# Browser check (shared Playwright)

Playwright 1.65.2 + Chromium are installed once for every agent (Docker-backed).
**Never** run `pip install playwright`, `npx playwright install` etc. — the agent
guard blocks it.

## Quick check (start here)

```bash
playwright python ~/.agent-toolkit/skills/browser-check/scripts/page_check.py URL [--out DIR] [--wait MS] [--selector CSS]
```

It writes `desktop.png`, `mobile.png` (iPhone 13) and `dark.png` to `DIR` (default
`./.shots`), and prints the title, console errors, page errors and failed requests
(HTTP ≥ 400). **Open the screenshots with your image viewer/Read tool and look at
them**: layout bugs, overlap and broken tiles only show visually.

- Local servers: use `http://127.0.0.1:<port>` (host networking).
- Output paths must be under `$HOME` or the current directory (mounted into the container).
- Wait for app readiness with `--selector ".card"` rather than long sleeps.

## Custom flows

Write a normal Playwright **Python** script and run `playwright python script.py`
(clicks, form input, hover tooltips, `page.evaluate(...)` to read app state). Or
connect to the persistent server: `p.chromium.connect("ws://127.0.0.1:3001/")`
(client must be Playwright 1.65.x). One-liners: `playwright screenshot --full-page URL out.png`.

## Before you start

Run `agent-brief` (or read the session brief): with < 0.8 GB RAM free, don't
launch browsers. Close every browser you open.
