"""Quick smoke run: load each tab on an iPhone-sized screen, collect console errors, screenshot."""
import sys, os
from playwright.sync_api import sync_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8931/'
OUT = sys.argv[2] if len(sys.argv) > 2 else '/tmp/ritual-smoke'
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(**p.devices['iPhone 13'])
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type in ('error', 'warning') else None)
    page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    page.goto(URL); page.wait_for_timeout(1200)
    page.screenshot(path=f'{OUT}/today.png', full_page=False)
    for t in ['exercises', 'breathing', 'history']:
        page.click(f'#tab-btn-{t}'); page.wait_for_timeout(600)
        page.screenshot(path=f'{OUT}/{t}.png')
    page.click('#tab-btn-today'); page.wait_for_timeout(300)
    page.click('#today-start'); page.wait_for_timeout(500)
    page.screenshot(path=f'{OUT}/player.png')
    print('\n'.join(errs) or 'no console errors')
    b.close()
