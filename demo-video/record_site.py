#!/usr/bin/env python3
"""Record real FitScout interactions with Playwright (visible custom cursor).

Outputs WebM clips in fitscout-hf/assets/raw/:
  home.webm     load + scroll to the input boxes
  sample.webm   click "Try a sample", hover CV/JD, hover Analyze
  analyze.webm  click Analyze, real progress, report, scroll to draft
  jobs.webm     Jobs tab, sample CV, find jobs, scroll results
Prints offsets (seconds since context creation) for the report appearing
and for job results appearing, to split the analyze clip.
"""
import asyncio
import socket
import sys
import time
from pathlib import Path

from playwright.async_api import async_playwright

BASE = "https://fitscout-simon.duckdns.org/"
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "fitscout-hf" / "assets" / "raw"
OUT.mkdir(parents=True, exist_ok=True)

CURSOR_JS = r"""
(() => {
  if (window.__demoCursorOn && typeof window.__demoMakeCursor === 'function') {
    const old = document.getElementById('demo-cursor');
    if (!old || !old.isConnected) window.__demoMakeCursor();
    return;
  }
  try {
    const style = document.createElement('style');
    style.textContent = '*{cursor:none !important}';
    (document.documentElement || document.head).appendChild(style);
  } catch (e) {}
  window.__demoMakeCursor = function () {
    const existing = document.getElementById('demo-cursor');
    if (existing && existing.isConnected && existing.parentElement === document.body) return existing;
    if (existing) existing.remove();
    if (!document.body) return null;
    const c = document.createElement('div');
    c.id = 'demo-cursor';
    c.style.cssText = 'position:fixed;left:0;top:0;width:34px;height:34px;z-index:2147483647;pointer-events:none;filter:drop-shadow(0 2px 3px rgba(0,0,0,.45))';
    c.innerHTML = '<svg width="34" height="34" viewBox="0 0 24 24"><path d="M5 2 L20 12.5 L11.5 13.5 L8.5 22 Z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    document.body.appendChild(c);
    if (window.__demoLast) c.style.transform = 'translate(' + (window.__demoLast.x + 2) + 'px,' + (window.__demoLast.y + 2) + 'px)';
    return c;
  };
  window.__demoCursorOn = true;
  document.addEventListener('DOMContentLoaded', () => window.__demoMakeCursor());
  window.__demoMakeCursor();
  window.addEventListener('mousemove', e => {
    window.__demoLast = { x: e.clientX, y: e.clientY };
    const c = window.__demoMakeCursor();
    if (c) c.style.transform = 'translate(' + (e.clientX + 2) + 'px,' + (e.clientY + 2) + 'px)';
  }, true);
  window.addEventListener('mousedown', e => {
    const r = document.createElement('div');
    r.style.cssText = 'position:fixed;z-index:99998;pointer-events:none;width:44px;height:44px;border:3px solid #1d42dc;border-radius:50%;left:' + e.clientX + 'px;top:' + e.clientY + 'px;';
    document.body.appendChild(r);
    r.animate([
      { transform: 'translate(-50%,-50%) scale(.35)', opacity: .95 },
      { transform: 'translate(-50%,-50%) scale(2.1)', opacity: 0 }
    ], { duration: 480, easing: 'ease-out' }).onfinish = () => r.remove();
  }, true);
})();
"""


async def new_page(browser, name):
    raw_dir = OUT / ("raw_" + name)
    context = await browser.new_context(
        viewport={"width": 1280, "height": 720},
        record_video_dir=str(raw_dir),
        record_video_size={"width": 1280, "height": 720},
        device_scale_factor=1,
    )
    page = await context.new_page()
    await page.add_init_script(CURSOR_JS)
    return context, page, raw_dir


async def finish(context, raw_dir, target):
    await context.close()
    videos = sorted(raw_dir.glob("*.webm"))
    if not videos:
        raise RuntimeError(f"no webm in {raw_dir}")
    dest = OUT / target
    videos[0].replace(dest)
    try:
        raw_dir.rmdir()
    except OSError:
        pass
    print(f"saved {dest} ({dest.stat().st_size/1e6:.1f} MB)")
    return dest


async def center(page, selector):
    box = await page.locator(selector).first.bounding_box()
    if box is None:
        raise RuntimeError(f"no box for {selector}")
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


async def hover(page, selector, wait=300):
    await page.locator(selector).first.scroll_into_view_if_needed()
    await page.wait_for_timeout(250)
    x, y = await center(page, selector)
    await page.mouse.move(x, y, steps=18)
    await page.wait_for_timeout(wait)


async def click_sel(page, selector, wait_after=400):
    await hover(page, selector, wait=250)
    x, y = await center(page, selector)
    await page.mouse.click(x, y)
    await page.wait_for_timeout(wait_after)


async def seg_home(browser):
    t0 = time.monotonic()
    context, page, raw_dir = await new_page(browser, "home")
    await page.goto(BASE, wait_until="networkidle", timeout=45000)
    await page.evaluate(CURSOR_JS)
    await page.wait_for_timeout(700)
    await page.mouse.move(640, 320, steps=22)
    await page.wait_for_timeout(550)
    for _ in range(3):
        await page.mouse.wheel(0, 330)
        await page.wait_for_timeout(500)
    await hover(page, "#jd-text", wait=700)
    await hover(page, "#analyze-button", wait=600)
    print(f"[home] elapsed {time.monotonic()-t0:.1f}s")
    return await finish(context, raw_dir, "home.webm")


async def seg_sample(browser):
    t0 = time.monotonic()
    context, page, raw_dir = await new_page(browser, "sample")
    await page.goto(BASE, wait_until="networkidle", timeout=45000)
    await page.evaluate(CURSOR_JS)
    await page.wait_for_timeout(600)
    await click_sel(page, "#sample-button", wait_after=1100)
    await hover(page, "#cv-text", wait=800)
    await hover(page, "#jd-text", wait=800)
    await hover(page, "#analyze-button", wait=700)
    print(f"[sample] elapsed {time.monotonic()-t0:.1f}s")
    return await finish(context, raw_dir, "sample.webm")


async def seg_analyze(browser):
    t0 = time.monotonic()
    context, page, raw_dir = await new_page(browser, "analyze")
    await page.goto(BASE, wait_until="networkidle", timeout=45000)
    await page.evaluate(CURSOR_JS)
    await page.wait_for_timeout(600)
    await click_sel(page, "#sample-button", wait_after=700)
    await hover(page, "#analyze-button", wait=350)
    x, y = await center(page, "#analyze-button")
    await page.mouse.click(x, y)
    t_click = time.monotonic() - t0
    print(f"[analyze] clicked at {t_click:.1f}s")
    t_report = None
    for _ in range(240):  # up to ~72s
        await page.wait_for_timeout(300)
        if await page.locator("#report-view").is_visible():
            score = await page.locator("#report-score").inner_text()
            if score.strip()[:1].isdigit():
                t_report = time.monotonic() - t0
                break
    print(f"[analyze] report at {t_report}s (click {t_click:.1f}s)")
    await page.wait_for_timeout(1100)
    await page.mouse.move(760, 380, steps=16)
    await page.wait_for_timeout(500)
    for _ in range(12):
        in_view = await page.evaluate(
            "() => { const el = document.getElementById('outreach-block'); if(!el) return false;"
            " const r = el.getBoundingClientRect(); return r.top < window.innerHeight * 0.72 && r.bottom > 0; }"
        )
        if in_view:
            break
        await page.mouse.wheel(0, 210)
        await page.wait_for_timeout(460)
    await hover(page, "#copy-outreach", wait=1500)
    print(f"[analyze] elapsed {time.monotonic()-t0:.1f}s report={t_report}")
    dest = await finish(context, raw_dir, "analyze.webm")
    return dest, t_click, t_report


async def seg_jobs(browser):
    t0 = time.monotonic()
    context, page, raw_dir = await new_page(browser, "jobs")
    await page.goto(BASE, wait_until="networkidle", timeout=45000)
    await page.evaluate(CURSOR_JS)
    await page.wait_for_timeout(600)
    await click_sel(page, "#nav-jobs", wait_after=1000)
    await click_sel(page, "#finder-sample", wait_after=800)
    await click_sel(page, "#finder-button", wait_after=400)
    t_click = time.monotonic() - t0
    t_results = None
    for _ in range(140):  # up to ~70s
        await page.wait_for_timeout(500)
        done = await page.evaluate(
            "() => { const s = document.getElementById('finder-status');"
            " const txt = s ? s.innerText : '';"
            " const links = document.querySelectorAll('#feed-list a').length;"
            " return links > 5 && !/Searching/i.test(txt); }"
        )
        if done:
            t_results = time.monotonic() - t0
            break
    print(f"[jobs] clicked {t_click:.1f}s results at {t_results}s")
    await page.wait_for_timeout(900)
    for _ in range(3):
        await page.mouse.wheel(0, 320)
        await page.wait_for_timeout(650)
    await page.wait_for_timeout(800)
    print(f"[jobs] elapsed {time.monotonic()-t0:.1f}s")
    return await finish(context, raw_dir, "jobs.webm")


async def main():
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    args = []
    try:
        ip = socket.gethostbyname("fitscout-simon.duckdns.org")
        args = [f"--host-resolver-rules=MAP fitscout-simon.duckdns.org {ip}"]
    except Exception as e:
        print(f"DNS pre-resolve failed ({e}), relying on Chromium DNS")
    async with async_playwright() as pw:
        exe = (Path.home() / "AppData/Local/ms-playwright/chromium_headless_shell-1248"
               / "chrome-headless-shell-win64/chrome-headless-shell.exe")
        browser = await pw.chromium.launch(headless=True, executable_path=str(exe), args=args)
        segs = {"home": seg_home, "sample": seg_sample, "jobs": seg_jobs}
        if not only or only in segs:
            if only:
                await segs[only](browser)
            else:
                await seg_home(browser)
                await seg_sample(browser)
        if not only or only == "analyze":
            dest, t_click, t_report = await seg_analyze(browser)
            print(f"ANALYZE clip={dest.name} click={t_click:.2f} report={t_report}")
        if not only:
            await seg_jobs(browser)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
