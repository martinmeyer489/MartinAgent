#!/usr/bin/env python3
"""Generic page check: playwright python page_check.py URL [--out DIR] [--wait MS] [--selector CSS]"""
import argparse
import os

from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("url")
ap.add_argument("--out", default=".shots")
ap.add_argument("--wait", type=int, default=1500, help="extra ms after load")
ap.add_argument("--selector", help="wait until this CSS selector is visible")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

problems = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    try:
        for name, kw in (("desktop", {"viewport": {"width": 1400, "height": 900}}),
                         ("mobile", dict(p.devices["iPhone 13"])),
                         ("dark", {"viewport": {"width": 1400, "height": 900}, "color_scheme": "dark"})):
            ctx = browser.new_context(**kw)
            page = ctx.new_page()
            page.on("console", lambda m, n=name: m.type == "error" and problems.append(f"[{n}] console: {m.text}"))
            page.on("pageerror", lambda e, n=name: problems.append(f"[{n}] pageerror: {e}"))
            page.on("response", lambda r, n=name: r.status >= 400 and problems.append(f"[{n}] HTTP {r.status} {r.url}"))
            page.on("requestfailed", lambda r, n=name: problems.append(f"[{n}] failed: {r.url} ({r.failure})"))
            page.goto(a.url, wait_until="load", timeout=45000)
            if a.selector:
                page.wait_for_selector(a.selector, timeout=30000)
            page.wait_for_timeout(a.wait)
            if name == "desktop":
                print("title:", page.title())
            path = os.path.join(a.out, f"{name}.png")
            page.screenshot(path=path)
            print("screenshot:", path)
            ctx.close()
    finally:
        browser.close()

seen = []
for x in problems:
    if x not in seen:
        seen.append(x)
print(f"problems: {len(seen)}")
for x in seen[:40]:
    print("  " + x)
