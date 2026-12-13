#!/usr/bin/env python3
"""DOM-level proof runner for XSS / clickjacking claims.

  python3 dom_proof.py clickjack https://app.example/ [--shot clickjack.png]
  python3 dom_proof.py xss "https://app.example/page" '<img src=x onerror=document.title=String.fromCharCode(88,83,83)>'

Prints JSON. Read the JSON; it is the evidence, not this script's exit code.
"""
import argparse
import asyncio
import json

from playwright.async_api import async_playwright

FRAME_ERR = ("frame-ancestors", "x-frame-options", "refused to display")


async def clickjack(url: str, shot: str) -> dict:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 720})
        errors: list[str] = []
        page.on(
            "console",
            lambda m: errors.append(m.text)
            if any(k in m.text.lower() for k in FRAME_ERR)
            else None,
        )
        await page.set_content(
            '<html><body style="margin:0">'
            f'<iframe src="{url}" style="width:1200px;height:700px;border:0"></iframe>'
            "</body></html>"
        )
        await page.wait_for_timeout(9000)
        out = {"target": url, "frames": [f.url for f in page.frames], "framing_errors": errors}
        if len(page.frames) > 1:
            frame = page.frames[1]
            try:
                out["frame_title"] = await frame.title()
                out["frame_text"] = await frame.evaluate(
                    "document.body ? document.body.innerText.slice(0, 400) : ''"
                )
            except Exception as exc:  # frame never committed
                out["frame_error"] = str(exc)
        await page.screenshot(path=shot)
        out["screenshot"] = shot
        out["verdict"] = (
            "FRAMABLE - clickjacking PoC works"
            if out.get("frame_text") and not errors
            else "not framable / frame did not render"
        )
        await browser.close()
        return out


async def xss(url: str, payload: str, shot: str) -> dict:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        await page.goto(url, wait_until="domcontentloaded")
        await page.wait_for_timeout(6000)
        for _ in range(3):
            await page.mouse.wheel(0, 4000)
            await page.wait_for_timeout(1200)
        res = await page.evaluate(
            """(pl) => ({
                title: document.title,
                injected_imgs: document.querySelectorAll('img[src="x"]').length,
                payload_literal_in_text: document.body ? document.body.innerText.includes('onerror') : false,
                payload_in_html: document.documentElement.outerHTML.includes(pl),
            })""",
            payload,
        )
        await page.screenshot(path=shot, full_page=False)
        res["screenshot"] = shot
        res["target"] = url
        res["verdict"] = (
            "EXECUTED"
            if res["injected_imgs"] > 0
            else "no injected node - escaped text if payload_literal_in_text is true, otherwise the payload never rendered on this page"
        )
        await browser.close()
        return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["clickjack", "xss"])
    ap.add_argument("url")
    ap.add_argument("payload", nargs="?", default="")
    ap.add_argument("--shot", default="dom_proof.png")
    a = ap.parse_args()
    if a.mode == "clickjack":
        out = asyncio.run(clickjack(a.url, a.shot))
    else:
        if not a.payload:
            ap.error("xss mode needs a payload")
        out = asyncio.run(xss(a.url, a.payload, a.shot))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
