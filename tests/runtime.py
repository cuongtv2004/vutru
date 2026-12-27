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
import http.server, socketserver, subprocess, threading, functools, os, sys, time
from concurrent.futures import ThreadPoolExecutor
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


PARTS = ("main", "views", "quiz", "phone")   # các phần độc lập, chạy song song cho nhanh


def run_part(part):
    httpd, port = serve()
    url = f"http://127.0.0.1:{port}/index.html"
    time.sleep(0.5)
    errors, console_err, checks = [], [], []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))

    with sync_playwright() as p:
        # TEST_CHANNEL=chrome: dùng Chrome có sẵn trên máy thay vì Chromium của Playwright
        browser = p.chromium.launch(headless=True, channel=os.environ.get("TEST_CHANNEL") or None, args=[
            "--use-gl=angle", "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        if part == "main":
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
                const step = async () => { const a = B.filter(b => b.orbit).map(local), t0 = performance.now(), M = I.mercury.pivot.position.clone();
                    do await new Promise(r => setTimeout(r, 200)); while (M.distanceTo(I.mercury.pivot.position) === 0 && performance.now() - t0 < 10000);   // máy bận: đợi tới khi có khung hình mới
                    return Object.fromEntries(B.filter(b => b.orbit).map((b, i) => [b.id, cross(a[i], local(b))])); };
                const earth0 = startAngle('earth', 365.25) * 180/Math.PI;   // vị trí lúc mở trang (mô phỏng chưa chạy)
                set(1); const m = await step(); set(200); const p = await step();
                document.getElementById('playBtn').click(); await new Promise(r => setTimeout(r, 100));
                const w = () => I.moon.mesh.getWorldPosition(new V()); const w0 = w(); await new Promise(r => setTimeout(r, 400));
                const pausedMove = w().distanceTo(w0); document.getElementById('playBtn').click(); set(10);
                const now = new Date(), y = now.getUTCFullYear(), eq = Date.UTC(y, 8, 23) > now ? Date.UTC(y-1, 8, 23) : Date.UTC(y, 8, 23);
                const expect = (now - eq)/86400000*0.98565; let err = ((earth0 - expect) % 360 + 540) % 360 - 180;
                const tiltOf = id => { const up = new V(0,1,0).applyQuaternion(I[id].mesh.getWorldQuaternion(new THREE.Quaternion())); return Math.acos(up.y)*180/Math.PI; };
                return {planetsWrong: B.filter(b => b.orbit && !b.parent && !((b.period < 1000 ? m : p)[b.id] > 0)).map(b => b.id),
                        moonCcw: m.moon > 0, tritonBack: m.triton < 0, pausedMove, earthErr: err,
                        uranus: tiltOf('uranus'), earthTilt: tiltOf('earth'),
                        moonPhoto: B.filter(b => b.tex === 'moon.jpg').map(b => b.id)};
            }""")
            check("all planets orbit counter-clockwise (seen from north)", not sim["planetsWrong"], str(sim["planetsWrong"]))
            check("Moon orbits forwards, Triton backwards", sim["moonCcw"] and sim["tritonBack"])
            check("pause stops the moons", sim["pausedMove"] < 1e-6, str(sim["pausedMove"]))
            check("Earth is where it should be today", abs(sim["earthErr"]) < 4, f"{sim['earthErr']:.1f} deg off")
            check("Uranus lies on its side, Earth tilts 23.4 deg", abs(sim["uranus"] - 97.8) < 0.5 and abs(sim["earthTilt"] - 23.4) < 0.5)
            # Bầu trời đêm: các mốc đã đối chiếu với PyEphem (sai số < 0,5 độ)
            sky = page.evaluate("""() => {
                const C = SKY_CITIES, at = (ra, dec, date, h, c) => skyAltAz(skyVec(ra, dec, skyLst(skyMs(date, h), c.lon), c.lat));
                const pole = Object.values(C).map(c => { const p = at(37.95, 89.26, '2026-12-27', 20, c); return Math.max(Math.abs(p.alt - c.lat), Math.min(p.az, 360 - p.az)); });
                const reg = at(152.1, 11.97, '2027-04-15', 21, C.hanoi), den = at(177.3, 14.57, '2027-04-15', 21, C.hanoi);
                const w = (id, date, h) => skyWhere(id, skyMs(date, h), C.hanoi);
                return {pole: Math.max(...pole), leoOk: reg.az > den.az, tau: w('Tau', '2026-12-27', 20), sco: w('Sco', '2026-12-27', 20), scoJun: w('Sco', '2027-06-15', 21),
                        zodiac: SKY.filter(c => c.zodiac).length, figs: SKY.every(c => SKY_FIGS[c.id] && c.vi.length === 2 && c.en.length === 2),
                        sun: at(...sunRaDec(skyMs('2027-06-21', 12)), '2027-06-21', 12, C.hanoi).alt}; }""")
            check("North Star sits due north, as high as the latitude", sky["pole"] < 1.2, f"{sky['pole']:.2f} deg")
            check("winter evening in Hanoi: Taurus high in the east, Scorpius down", sky["tau"]["alt"] > 45 and 60 < sky["tau"]["az"] < 120 and sky["sco"]["alt"] < 0, str(sky["tau"]))
            check("June evening in Hanoi: Scorpius in the south-east", sky["scoJun"]["alt"] > 20 and 135 < sky["scoJun"]["az"] < 180, str(sky["scoJun"]))
            check("sky is not mirrored, Sun is up at noon", sky["leoOk"] and sky["sun"] > 80)
            check("all 12 zodiac constellations have figures and names", sky["zodiac"] == 12 and sky["figs"])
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
            intro = [page.text_content("#ipName"), page.text_content("#ipDesc") or "", page.text_content("#ipStats")]
            check("tour explains what a planet is", intro[0] == "Hành tinh là gì?" and "bay quanh Mặt Trời" in intro[1] and intro[2] == "", str(intro))
            page.click("#langBtn"); en = page.text_content("#ipName"); page.click("#langBtn")
            check("tour explanation follows the language", en == "What is a planet?" and page.text_content("#ipName") == "Hành tinh là gì?", en)
            for _ in range(8):
                page.click("#tourNext"); seen.append(page.text_content("#tourPos"))
            check("tour visits exactly the 8 planets after the explanation",
                  seen == ["Hành tinh là gì?"] + [f"Hành tinh {i}/8" for i in range(1, 9)], str(seen))
            page.click("#tourNext"); page.wait_for_timeout(300)
            check("tour ends with a congratulation", page.eval_on_selector("#tourBar", "e=>getComputedStyle(e).display") == "none"
                  and "8 hành tinh" in (page.text_content("#toast") or ""), page.text_content("#toast"))
            for lang in ("vi", "en"):
                r = page.request.get(f"http://127.0.0.1:{port}/assets/narration/{lang}/planets.mp3")
                check(f"tour explanation has narration audio ({lang})", r.status == 200, f"status {r.status}")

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
            check("night sky panel on", "on" in (page.get_attribute("#skyPanel", "class") or ""))
            check("constellation button active", "active" in (page.get_attribute("#constBtn", "class") or ""))
            n_const = page.eval_on_selector_all(".const-label", "els=>els.length")
            check("16 constellation labels present", n_const == 16, f"{n_const} labels")
            vis = page.eval_on_selector_all(".const-label", "els=>els.filter(e=>getComputedStyle(e).display!=='none').length")
            check("constellation labels visible", vis >= 1, f"{vis} visible")
            page.wait_for_function("() => !__sky.state.moving", timeout=20000)
            page.evaluate("() => __sky.set({city:'hanoi', date:'2026-12-27', hour:20, sel:'Tau'})")
            check("night sky: guidance tells which way to face", all(x in (page.text_content("#skyInfo") or "") for x in ("Kim Ngưu", "Taurus")) or
                  any(x in (page.text_content("#skyInfo") or "") for x in ("hướng đông", "face east")), page.text_content("#skyInfo"))
            page.wait_for_function("() => !__sky.state.moving", timeout=20000)
            st = page.evaluate("__sky.state"); check("night sky: view turns to the chosen constellation", abs(st["az"] - 93) < 25, str(st))
            page.click('#skySeasons .chip[data-md="06-15"]')
            check("night sky: season button changes the date", page.evaluate("__sky.state.date").endswith("-06-15"))
            page.click('#skyChips .chip[data-id="Sco"]')
            check("night sky: choosing a chip selects it", page.evaluate("__sky.state.sel") == "Sco" and "active" in page.get_attribute('#skyChips .chip[data-id="Sco"]', "class"))
            page.wait_for_function("() => !__sky.state.moving", timeout=20000)
            az = page.evaluate("__sky.state.az"); page.mouse.move(700, 200); page.mouse.down(); page.mouse.move(500, 200, steps=5); page.mouse.up()
            check("night sky: dragging turns the view", 5 < (page.evaluate("__sky.state.az") - az) % 360 < 90)
            # mutual exclusivity: switching to compare turns constellations off
            page.click("#compareBtn"); page.wait_for_timeout(500)
            check("compare turns constellations off",
                  "on" not in (page.get_attribute("#skyPanel", "class") or "")
                  and "active" not in (page.get_attribute("#constBtn", "class") or ""))
            page.click("#compareBtn"); page.wait_for_timeout(300)

            # Thời gian mô phỏng chỉ chạy ở cảnh chính
            leak = page.evaluate("""async () => {
                const wait = ms => new Promise(r => setTimeout(r, ms)), pos = () => __solar.byId.mercury.pivot.position.clone(), shown = () => timeBox.offsetParent !== null, bad = [];
                for (const [open, close, hides] of [['compareBtn','compareBtn',1],['distanceBtn','distanceBtn',1],['constBtn','skyClose',1],['phaseBtn','phaseClose',0],['seasonBtn','seasonClose',0],['moreBtn','moreX',0],['weightBtn','weightClose',0],['quizStartBtn','quizSetupClose',0]]){
                    document.getElementById(open).click(); await wait(250); const a = pos(); await wait(300);
                    if (a.distanceTo(pos()) > 0) bad.push(open + ' runs'); if (hides && shown()) bad.push(open + ' shows');
                    document.getElementById(close).click(); await wait(100);
                }
                const a = pos(), t0 = performance.now(); while (a.distanceTo(pos()) === 0 && performance.now() - t0 < 8000) await wait(100);
                if (a.distanceTo(pos()) === 0) bad.push('main stopped'); if (!shown()) bad.push('main hidden'); return bad; }""")
            check("simulated time runs only in the main scene", not leak, str(leak))

            # Về hôm nay: đúng ngày, đúng vị trí, dừng lại; bấm chạy thì trôi tiếp
            td = page.evaluate("""async () => {
                const wait = ms => new Promise(r => setTimeout(r, ms)), ang = () => __solar.byId.earth.angle, near = (a, b) => Math.abs(Math.atan2(Math.sin(a-b), Math.cos(a-b))) < 0.01;
                const today = new Date().toLocaleDateString(I18N[document.documentElement.lang].locale, {month:'short', day:'numeric', year:'numeric'});
                const before = simDate.textContent; todayBtn.click(); await wait(500);
                const r = {moved: before !== today, date: simDate.textContent === today, place: near(ang(), startAngle('earth', 365.25)), stopped: playBtn.textContent === '▶'};
                const a = ang(), t0 = performance.now(); playBtn.click(); while (ang() === a && performance.now() - t0 < 8000) await wait(100); r.runs = ang() > a; return r; }""")
            check("back-to-today resets the date and planets, then waits", all(td.values()), str(td))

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

        if part == "views":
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

            # So sánh / Khoảng cách: mọi thiên thể nằm trong phần màn hình trống, nhãn không đè nhau
            ROW = """arr => { const left = innerWidth > 700 ? 172 : 0, v = new THREE.Vector3();
                const items = __solar[arr], out = items.filter(c => { c.mesh.getWorldPosition(v); v.project(__solar.camera);
                    const x = (v.x+1)/2*innerWidth; return x < left || x > innerWidth; }).map(c => c.id);
                const L = items.map(c => [c.id, c.label.getBoundingClientRect()]), clash = [];
                for (let i=0;i<L.length;i++) for (let j=i+1;j<L.length;j++){ const a = L[i][1], b = L[j][1];
                    if (a.left < b.right-1 && b.left < a.right-1 && a.top < b.bottom-1 && b.top < a.bottom-1) clash.push(L[i][0]+'/'+L[j][0]); }
                return {out, clash, blank: L.filter(l => !l[1].width).map(l => l[0])}; }"""
            for w, h in ((1024, 768), (375, 812)):
                for view, arr in (("distance", "distanceItems"), ("compare", "compareItems")):
                    pr = browser.new_page(viewport={"width": w, "height": h})
                    pr.on("pageerror", lambda e: errors.append("row: " + str(e)))
                    pr.goto(f"http://127.0.0.1:{port}/index.html?lang=vi&view={view}", wait_until="load", timeout=30000)
                    pr.wait_for_timeout(1000)
                    for _ in range(20):                      # đợi camera bay tới nơi
                        res = pr.evaluate(ROW, arr)
                        if not res["out"]: break
                        pr.wait_for_timeout(400)
                    pr.wait_for_timeout(600); res = pr.evaluate(ROW, arr)
                    check(f"{view}: every body visible, labels readable ({w}x{h})", not any(res.values()), str(res))
                    if view == "distance" and w == 1024:
                        pr.evaluate("document.getElementById('cbOrbit').click(); document.getElementById('cbOrbit').click()")
                        check("distance: orbit toggle doesn't leak orbit lines", pr.evaluate("() => !__solar.bodies.some(b => b.orbitLine && b.orbitLine.visible)"))
                        x, y = pr.evaluate("""() => { const v = new THREE.Vector3(); __solar.distanceItems.find(c => c.id === 'neptune').mesh.getWorldPosition(v);
                            v.project(__solar.camera); return [(v.x+1)/2*innerWidth, (-v.y+1)/2*innerHeight]; }""")
                        pr.mouse.click(x, y); pr.wait_for_timeout(300)
                        check("distance: tapping a planet flies to it", pr.text_content("#ipName") == "Sao Hải Vương" and not pr.evaluate("__solar.inMode()"))
                        pr.click("#constBtn"); pr.wait_for_timeout(1500)
                        pr.mouse.click(598, 384); pr.wait_for_timeout(200)
                        check("constellations: tapping the sky opens nothing", pr.eval_on_selector("#infoPanel", "e=>getComputedStyle(e).display") == "none")
                    pr.close()

        if part == "quiz":
            # Đố vui, đọc lời kể, bám theo vệ tinh
            pq = browser.new_page(viewport={"width": 1280, "height": 720})
            pq.on("pageerror", lambda e: errors.append("quiz: " + str(e)))
            pq.add_init_script("window.__spoken=[]; if (window.speechSynthesis) speechSynthesis.speak = u => __spoken.push(u.text);")
            pq.goto(f"http://127.0.0.1:{port}/index.html?lang=vi", wait_until="load", timeout=30000); pq.wait_for_timeout(1200)
            pq.evaluate("""() => { quizStartBtn.click(); document.querySelector('[data-topic=dwarf]').click(); quizBegin.click(); }""")
            total = pq.evaluate("() => parseInt(quizMeta.textContent.split('/')[1])")
            for i in range(total):
                pq.evaluate("""() => { const q = QUIZ.find(q => q.q.vi === quizQ.textContent); __solar.byId[q.answer].row.click(); }""")
                if i < total - 1: pq.wait_for_function("i => quizMeta.textContent.startsWith('Câu ' + (i+2))", arg=i, timeout=8000)
            pq.evaluate("quizExit.click()"); pq.wait_for_timeout(2300)
            check("quiz: leaving after the last answer shows no result popup", "on" not in (pq.get_attribute("#quizResult", "class") or ""))
            secs = "() => parseInt(quizTimer.textContent.replace(/[^0-9]/g, ''))"
            pq.evaluate("""() => { quizStartBtn.click(); document.querySelector('[data-timed="1"]').click(); quizBegin.click(); }""")
            pq.wait_for_function("() => parseInt(quizTimer.textContent.replace(/[^0-9]/g, '')) <= 9", timeout=15000)
            pq.evaluate("langBtn.click()")
            check("quiz: switching language keeps the countdown", pq.evaluate(secs) <= 9, pq.text_content("#quizTimer"))
            pq.evaluate("langBtn.click(); weightBtn.click()"); pq.wait_for_timeout(200)
            check("quiz: opening the weight panel ends the quiz", "on" not in (pq.get_attribute("#quizBar", "class") or ""))
            pq.evaluate("weightClose.click(); musicBtn.click(); cbNarrate.click()"); pq.wait_for_timeout(400)
            pq.evaluate("() => { for (const i of ['mercury','venus','earth']) __solar.byId[i].row.click(); }"); pq.wait_for_timeout(1200)
            check("narration: fast clicks don't read out old planets", pq.evaluate("__spoken.length") == 0, str(pq.evaluate("__spoken")))
            pq.evaluate("musicBtn.click()")
            hidden = pq.evaluate("""async () => {
                const V = THREE.Vector3, bad = []; const wait = ms => new Promise(r => setTimeout(r, ms));
                for (const b of __solar.bodies.filter(b => b.parent)){
                    b.row.click(); await wait(250);
                    for (let k = 0; k < 6; k++){
                        const m = b.mesh.getWorldPosition(new V()), p = b.parent.mesh.getWorldPosition(new V()), c = __solar.camera.position;
                        const d = m.clone().sub(c), L = d.length(); d.normalize(); const t = p.clone().sub(c).dot(d);
                        const off = p.clone().sub(c).sub(d.clone().multiplyScalar(t)).length();
                        if (k && t > 0 && t < L && off < b.parent.r) { bad.push(b.id); break; }
                        await wait(120);
                    } }
                return bad; }""")
            check("moons are never hidden behind their planet when followed", not hidden, str(hidden))
            pq.close()

        if part == "phone":
            # Dễ dùng: thông báo, bật tiếng, Esc, câu đố đủ số lượng, nhãn theo ngôn ngữ
            ctx = browser.new_context(viewport={"width": 1280, "height": 720}); pu = ctx.new_page()
            pu.on("pageerror", lambda e: errors.append("ux: " + str(e)))
            pu.add_init_script("window.__plays=0; const _p = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function(){ if (this.id === 'bgm') __plays++; return _p.call(this); };")
            pu.goto(f"http://127.0.0.1:{port}/index.html?lang=vi", wait_until="load", timeout=30000); pu.wait_for_timeout(1200)
            q = pu.evaluate("""() => { const n = {}, bad = []; for (const x of QUIZ){ n[x.cat] = (n[x.cat]||0)+1; if (!__solar.byId[x.answer] || !x.q.vi || !x.q.en) bad.push(x.answer); }
                return {n, bad, dup: QUIZ.length - new Set(QUIZ.map(x => x.q.vi)).size}; }""")
            check("every quiz topic has 10+ questions", min(q["n"].values()) >= 10 and not q["bad"] and not q["dup"], str(q))
            pu.check("#cbNarrate"); pu.wait_for_timeout(200)
            check("ticking narration while muted turns sound on and says so", pu.get_attribute("#musicBtn", "aria-pressed") == "true"
                  and "on" in (pu.get_attribute("#toast", "class") or ""), pu.text_content("#toast"))
            pu.click("#shareBtn")
            pu.wait_for_function("() => /liên kết|Chưa chép/.test(toast.textContent) && toast.classList.contains('on')", timeout=5000)
            check("share button shows a visible message", True, pu.text_content("#toast"))
            pu.click("#weightBtn"); pu.click("#weightInput"); pu.keyboard.press("Escape"); pu.wait_for_timeout(150)
            check("Escape closes weight panel while typing", "on" not in (pu.get_attribute("#weightPanel", "class") or ""))
            left = pu.evaluate("""() => { langBtn.click(); const r = [...document.querySelectorAll('[aria-label]')].filter(e => /[à-ỹđ]/i.test(e.getAttribute('aria-label'))).map(e => e.id); langBtn.click(); return r; }""")
            check("no Vietnamese labels left in English mode", not left, str(left))
            pu.click("#seasonBtn")
            try:
                pu.wait_for_function("() => __solar.seasonEarthHasMap()", timeout=8000); mapped = True
            except PlaywrightTimeout: mapped = False
            check("seasons scene shows Earth's real surface", mapped)
            pu.reload(); pu.wait_for_timeout(1000)
            n0 = pu.evaluate("__plays"); pu.mouse.click(640, 700); pu.wait_for_timeout(200)
            check("remembered music starts on the first touch", pu.evaluate("(n) => __plays > n || !bgm.paused", n0))
            r = pu.request.get(f"http://127.0.0.1:{port}/assets/music.mp3")
            check("background music file served", r.status == 200 and pu.evaluate("bgm.src.endsWith('/assets/music.mp3')"), f"status {r.status}")
            if pu.evaluate("bgm.paused"): pu.click("#musicBtn"); pu.click("#musicBtn")
            pu.evaluate("() => { if (!cbNarrate.checked) cbNarrate.click(); __solar.byId.jupiter.row.click(); }")
            try:
                pu.wait_for_function("() => bgm.volume < 0.2", timeout=8000); low = True
                pu.evaluate("cbNarrate.click()"); pu.wait_for_function("() => bgm.volume > 0.5", timeout=8000); back = True
            except PlaywrightTimeout: low = back = False
            check("music gets quieter during narration, then comes back", low and back)
            ctx.close()

            # Khám phá thêm
            pm = browser.new_page(viewport={"width": 375, "height": 667})
            pm.on("pageerror", lambda e: errors.append("more: " + str(e)))
            pm.goto(f"http://127.0.0.1:{port}/index.html?lang=vi&view=more&topic=neutron", wait_until="load", timeout=30000); pm.wait_for_timeout(1200)
            check("explore: link opens the chosen topic", "Sao neutron" in (pm.text_content("#moreName") or ""), pm.text_content("#moreName"))
            fit = pm.evaluate("() => { const r = document.querySelector('#morePanel .phase-card').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight + 1 && r.right <= innerWidth + 1; }")
            check("explore: card fits a small phone", fit)
            pm.wait_for_timeout(800)
            m = pm.evaluate("""() => MORE.map(x => { __more.pick(x.id); const ok = l => x[l].name && x[l].desc.length <= 230 && x[l].fun && document.getElementById('moreDesc').textContent;
                return [x.id, __more.lit(2.6), !!(ok('vi') && ok('en'))]; })""")
            check("explore: all 14 topics draw a picture and have text", len(m) == 14 and all(x[1] > 0.01 and x[2] for x in m), str([x for x in m if not (x[1] > 0.01 and x[2])]))
            miss = [f"{l}/{x[0]}" for l in ("vi", "en") for x in m if pm.request.get(f"http://127.0.0.1:{port}/assets/narration/{l}/more-{x[0]}.mp3").status != 200]
            check("explore: every topic has narration audio", not miss, str(miss))
            pm.click("#moreNext"); pm.click("#morePrev"); pm.click("#moreRead"); pm.wait_for_timeout(300)
            check("explore: read button turns sound on", pm.get_attribute("#musicBtn", "aria-pressed") == "true")
            pm.keyboard.press("Escape"); pm.wait_for_timeout(200)
            check("explore: Escape closes it", "on" not in (pm.get_attribute("#morePanel", "class") or ""))
            pm.close()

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

    for name, ok, detail in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))
    return 0 if all(ok for _, ok, _ in checks) else 1


def main():
    if len(sys.argv) > 1:                        # python tests/runtime.py quiz  -> chỉ chạy một phần
        return run_part(sys.argv[1])
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    def one(part):
        return subprocess.run([sys.executable, os.path.abspath(__file__), part], env=env, capture_output=True, text=True, encoding="utf-8")
    with ThreadPoolExecutor(max(2, min(len(PARTS), (os.cpu_count() or 2) // 2))) as ex:
        results = list(ex.map(one, PARTS))
    print("=== RUNTIME TEST ===")
    passed = total = 0
    for part, r in zip(PARTS, results):
        ok, bad = r.stdout.count("  [PASS] "), r.stdout.count("  [FAIL] ")
        if r.returncode and not bad:             # phần này bị lỗi giữa chừng
            bad = 1; print(r.stderr[-3000:])
        passed += ok; total += ok + bad
        print(f"-- {part}\n{r.stdout.rstrip()}")
    print(f"\n{passed}/{total} passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
