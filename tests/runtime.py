#!/usr/bin/env python3
"""
Runtime smoke test cho Hệ Mặt Trời 3D — chạy trang thật trong Chromium headless,
bắt lỗi JS, và kiểm tra các tính năng chính (tour, quiz, so sánh kích thước, i18n).

Cách chạy local (cần Python + Playwright):
    python3 -m pip install --break-system-packages playwright
    python3 -m playwright install --with-deps chromium
    bash download-assets.sh            # đảm bảo assets/ đầy đủ
    python3 tests/runtime.py

Thoát mã 0 = đạt, khác 0 = có lỗi (dùng cho CI).
"""
import http.server, socketserver, threading, functools, os, sys, time
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Cảnh báo nhiễu của WebGL phần mềm trong môi trường headless — bỏ qua.
NOISE = ("SwiftShader", "Automatic fallback", "GroupMarkerNotSet",
         "fallback to software", "deprecated", "Failed to load resource")


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):  # im lặng để output CI sạch
        pass


class ReuseServer(socketserver.TCPServer):
    allow_reuse_address = True  # phải là class attr để có hiệu lực trước khi bind


def serve():
    handler = functools.partial(QuietHandler, directory=ROOT)
    httpd = ReuseServer(("127.0.0.1", 0), handler)  # port 0 = OS chọn cổng trống
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def main():
    httpd, port = serve()
    url = f"http://127.0.0.1:{port}/index.html"
    time.sleep(0.5)
    errors, console_err, checks = [], [], []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=[
            "--use-gl=angle", "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: console_err.append(m.text) if m.type == "error" else None)
        page.goto(url, wait_until="load", timeout=30000)
        page.wait_for_timeout(2500)

        check("WebGL renders (no fallback)",
              page.eval_on_selector("#nowebgl", "e=>getComputedStyle(e).display") == "none")
        check("loading screen hidden", "hide" in (page.get_attribute("#loader", "class") or ""))
        check("default body = Sun", (page.text_content("#ipName") or "").strip() in ("Mặt Trời", "Sun"))
        check("fun fact shown", page.eval_on_selector("#ipFun", "e=>e.textContent.length>0"))
        nrows = page.eval_on_selector_all("#bodyList .body-row", "els=>els.length")
        check("dwarf planets added (>=26 bodies)", nrows >= 26, f"{nrows} rows")

        # Mô hình đúng khoa học: chiều bay, trục nghiêng, vị trí theo ngày, chòm sao, ảnh
        sim = page.evaluate("""async () => {
            const V = THREE.Vector3, B = __solar.bodies, I = __solar.byId;
            const set = v => { const e = document.getElementById('spd'); e.value = v; e.dispatchEvent(new Event('input')); };
            const local = b => b.pivot.position.clone();
            const cross = (a, b) => a.z*b.x - a.x*b.z;           // > 0: ngược chiều kim đồng hồ nhìn từ +Y
            const step = async () => { const a = B.filter(b => b.orbit).map(local); await new Promise(r => setTimeout(r, 400));
                return Object.fromEntries(B.filter(b => b.orbit).map((b, i) => [b.id, cross(a[i], local(b))])); };
            const earth0 = startAngle('earth', 365.25) * 180/Math.PI;   // vị trí lúc mở trang (mô phỏng chưa chạy)
            set(1); const m = await step(); set(200); const p = await step();
            document.getElementById('playBtn').click(); await new Promise(r => setTimeout(r, 100));
            const w = () => I.moon.mesh.getWorldPosition(new V()); const w0 = w(); await new Promise(r => setTimeout(r, 400));
            const pausedMove = w().distanceTo(w0); document.getElementById('playBtn').click(); set(10);
            const now = new Date(), y = now.getUTCFullYear(), eq = Date.UTC(y, 8, 23) > now ? Date.UTC(y-1, 8, 23) : Date.UTC(y, 8, 23);
            const expect = (now - eq)/86400000*0.98565; let err = ((earth0 - expect) % 360 + 540) % 360 - 180;
            const tiltOf = id => { const up = new V(0,1,0).applyQuaternion(I[id].mesh.getWorldQuaternion(new THREE.Quaternion())); return Math.acos(up.y)*180/Math.PI; };
            const star = (id, i) => CONST.find(c => c.id === id).stars[i];
            return {planetsWrong: B.filter(b => b.orbit && !b.parent && !((b.period < 1000 ? m : p)[b.id] > 0)).map(b => b.id),
                    moonCcw: m.moon > 0, tritonBack: m.triton < 0, pausedMove, earthErr: err,
                    uranus: tiltOf('uranus'), earthTilt: tiltOf('earth'),
                    leo: star('leo',0)[0] > star('leo',7)[0], scorpius: star('scorpius',10)[0] < star('scorpius',3)[0], orionBelt: star('orion',4)[1] > star('orion',2)[1],
                    moonPhoto: B.filter(b => b.tex === 'moon.jpg').map(b => b.id)};
        }""")
        check("all planets orbit counter-clockwise (seen from north)", not sim["planetsWrong"], str(sim["planetsWrong"]))
        check("Moon orbits forwards, Triton backwards", sim["moonCcw"] and sim["tritonBack"])
        check("pause stops the moons", sim["pausedMove"] < 1e-6, str(sim["pausedMove"]))
        check("Earth is where it should be today", abs(sim["earthErr"]) < 4, f"{sim['earthErr']:.1f} deg off")
        check("Uranus lies on its side, Earth tilts 23.4 deg", abs(sim["uranus"] - 97.8) < 0.5 and abs(sim["earthTilt"] - 23.4) < 0.5)
        check("constellations are not mirrored", sim["leo"] and sim["scorpius"] and sim["orionBelt"])
        check("only the Moon uses the Moon's picture", sim["moonPhoto"] == ["moon"], str(sim["moonPhoto"]))

        # Compare mode
        page.click("#compareBtn"); page.wait_for_timeout(900)
        check("compare caption on", "on" in (page.get_attribute("#compareCap", "class") or ""))
        check("compare button active", "active" in (page.get_attribute("#compareBtn", "class") or ""))
        check("compare aria-pressed true", page.get_attribute("#compareBtn", "aria-pressed") == "true")
        page.click("#compareBtn"); page.wait_for_timeout(500)
        check("compare exits cleanly", "on" not in (page.get_attribute("#compareCap", "class") or ""))
        check("compare aria-pressed false", page.get_attribute("#compareBtn", "aria-pressed") == "false")

        # Real-distance mode
        page.click("#distanceBtn"); page.wait_for_timeout(900)
        check("distance caption on", "on" in (page.get_attribute("#distanceCap", "class") or ""))
        check("distance aria-pressed true", page.get_attribute("#distanceBtn", "aria-pressed") == "true")
        # switching to compare must turn distance off (mutually exclusive)
        page.click("#compareBtn"); page.wait_for_timeout(600)
        check("compare turns distance off", "on" not in (page.get_attribute("#distanceCap", "class") or "")
              and "on" in (page.get_attribute("#compareCap", "class") or ""))
        page.click("#compareBtn"); page.wait_for_timeout(400)

        # Tour
        page.click("#tourStartBtn"); page.wait_for_timeout(800)
        check("tour bar visible",
              page.eval_on_selector("#tourBar", "e=>getComputedStyle(e).display") != "none")
        p0 = page.text_content("#tourPos")
        check("tour starts at the Sun, not counted as a planet", p0 == "Mặt Trời", p0)
        page.click("#tourNext"); page.wait_for_timeout(400)
        check("tour advances", page.text_content("#tourPos") != p0, f"{p0} -> {page.text_content('#tourPos')}")
        seen = [page.text_content("#tourPos")]
        for _ in range(12):
            page.click("#tourNext"); seen.append(page.text_content("#tourPos"))
        check("tour counts 8 planets then 5 dwarf planets",
              seen == [f"Hành tinh {i}/8" for i in range(1, 9)] + [f"Hành tinh lùn {i}/5" for i in range(1, 6)], str(seen))
        page.click("#tourExit"); page.wait_for_timeout(300)

        # Lời văn cho bé: mô tả ngắn, đủ hai ngôn ngữ
        long = page.evaluate("""() => ['vi','en'].flatMap(l => DATA.flatMap(d => [d, ...(d.moons || [])]).filter(d => {
            const x = I18N[l].bodies[d.id].desc; return !x || x.length > 220 || !FUN[l][d.id]; }).map(d => l + ':' + d.id))""")
        check("descriptions are kid-length in both languages", not long, str(long))

        # Body type labels: 8 planets vs 5 dwarf planets
        heads = page.eval_on_selector_all("#bodyList .body-group", "els=>els.map(e=>e.textContent)")
        check("body list grouped by type", heads == ["NGÔI SAO", "8 HÀNH TINH", "5 HÀNH TINH LÙN"], str(heads))
        kinds = page.evaluate("""() => [...document.querySelectorAll('#bodyList .body-row')].map(r => {
            r.click(); return document.getElementById('ipKind').textContent; })""")
        check("info panel labels every body's type", len(kinds) == 26
              and sum("Hành tinh thứ" in k for k in kinds) == 8
              and sum("Hành tinh lùn" in k for k in kinds) == 5
              and sum("Mặt trăng (vệ tinh) của" in k for k in kinds) == 12, str(kinds))

        # Quiz: setup screen -> begin -> play through -> result + high score
        page.click("#quizStartBtn"); page.wait_for_timeout(400)
        check("quiz setup overlay shown", "on" in (page.get_attribute("#quizSetup", "class") or ""))
        page.click('#topicChips .chip[data-topic="dwarf"]'); page.wait_for_timeout(150)
        check("dwarf topic chip activates",
              "active" in (page.get_attribute('#topicChips .chip[data-topic="dwarf"]', "class") or ""))
        page.click('#topicChips .chip[data-topic="size"]'); page.wait_for_timeout(150)
        check("topic chip activates",
              "active" in (page.get_attribute('#topicChips .chip[data-topic="size"]', "class") or ""))
        page.click("#quizBegin"); page.wait_for_timeout(500)
        check("quiz bar visible",
              page.eval_on_selector("#quizBar", "e=>getComputedStyle(e).display") != "none")
        check("quiz has question", len((page.text_content("#quizQ") or "").strip()) > 0)
        page.eval_on_selector_all("#bodyList .body-row", "els=>els[2] && els[2].click()")
        page.wait_for_timeout(700)
        check("quiz gives feedback", len((page.text_content("#quizFb") or "").strip()) > 0)
        # play to completion (answer each question by clicking a body)
        for _ in range(12):
            if "on" in (page.get_attribute("#quizResult", "class") or ""):
                break
            page.eval_on_selector_all("#bodyList .body-row", "els=>els[2] && els[2].click()")
            page.wait_for_timeout(2200)
        check("quiz reaches result", "on" in (page.get_attribute("#quizResult", "class") or ""))
        check("high score line shown", len((page.text_content("#quizRecord") or "").strip()) > 0)
        page.click("#quizClose"); page.wait_for_timeout(300)

        # Timed quiz mode
        page.click("#quizStartBtn"); page.wait_for_timeout(300)
        page.click('#modeChips .chip[data-timed="1"]'); page.wait_for_timeout(150)
        check("timed mode chip activates",
              "active" in (page.get_attribute('#modeChips .chip[data-timed="1"]', "class") or ""))
        page.click('#topicChips .chip[data-topic="all"]'); page.wait_for_timeout(100)
        page.click("#quizBegin"); page.wait_for_timeout(500)
        check("countdown timer visible in timed mode",
              page.eval_on_selector("#quizTimer", "e=>getComputedStyle(e).display") != "none")
        check("countdown shows seconds", "s" in (page.text_content("#quizTimer") or ""),
              page.text_content("#quizTimer"))
        page.click("#quizExit"); page.wait_for_timeout(200)
        check("timer hidden after exiting quiz",
              page.eval_on_selector("#quizTimer", "e=>getComputedStyle(e).display") == "none")

        # Accessibility
        check("canvas is focusable application", page.get_attribute("#space", "role") == "application"
              and page.get_attribute("#space", "tabindex") == "0")
        check("live region announces", len((page.text_content("#srLive") or "").strip()) > 0)
        page.click("#quizStartBtn"); page.wait_for_timeout(300)
        page.keyboard.press("Escape"); page.wait_for_timeout(300)
        check("Escape closes overlay", "on" not in (page.get_attribute("#quizSetup", "class") or ""))

        # i18n toggle
        before = page.text_content("#uiTitle")
        page.click("#langBtn"); page.wait_for_timeout(400)
        after = page.text_content("#uiTitle")
        check("language toggles", before != after, f"{before} -> {after}")

        # Sound: default MUTED on open (the user's fix), toggle works
        check("default muted on open", page.get_attribute("#musicBtn", "aria-pressed") == "false")
        page.click("#musicBtn"); page.wait_for_timeout(200)
        check("sound toggles on", page.get_attribute("#musicBtn", "aria-pressed") == "true")
        # Narration via pre-generated audio file (device-independent Vietnamese)
        page.check("#cbNarrate"); page.wait_for_timeout(200)
        page.eval_on_selector_all("#bodyList .body-row", "els=>els[3] && els[3].click()")
        page.wait_for_timeout(500)
        check("narration toggle works without crash", len((page.text_content("#ipName") or "").strip()) > 0)
        r = page.request.get(f"http://127.0.0.1:{port}/assets/narration/vi/earth.mp3")
        check("vi narration audio file served", r.status == 200, f"status {r.status}")
        page.uncheck("#cbNarrate"); page.click("#musicBtn"); page.wait_for_timeout(150)

        # Weight-on-planets calculator
        page.click("#weightBtn"); page.wait_for_timeout(300)
        check("weight panel opens", "on" in (page.get_attribute("#weightPanel", "class") or ""))
        page.fill("#weightInput", "100"); page.wait_for_timeout(200)
        rows = page.eval_on_selector_all("#weightList .wrow", "els=>els.length")
        check("weight list populated (incl. dwarf planets)", rows >= 15, f"{rows} rows")
        wtxt = page.text_content("#weightList") or ""
        check("weight computed (100kg -> Sun 2800)", "2800" in wtxt, wtxt[:60])
        check("weight includes a dwarf planet (Ceres)", ("Ceres" in wtxt), wtxt[:80])
        page.click("#weightClose"); page.wait_for_timeout(150)

        # Moon phases & eclipses mini-scene
        page.click("#compareBtn"); page.wait_for_timeout(500)   # turn on a background mode first
        page.click("#phaseBtn"); page.wait_for_timeout(400)
        check("phase panel opens", "on" in (page.get_attribute("#phasePanel", "class") or ""))
        check("opening phase closes compare mode",
              "active" not in (page.get_attribute("#compareBtn", "class") or ""))
        check("phase readout shows a phase name", len((page.text_content("#phaseName") or "").strip()) > 0)
        # Full Moon (180°) -> lunar eclipse event
        page.eval_on_selector("#phaseSlider", "el=>{el.value=180; el.dispatchEvent(new Event('input',{bubbles:true}));}")
        page.wait_for_timeout(200)
        check("full moon -> lunar eclipse event", "🔴" in (page.text_content("#phaseEvent") or ""),
              page.text_content("#phaseEvent"))
        # New Moon (0°) -> solar eclipse event
        page.eval_on_selector("#phaseSlider", "el=>{el.value=0; el.dispatchEvent(new Event('input',{bubbles:true}));}")
        page.wait_for_timeout(200)
        check("new moon -> solar eclipse event", "🌑" in (page.text_content("#phaseEvent") or ""),
              page.text_content("#phaseEvent"))
        # Escape closes the phase overlay
        page.keyboard.press("Escape"); page.wait_for_timeout(300)
        check("Escape closes phase overlay", "on" not in (page.get_attribute("#phasePanel", "class") or ""))

        # Day/night & seasons mini-scene
        page.click("#seasonBtn"); page.wait_for_timeout(400)
        check("season panel opens", "on" in (page.get_attribute("#seasonPanel", "class") or ""))
        check("season readout shows a season", len((page.text_content("#seasonName") or "").strip()) > 0)
        page.eval_on_selector("#seasonSlider", "el=>{el.value=180; el.dispatchEvent(new Event('input',{bubbles:true}));}")
        page.wait_for_timeout(150)
        sn = page.text_content("#seasonName") or ""
        check("orbit 180° -> Winter (N)", ("Winter" in sn) or ("Đông" in sn), sn)
        page.eval_on_selector("#seasonSlider", "el=>{el.value=0; el.dispatchEvent(new Event('input',{bubbles:true}));}")
        page.wait_for_timeout(150)
        sn = page.text_content("#seasonName") or ""
        check("orbit 0° -> Summer (N)", ("Summer" in sn) or ("Hè" in sn), sn)
        page.keyboard.press("Escape"); page.wait_for_timeout(300)
        check("Escape closes season overlay", "on" not in (page.get_attribute("#seasonPanel", "class") or ""))

        # Constellations mode
        page.click("#constBtn"); page.wait_for_timeout(700)
        check("constellation caption on", "on" in (page.get_attribute("#constCap", "class") or ""))
        check("constellation button active", "active" in (page.get_attribute("#constBtn", "class") or ""))
        n_const = page.eval_on_selector_all(".const-label", "els=>els.length")
        check("6 constellation labels present", n_const == 6, f"{n_const} labels")
        vis = page.eval_on_selector_all(".const-label", "els=>els.filter(e=>getComputedStyle(e).display!=='none').length")
        check("constellation labels visible", vis >= 1, f"{vis} visible")
        # mutual exclusivity: switching to compare turns constellations off
        page.click("#compareBtn"); page.wait_for_timeout(500)
        check("compare turns constellations off",
              "on" not in (page.get_attribute("#constCap", "class") or "")
              and "active" not in (page.get_attribute("#constBtn", "class") or ""))
        page.click("#compareBtn"); page.wait_for_timeout(300)

        # Body search filter (accent-insensitive, matches vi OR en names)
        total = page.eval_on_selector_all("#bodyList .body-row", "els=>els.length")
        page.fill("#bodySearch", "sao hoa"); page.wait_for_timeout(200)
        vis = page.eval_on_selector_all("#bodyList .body-row", "els=>els.filter(e=>getComputedStyle(e).display!=='none').length")
        check("search narrows the body list", 0 < vis < total, f"{vis}/{total} visible")
        names = page.eval_on_selector_all("#bodyList .body-row",
            "els=>els.filter(e=>getComputedStyle(e).display!=='none').map(e=>e.textContent)")
        check("accent-insensitive match (Sao Hỏa/Mars)",
              any(("Hỏa" in n) or ("Mars" in n) for n in names), str(names))
        page.fill("#bodySearch", ""); page.wait_for_timeout(200)
        vis2 = page.eval_on_selector_all("#bodyList .body-row", "els=>els.filter(e=>getComputedStyle(e).display!=='none').length")
        check("clearing search restores full list", vis2 == total, f"{vis2}/{total}")

        # Deep-link: state reflected in URL + loadable from URL
        check("URL has deep-link params", "body=" in page.url and "lang=" in page.url, page.url)
        page2 = browser.new_page(viewport={"width": 1100, "height": 700})
        page2.on("pageerror", lambda e: errors.append("page2: " + str(e)))
        page2.goto(f"http://127.0.0.1:{port}/index.html?body=mars&lang=en", wait_until="load", timeout=30000)
        page2.wait_for_timeout(2000)
        check("deep-link selects body", (page2.text_content("#ipName") or "").strip() == "Mars",
              page2.text_content("#ipName"))
        check("deep-link sets language", (page2.text_content("#uiTitle") or "").strip() == "SOLAR SYSTEM")
        page2.goto(f"http://127.0.0.1:{port}/index.html?body=pluto&lang=vi", wait_until="load", timeout=30000)
        page2.wait_for_timeout(2000)
        check("dwarf planet selectable (Pluto)", (page2.text_content("#ipName") or "").strip() == "Sao Diêm Vương",
              page2.text_content("#ipName"))
        page2.close()

        # Info panel must not sit under the corner buttons (tablet-size screens)
        overlaps = """() => {
            const hit = (a,b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
            const btns = ['shareBtn','langBtn','musicBtn'].map(i => document.getElementById(i).getBoundingClientRect());
            return ['ipName','ipClose'].filter(i => btns.some(b => hit(b, document.getElementById(i).getBoundingClientRect())));
        }"""
        page3 = browser.new_page(viewport={"width": 1024, "height": 768})
        page3.on("pageerror", lambda e: errors.append("page3: " + str(e)))
        page3.goto(f"http://127.0.0.1:{port}/index.html?body=pluto&lang=vi", wait_until="load", timeout=30000)
        page3.wait_for_timeout(1500)
        hidden = page3.evaluate(overlaps)
        check("corner buttons don't cover info title/close (1024x768)", not hidden, str(hidden))
        page3.set_viewport_size({"width": 1024, "height": 400}); page3.wait_for_timeout(200)
        page3.eval_on_selector("#infoPanel", "e=>{e.scrollTop = e.scrollHeight;}")
        # nội dung cuộn bị cắt tại mép trong của viền (clientTop) -> mép đó phải nằm dưới các nút.
        # Không dùng elementsFromPoint: nó liệt kê cả phần chữ đã bị cắt.
        clip = page3.evaluate("""() => {
            const e = document.getElementById('infoPanel');
            return {scrolled: e.scrollTop, overflow: getComputedStyle(e).overflowY,
                    textTop: e.getBoundingClientRect().top + e.clientTop,
                    btnBottom: Math.max(...['shareBtn','langBtn','musicBtn'].map(i => document.getElementById(i).getBoundingClientRect().bottom))};
        }""")
        check("scrolled info text stays below corner buttons", clip["scrolled"] > 0
              and clip["overflow"] == "auto" and clip["textTop"] >= clip["btnBottom"], str(clip))
        page3.set_viewport_size({"width": 1024, "height": 768}); page3.wait_for_timeout(200)
        page3.eval_on_selector("#infoPanel", "e=>{e.scrollTop = 0;}")
        r = page3.evaluate("""() => { const r = document.getElementById('ipClose').getBoundingClientRect();
            return [r.left + r.width/2, r.top + r.height/2]; }""")
        page3.mouse.click(r[0], r[1]); page3.wait_for_timeout(200)
        check("info panel close button is clickable",
              page3.eval_on_selector("#infoPanel", "e=>getComputedStyle(e).display") == "none")
        page3.close()

        # Phone: info panel is a bottom sheet, opened by picking a body
        page4 = browser.new_page(viewport={"width": 375, "height": 812})
        page4.on("pageerror", lambda e: errors.append("page4: " + str(e)))
        page4.goto(f"http://127.0.0.1:{port}/index.html?lang=vi", wait_until="load", timeout=30000)
        page4.wait_for_timeout(1500)
        shown = lambda: page4.eval_on_selector("#infoPanel", "e=>getComputedStyle(e).display") != "none"
        pick = lambda i: (page4.eval_on_selector_all("#bodyList .body-row", f"els=>els[{i}].click()"),
                          page4.wait_for_timeout(300))
        check("phone: info panel closed on load", not shown())
        page4.click("#menuBtn"); page4.wait_for_timeout(400)
        pick(3)
        check("phone: picking a body shows info panel", shown()
              and len((page4.text_content("#ipDesc") or "").strip()) > 0)
        # đợi sidebar trượt hẳn ra ngoài (máy CI chậm có thể mất hơn 1 giây) rồi mới đo
        try:
            page4.wait_for_function("() => document.getElementById('panel').getBoundingClientRect().right <= 0", timeout=10000)
        except PlaywrightTimeout:
            pass  # check bên dưới sẽ báo FAIL kèm phần tử đang che
        center = page4.evaluate("() => { const e = document.elementFromPoint(innerWidth/2, innerHeight/2); return e.id || e.className || e.tagName; }")
        check("phone: info panel leaves the planet visible", center == "space", center)
        page4.click("#ipClose"); page4.wait_for_timeout(200)
        check("phone: info panel closes", not shown())
        page4.click("#langBtn"); page4.wait_for_timeout(300)
        check("phone: language switch keeps panel closed", not shown())
        page4.eval_on_selector("#tourStartBtn", "e=>e.click()"); page4.wait_for_timeout(400)
        check("phone: tour bar and info panel don't overlap", shown() and page4.evaluate("""() => {
            const a = document.getElementById('tourBar').getBoundingClientRect();
            const b = document.getElementById('infoPanel').getBoundingClientRect();
            return a.height > 0 && a.bottom <= b.top; }"""))
        page4.click("#tourExit")
        page4.eval_on_selector("#quizStartBtn", "e=>e.click()"); page4.wait_for_timeout(200)
        page4.click("#quizBegin"); page4.wait_for_timeout(200)
        pick(3)
        check("phone: info panel stays out of the way during quiz", not shown())
        page4.close()

        browser.close()

    httpd.shutdown()

    filt = [c for c in console_err if not any(n in c for n in NOISE)]
    check("no uncaught JS errors", not errors, "; ".join(errors))
    check("no console errors", not filt, "; ".join(filt))

    print("=== RUNTIME TEST ===")
    failed = 0
    for name, ok, detail in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))
        if not ok:
            failed += 1
    print(f"\n{len(checks)-failed}/{len(checks)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
