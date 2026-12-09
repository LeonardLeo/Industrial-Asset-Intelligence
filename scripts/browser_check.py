from pathlib import Path
import subprocess,sys,time,urllib.request
from playwright.sync_api import sync_playwright,expect

out=Path("runs/screenshots");out.mkdir(parents=True,exist_ok=True)
server=subprocess.Popen([sys.executable,"-m","asset_intelligence.server"])
try:
    for _ in range(50):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/") as r:
                if r.status==200:break
        except OSError:time.sleep(.2)
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport={"width":1440,"height":1000})
        errors=[];external=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda r:external.append(r.url) if not r.url.startswith("http://127.0.0.1:8000/") else None)
        page.goto("http://127.0.0.1:8000/")
        page.locator("#wave svg").wait_for()
        assert page.locator("#index").inner_text()=="1 / 180"
        assert page.locator("#signal-state").inner_text().lower()=="reference"
        expect(page.locator("#regime-current")).to_contain_text("scores withheld")
        page.locator("#latest").click()
        assert page.locator("#index").inner_text()=="180 / 180"
        assert page.locator("#signal-state").inner_text().lower()=="alert"
        page.locator("#wave svg").wait_for()
        page.locator("#spectrum-mode").select_option("envelope_spectrum")
        page.locator("#frequency-range").select_option("500")
        expect(page.locator("#spectrum-summary")).to_contain_text("Envelope spectrum · 0–500 Hz")
        assert page.locator("#band-comparison progress").count()==8
        assert page.locator("#regime-current progress").count()==4
        expect(page.locator("#regime-current")).to_contain_text("Shared rig score")
        page.screenshot(path=out/"condition-replay.png",full_page=True)
        page.get_by_role("button",name="Previous snapshot").click()
        assert page.locator("#index").inner_text()=="179 / 180"
        page.locator(".channel").nth(1).click()
        assert page.locator(".channel").nth(1).get_attribute("aria-pressed")=="true"
        page.locator("#cursor").fill("10")
        assert page.locator("#index").inner_text()=="11 / 180"
        page.get_by_role("button",name="Play replay").click()
        page.wait_for_timeout(600)
        page.get_by_role("button",name="Pause replay").click()
        assert int(page.locator("#cursor").input_value())>10
        for width in (320,390,768,1440):
            page.set_viewport_size({"width":width,"height":900})
            page.wait_for_timeout(180)
            page.locator("#wave svg").wait_for()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
            if width<=390:
                assert int(page.locator("#trend svg").get_attribute("viewBox").split()[2])<400
            if width==390:
                page.locator("#wave svg").wait_for()
                page.screenshot(path=out/"mobile.png",full_page=True)
        page.get_by_role("navigation",name="Application pages").get_by_text("Research record").click()
        page.locator("#research-body").wait_for()
        assert "984" in page.locator("#source-metrics").inner_text()
        assert page.locator("#alerts tr").count()==4
        assert "440" in page.locator("#alerts tr").first.inner_text()
        assert page.locator("#run-inventory tr").count()==3
        assert page.locator("#ml-results tr").count()==4
        assert page.locator("#topology-results tr").count()==4
        assert page.locator("#regime-results tr").count()==16
        assert page.locator("#transfer-results tr").count()==3
        assert page.locator("#coverage-results tr").count()==4
        assert page.locator("#quality-results tr").count()==3
        assert page.locator("#endpoint-results tr").count()==4
        expect(page.locator("#endpoint-results tr").nth(2)).to_contain_text("6.08×")
        expect(page.locator("#coverage-results tr").first).to_contain_text("35.1%")
        page.locator("#coverage-level").select_option("0.95")
        assert page.locator("#coverage-results tr").count()==4
        page.locator("#coverage-level").select_option("0.9")
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=out/"research-record.png",full_page=True)
        page.set_viewport_size({"width":390,"height":900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=out/"research-mobile.png",full_page=True)
        for width in (320,768):
            page.set_viewport_size({"width":width,"height":900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size({"width":390,"height":900})
        page.get_by_role("navigation",name="Application pages").get_by_text("Condition replay").click()
        page.locator("#wave svg").wait_for()
        assert "revealed at the end" in page.locator("#forecast").inner_text()
        page.get_by_role("navigation",name="Application pages").get_by_text("Policy lab").click()
        page.locator("#policy-table tr").first.wait_for()
        assert page.locator("#policy-table tr").count()==24
        page.locator("#method").select_option("rms_only")
        page.locator("#threshold").select_option("8")
        page.locator("#inspection_cost").fill("250")
        page.get_by_role("button",name="Evaluate scenario").click()
        expect(page.locator("#selection")).to_contain_text("RMS only / 8")
        assert page.locator(".selected-policy").count()==1
        assert page.locator("#policy-comparison progress").count()==6
        page.locator("#grid-filter").select_option("rms_only")
        assert page.locator("#policy-table tr").count()==12
        page.locator("#grid-filter").select_option("all")
        assert page.locator("#policy-table tr").count()==24
        page.set_viewport_size({"width":1440,"height":1000})
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=out/"policy-lab.png",full_page=True)
        with page.expect_download() as download:
            page.get_by_role("button",name="Export scenario JSON").click()
        import json
        scenario=json.loads(Path(download.value.path()).read_text())
        assert scenario["assumptions"]["inspection_cost"]==250
        assert scenario["selected"]["method"]=="rms_only"
        page.locator("#inspection_cost").fill("300")
        assert page.locator("#export").is_disabled()
        page.get_by_role("button",name="Evaluate scenario").click()
        expect(page.locator("#export")).to_be_enabled()
        page.set_viewport_size({"width":390,"height":900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=out/"policy-mobile.png",full_page=True)
        table=page.get_by_role("region",name="Policy comparison table")
        table.focus()
        assert table.evaluate("e => e === document.activeElement")
        assert table.evaluate("e => e.scrollWidth > e.clientWidth")
        for width in (320,768):
            page.set_viewport_size({"width":width,"height":900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors,errors
        assert not external,external
        browser.close()
    print("Browser replay, trace, channel selection, playback, four widths and network boundaries passed")
finally:
    server.terminate();server.wait(timeout=10)
