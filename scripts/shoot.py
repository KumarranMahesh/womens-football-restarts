import asyncio
import os
import sys

from playwright.async_api import async_playwright


async def main(path, out, width, theme="light", full=True):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get("CHROME"))
        pg = await b.new_page(viewport={"width": int(width), "height": 900}, color_scheme=theme)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        await pg.goto(f"file://{path}")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=out, full_page=full)
        print(out, "errors:", errs)
        await b.close()


asyncio.run(main(sys.argv[1], sys.argv[2], sys.argv[3], *(sys.argv[4:5] or ["light"])))
