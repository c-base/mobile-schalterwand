"""Optional browser test. Run python -m tests.browser_panel with Playwright installed."""
from pathlib import Path
from queue import Queue
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
import threading
import time

from playwright.sync_api import sync_playwright

from simulator.server import Console
from tests.test_panel import report, wire


def watch_board(page):
    data = Queue()
    link = Mock()
    link.read.side_effect = lambda size: data.get() if not data.empty() else b""
    page.set_viewport_size(dict(width=1440, height=900))
    with patch("simulator.live.find_uno", return_value=Mock(device="Test Uno")), \
            patch("simulator.live.open_port", return_value=link), \
            patch("simulator.jack.play") as play:
        page.once("dialog", lambda dialog: dialog.dismiss())
        page.click("#watch")
        link.read.assert_not_called()
        page.once("dialog", lambda dialog: dialog.accept())
        url = page.url
        page.goto("about:blank")
        page.goto(url + "#watch")
        page.wait_for_selector("#R12.unknown")
        assert "USB OPEN" in page.inner_text("#port").upper()
        assert "0 bytes" in page.inner_text("#stats")
        page.wait_for_selector('#sound[aria-pressed="true"]')
        page.click("#sound")
        page.click("#SPK_L")
        page.wait_for_selector("#SPK_L.testing")
        for _ in range(60):
            if page.evaluate("audio.levels()[0] > .05 && audio.levels()[1] < .01"):
                break
            page.wait_for_timeout(25)
        else:
            raise AssertionError("No isolated left channel test tone in Watch board")
        page.wait_for_selector("#SPK_L.testing", state="detached")
        page.select_option("#testRoute", "jack")
        with page.expect_response("**/jack") as response:
            page.click("#SPK_R")
        assert response.value.ok
        play.assert_called_once_with("SPK_R", 99)
        page.click("#sound")
        page.click("#SPK_L")
        play.assert_called_once()
        data.put(wire(report()))
        page.wait_for_selector("#R12:not(.unknown)")
        data.put(b"SW12: Up\r\nSW1: Left or Right\r\nSW6: Invalid\r\n")
        page.wait_for_selector("#R09.target")
        assert page.locator("#R09 .dial").get_attribute("aria-valuetext") == "12 o’clock · raw Up"
        assert page.locator("#R07.invalid.unknown").count() == 1
        assert page.locator("#changes li").count() == 3
        assert page.locator(".lamp:enabled").count() == 0
        assert page.locator(".lamp.unreported").count() == 8
        data.put(b"Loop: 3\r\nL01: Off\nL08: Blink\nL05: On\n")
        page.wait_for_selector("#L08.blinking")
        assert page.locator(".lamp.unreported").count() == 5
        assert "3 / 8" in page.inner_text("#lampCoverage")
        page.click("#mapBoard")
        page.click("#photoMap")
        assert page.input_value("#slot3 select") == "1"
        assert page.inner_text("#mapL08 strong") == "Blink"
        assert page.inner_text("#mapL02 strong") == "?"
        page.click("#rearMap")
        assert page.inner_text("#topMap").startswith("SPK_R")
        assert page.locator("#slot3").bounding_box()["x"] < page.locator("#slot0").bounding_box()["x"]
        assert page.locator("#mapL08").bounding_box()["x"] < page.locator("#mapL01").bounding_box()["x"]
        page.fill("#slot3 input", "4")
        page.click("#frontMap")
        with page.expect_download() as save:
            page.click("#saveMap")
        page.click("#clearMap")
        page.fill("#slot3 input", "")
        page.set_input_files("#mapFile", save.value.path())
        page.wait_for_function("document.querySelector('#slot3 input').value === '4'")
        assert page.input_value("#slot3 select") == "1"
        page.set_input_files("#mapFile", {"name":"invalid.json", "mimeType":"application/json", "buffer":b"{}"})
        page.wait_for_function("document.querySelector('#mapStatus').textContent.startsWith('Invalid')")
        assert page.input_value("#slot3 select") == "1"
        page.click("#clearMap")
        page.select_option("#assignments label:first-child select", "12")
        page.click("#mapping [data-close]")
        assert page.inner_text("#R01 small") == "SW12"
        assert page.locator("#R01 .dial").get_attribute("aria-valuetext") == "12 o’clock · raw Up"
        assert page.inner_text("#R12 small") == "SW1"
        for width, height in ((1440, 900), (1100, 700), (820, 900), (390, 844)):
            page.set_viewport_size(dict(width=width, height=height))
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator("#watch").is_visible()
        page.click("#watch")
        page.wait_for_selector("main:not(.watching) #R12.target")  # previous virtual assignment
        assert page.inner_text("#R01 small") == "R01"
        link.write.assert_not_called()
        link.close.assert_called_once()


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
    yellow, red = "255 205 26", "255 42 21"
    tints = page.locator(".lamp").evaluate_all(
        "lamps => lamps.map(el => getComputedStyle(el).getPropertyValue('--tint').trim())")
    assert tints == [yellow, yellow, red, red, red, red, yellow, red]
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
    page.wait_for_selector("#R09.target")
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
    with TemporaryDirectory() as temp, Console(preferences=Path(temp)/"prefs.json", pi_jack=True) as server:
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
                watch_board(page)
                browser.close()
                assert not errors, errors
                print("Browser controls, audio, calibration, responsive layout and mission passed.")
        finally:
            server.shutdown()
            thread.join()
