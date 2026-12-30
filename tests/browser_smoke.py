"""Exercise the built site at a project subpath in Chromium."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import os
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_rainbow(page, root):
    play = root + '#rainbow=ontario&view=play'
    answer = root + '#rainbow=ontario&view=answer'
    for width, height in [(1280, 800), (320, 568)]:
        page.set_viewport_size({"width": width, "height": height})
        page.goto(play)
        picks = page.locator('#rainbow-picks button')
        assert picks.all_text_contents() == ['Brook trout', 'Rainbow trout', 'Tie']
        assert picks.last.bounding_box()['y'] + picks.last.bounding_box()['height'] < height
        picks.first.press('Enter')
        assert page.url == answer
        assert 'Brook trout by 350' in page.inner_text('#rainbow-result')
        assert page.locator('#rainbow-chart b').all_text_contents() == ['3,350', '3,000']
        lakes = page.locator('#rainbow-lakes button')
        assert lakes.last.bounding_box()['y'] + lakes.last.bounding_box()['height'] < height
        lakes.last.click()
        assert 'Rainbow trout by 700' in page.inner_text('#rainbow-result')
        assert '4 stocking records' in page.inner_text('#rainbow-count')
        assert 'lakes=' in page.url
        page.reload()
        assert 'Rainbow trout by 700' in page.inner_text('#rainbow-result')
        lakes.first.click()
        assert lakes.nth(1).get_attribute('aria-disabled') == 'true'
        assert '1 stocking record' in page.inner_text('#rainbow-count')
        lakes.first.click()
        lakes.last.click()
        assert page.url == answer
        page.click('#rainbow-count')
        assert page.locator('#rainbow-list > div > div').count() == 7
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.locator('#rainbow-list a').last.click()
        assert 'Viel' in page.locator('main').inner_text()
        page.locator('a[href*="rainbow=ontario"]').click()
        page.wait_for_selector('#rainbow-result')
        assert 'Brook trout by 350' in page.inner_text('#rainbow-result')
        page.click('#rainbow-again')
        for _ in range(8):
            picks.last.click()
            page.wait_for_selector('#rainbow-result')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.click('#rainbow-next')
            picks.first.wait_for()
        assert page.url == play
        page.goto(root + '#dive')
        page.wait_for_selector('#dive')
        assert page.locator('#rainbow').is_hidden()
        page.click('#trout-link')
        picks.first.wait_for()
        assert page.url == play


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "example-tool")
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(QuietHandler, directory=temporary)
        )
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/example-tool/")
                page.locator("#work").wait_for()
                assert "2023-04-18" in page.locator("#stats").inner_text()
                assert page.locator("#chart circle").count() > 1
                assert page.locator("#station option").count() > 30
                assert page.locator("#depth").input_value() == "10"
                page.wait_for_selector("#ds-selected tr")
                assert "exact matches" in page.locator("#ds-summary").inner_text()
                assert "Lake Banook" in page.locator("#ds-summary").inner_text()
                assert page.locator("#ds-selected tr").count() == 2
                assert page.locator("#ds-selected tr").first.locator("td").nth(4).inner_text() == "12.37"
                assert page.locator("#ds-selected tr").last.locator("td").nth(4).inner_text() == "0.08"
                assert "Halifax Regional Municipality" in page.locator("#ds-citation").inner_text()
                level = page.locator("#level").get_attribute("y1")
                page.locator("#up").press("Enter")
                assert float(page.locator("#depth").input_value()) < 10
                assert float(page.locator("#level").get_attribute("y1")) < float(level)
                page.locator("#down").click()
                assert page.locator("#depth").input_value() == "10"
                page.set_viewport_size({"width": 320, "height": 790})
                page.wait_for_function("document.querySelector('#chart svg').viewBox.baseVal.width < 320")
                assert page.locator("#ds-table").evaluate("el => el.scrollWidth <= el.clientWidth")
                mark = page.locator("#chart [data-depth]").first
                depth = mark.get_attribute("data-depth")
                mark.click(force=True)
                assert page.locator("#depth").input_value() == depth
                assert "depth=" + depth in page.locator("#permalink").get_attribute("href")
                assert page.locator("#rows .selected").count() > 0
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.set_viewport_size({"width": 1280, "height": 1000})
                page.locator("#station").select_option("CHO_SD")
                page.locator("#metric").select_option("temperature")
                assert "°C" in page.locator("#stats").inner_text()
                assert "Chocolate Lake" in page.locator("#ds-summary").inner_text()
                assert "°C" in page.locator("#ds-selected").inner_text()
                page.goto(page.locator("#permalink").get_attribute("href"))
                page.locator("#work").wait_for()
                assert page.locator("#station").input_value() == "CHO_SD"
                assert page.locator("#metric").input_value() == "temperature"
                with page.expect_download() as pending:
                    page.locator("#csv").click()
                assert "depth_m" in Path(pending.value.path()).read_text()
                page.screenshot(path=str(screenshots / "desktop.png"), full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth"
                )
                page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                page.route("**/api-sample.json", lambda route: route.fulfill(status=503))
                page.reload()
                page.wait_for_function("document.querySelector('#ds-summary').textContent.includes('could not load')")
                assert "Chocolate Lake" in page.locator("#finding").inner_text()
                page.unroute("**/api-sample.json")
                root = f"http://127.0.0.1:{server.server_port}/example-tool/"
                for width in (320, 1024):
                    page.set_viewport_size({"width":width,"height":880})
                    page.goto(root + "?dive=chocolate&metres=11#dive")
                    page.wait_for_selector("#dive-result:not(:empty)")
                    assert "12.2°C colder" in page.locator("#dive-result").inner_text()
                    assert "0.4°C below" in page.inner_text("#dive-a-change")
                    assert "12.4°C below" in page.inner_text("#dive-b-change")
                    assert page.locator("#dive-plot .chosen").inner_text().split() == ["23.5","11","m","11.3"]
                    page.screenshot(path=str(screenshots / f"guided-{width}.png"))
                    page.locator("#dive-depth").press("Home")
                    assert page.inner_text("#dive-value") == "0 m"
                    assert page.inner_text("#dive-b-change") == "Same as surface"
                    page.locator("#dive-depth").press("ArrowRight")
                    assert page.inner_text("#dive-value") == "1 m"
                    page.locator("#dive-plot b").filter(has_text="11.5 m").click()
                    assert "metres=11.5" in page.locator("#dive-share").get_attribute("href")
                    page.locator("#dive-gap").press("Enter")
                    assert page.inner_text("#dive-value") == "11 m"
                    for key,depth in [("sandy","5 m"),("chain","11.5 m"),("mccabe","4.5 m")]:
                        page.select_option("#dive-site",key)
                        assert page.locator("#dive-check").get_attribute("hidden") is not None
                        page.click("#dive-top")
                        assert page.inner_text("#dive-value") == "0 m"
                        page.click("#dive-gap")
                        assert page.inner_text("#dive-value") == depth
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.click("#dive-share")
                    page.wait_for_selector("#dive")
                    assert page.locator("#dive-site").input_value() == "mccabe"
                    assert "4.5 m" in page.inner_text("#dive-result")
                    page.select_option("#dive-site","chocolate")
                    page.locator("#dive-notes summary").click()
                    assert "CHO_SD" in page.inner_text("#dive-credit")
                    page.locator("#dive-check").click()
                    page.wait_for_selector("#ds-selected tr")
                    assert page.locator("#dive").is_hidden()
                    assert page.locator("#ds-selected tr").count() == 2
                    assert page.locator("#ds-selected").inner_text().count("Match")==2
                    page.click("#dive-nav")
                    page.wait_for_selector("#dive")
                    page.click("#dive-full")
                    page.wait_for_selector("#work")
                    assert page.input_value("#station") == "CHO_SD"
                    assert page.input_value("#earlier") == "2022-08-18"
                    assert page.input_value("#later") == "2024-08-16"
                    assert page.input_value("#depth") == "11"
                    assert page.input_value("#metric") == "temperature"
                    assert "12.2" in page.inner_text("#stats")
                    assert page.locator("#rows .selected").count()==2
                page.goto(root + "stations/cho-sd/")
                href = page.locator('a[href*="?station="]').get_attribute("href")
                page.goto(root + "?" + urlsplit(href).query)
                page.locator("#work").wait_for()
                assert page.locator("#station").input_value() == "CHO_SD"
                assert "Chocolate Lake" in page.locator("#finding").inner_text()
                assert page.locator("#later").input_value() in page.locator("#finding").inner_text()
                assert page.locator("#finding").bounding_box()["y"] < 844
                page.set_viewport_size({"width": 320, "height": 780})
                page.goto(root + "stocking/")
                page.locator("#lake-query").fill("BIRCH RIVER")
                birch = page.locator("#lake-results a").all_text_contents()
                assert len(birch) >= 2 and len(set(birch)) == len(birch)
                assert any("38870" in label for label in birch)
                page.locator("#lake-province").select_option("ON")
                for spelling in ("Red Bark Lake", "Redbark Lake"):
                    page.locator("#lake-query").fill(spelling)
                    matches = page.locator("#lake-results a").all_text_contents()
                    assert "Red Bark Lake — Reaney, ON" in matches
                    assert "Redbark Lake — Joan, ON" in matches
                page.locator("#lake-query").fill("Head Lake")
                page.get_by_role("link", name="Head Lake — Thunder Bay District, ON", exact=True).first.click()
                assert "Thunder Bay District" in page.title()
                assert page.locator("#history tbody tr").count() > 0
                page.locator(".namesakes summary").click()
                page.get_by_role("link", name="Head Lake — Brigstocke, ON", exact=True).click()
                assert "Brigstocke" in page.locator("h1").inner_text()
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.locator('a[href="../#ON-H"]').click()
                assert page.locator("#ON-H a[data-id]").count() > 0
                check_rainbow(page, root)
                assert not errors, errors
                browser.close()
            print(
                "Browser checks passed: project subpath, filters, data export and mobile layout"
            )
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
