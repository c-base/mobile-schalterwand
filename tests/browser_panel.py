"""Optional browser test. Run python -m tests.browser_panel with Playwright installed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time

from playwright.sync_api import sync_playwright

from simulator.server import Console


def exercise(page):
    def wait(expr):
        start = time.monotonic()
        while not page.evaluate(expr):
            if time.monotonic() - start > 10:
                raise TimeoutError(expr)
            page.wait_for_timeout(30)

    page.set_default_timeout(10000)
    page.wait_for_selector("#R01.target")
    assert page.locator(".control").count() == 12
    assert page.locator(".lamp").count() == 8
    assert page.locator('.meter[data-mode="mark"]').count() == 4
    assert page.locator(".speaker").count() == 2
    assert page.inner_text("#percentage") == "65%"
    for channel, index in (("SPK_L", 0), ("SPK_R", 1)):
        page.click("#" + channel)
        wait(f"audio.levels()[{index}] > .05 && audio.levels()[{1-index}] < .01")
        wait("audio.ctx.currentTime >= audio.testingUntil")
    page.press("#masterDial", "Home")
    assert page.inner_text("#percentage") == "0%"
    page.press("#masterDial", "End")
    page.press("#masterDial", "ArrowLeft")
    page.click("#sound")
    page.wait_for_timeout(300)
    page.reload()
    wait("audio.muted && audio.volume === 99")
    page.click("#L05")
    page.select_option('[data-device="L05"] select', "blink")
    page.wait_for_selector("#L05.blinking")
    page.locator('[data-device="L05"] input').fill("33")
    wait("current.lamps[4].brightness===33")
    page.select_option('[data-device="L05"] select', "off")
    wait("!current.lamps[4].lit")
    page.click("#M03")
    page.select_option('[data-device="M03"] select', "strain")
    page.wait_for_selector("#M03 .needle")
    page.click("#R12 .dial", button="right")
    page.select_option('[data-device="R12"] [data-field="detents"]', "0")
    wait("current.rotaries[11].detents===0")
    box = page.locator("#R12 .dial").bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x+37, y, steps=6)
    page.mouse.up()
    wait("current.rotaries[11].value>.2 && current.rotaries[11].value<.49")
    page.select_option('[data-device="R12"] [data-field="role"]', "start")
    page.wait_for_selector("#R12.target")
    page.click("#link")
    wait("!current.connected")
    page.click("#link")
    wait("current.connected")
    page.click("#monitor")
    page.click('[data-speed="12"]')
    page.click("#R12 .dial")
    wait("current.phase==='ORIENTATION'")
    page.click("#pauseButton")
    wait("current.paused")
    page.click("#pauseButton")
    for selector in ("R02", "R03", "R04", "R05"):
        page.click(f"#{selector}.target .dial")
    wait("current.phase==='WIN'")
    page.click("#resetButton")
    wait("current.phase==='IDLE'")
    for width, height in ((1440, 900), (1100, 700), (820, 900), (390, 844)):
        page.set_viewport_size(dict(width=width, height=height))
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("#sound").bounding_box()["y"] < height
        page.click("#monitor")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.click("#diagnostics [data-close]")


if __name__ == "__main__":
    with TemporaryDirectory() as temp, Console(preferences=Path(temp)/"prefs.json") as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(args=["--mute-audio"])
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                errors = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
                page.goto(server.origin)
                exercise(page)
                browser.close()
                assert not errors, errors
                print("Browser controls, audio, calibration, responsive layout and mission passed.")
        finally:
            server.shutdown()
            thread.join()
