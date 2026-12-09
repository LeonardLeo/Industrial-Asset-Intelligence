"""Recorded-mode browser regression; no screenshots, exports or per-record logs."""
import subprocess,sys,time,urllib.request
from playwright.sync_api import sync_playwright,expect
server=subprocess.Popen([sys.executable,"-m","asset_intelligence.server","--local-ims","runs/ims-replay"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    for _ in range(80):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/") as r:
                if r.status==200:break
        except OSError:time.sleep(.25)
    with sync_playwright() as pw:
        b=pw.chromium.launch();p=b.new_page(viewport={"width":1440,"height":900})
        errors=[];external=[]
        p.on("pageerror",lambda e:errors.append(type(e).__name__))
        p.on("request",lambda r:external.append(True) if not r.url.startswith("http://127.0.0.1:8000/") else None)
        p.goto("http://127.0.0.1:8000/")
        p.locator("#wave svg").wait_for()
        expect(p.locator("#mode-label")).to_have_text("LOCAL IMS TEST 2")
        expect(p.locator("#index")).to_have_text("1 / 984")
        expect(p.locator("#regime-current")).to_contain_text("scores withheld")
        p.locator("#cursor").fill("500")
        p.locator(".channel").nth(2).click()
        p.locator("#spectrum-mode").select_option("envelope_spectrum")
        p.locator("#frequency-range").select_option("500")
        expect(p.locator("#spectrum-summary")).to_contain_text("Envelope spectrum · 0–500 Hz")
        assert p.locator("#regime-current progress").count()==4
        p.locator("#latest").click()
        expect(p.locator("#index")).to_have_text("984 / 984")
        expect(p.locator("#elapsed")).to_contain_text("One-hour targets")
        for w in (320,390,768,1440):
            p.set_viewport_size({"width":w,"height":900});p.wait_for_timeout(180);p.locator("#wave svg").wait_for()
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        p.get_by_role("navigation",name="Application pages").get_by_text("Policy lab").click()
        p.locator("#policy-table tr").first.wait_for()
        expect(p.locator("#policy-mode")).to_have_text("LOCAL IMS TEST 2")
        assert p.locator("#policy-table tr").count()==24
        p.locator("#asset").select_option("CH-04")
        p.get_by_role("button",name="Evaluate scenario").click()
        expect(p.locator("#selection")).to_contain_text("CH-04")
        assert not errors and not external
        b.close()
    print("Recorded mode: trace, spectrum, channel, chronology, policy, four widths and local network boundaries passed")
finally:server.terminate();server.wait(timeout=10)
