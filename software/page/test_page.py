#!/usr/bin/env python3
"""Uses the finished page like a person: python3 test_page.py ../../docs/index.html [folder for pictures]     (needs playwright and Chrome)
Copyright (c) 2026 haruka_apps. MIT License."""
import asyncio, os, sys
from playwright.async_api import async_playwright
PAGE = 'file://' + os.path.abspath(sys.argv[1]); PIC = sys.argv[2] if len(sys.argv) > 2 else None
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
        bad = []
        def ok(what, c): print('OK ' if c else 'NG ', what, flush=True); (None if c else bad.append(what))
        for size, phone in (((1100, 860), False), ((390, 844), True)):
            c = await b.new_context(viewport=dict(width=size[0], height=size[1]), is_mobile=phone, has_touch=phone, device_scale_factor=2 if phone else 1); g = await c.new_page(); err = []; ask = []
            g.on('pageerror', lambda e: err.append(str(e))); g.on('console', lambda x: err.append(x.text) if x.type == 'error' else None); g.on('request', lambda r: ask.append(r.url) if not r.url.startswith(('file:', 'data:', 'blob:')) else None); E = g.evaluate
            pic = lambda n: g.screenshot(path=f"{PIC}/{'phone' if phone else 'desk'}_{n}.png", full_page=n in ('whole', 'ja')) if PIC else asyncio.sleep(0)
            async def until(js, s=60):
                try: await g.wait_for_function(js, timeout=s * 1000); return True
                except Exception: return False
            dark = lambda v: E(f'polygon.dark = {str(v).lower()}')          # a computer without a graphics chip draws slowly: only count while waiting
            await g.goto(PAGE); await g.wait_for_function('window.polygon'); print('----', size); await dark(True)
            ok('begins in English', await E('document.documentElement.lang') == 'en' and 'folds into a hero' in await g.inner_text('h1')); ok('nothing is wider than the page', await E('document.documentElement.scrollWidth') <= size[0])
            seen = []
            for _ in range(900):                                             # it folds itself; the generations come one after the other
                q = await E('[polygon.st.t, polygon.closed, polygon.links, polygon.now.gen, polygon.X.grid()]')
                if not seen or seen[-1][3] != q[3]: seen.append(q)
                if q[0] == 1: break
                await g.wait_for_timeout(50)
            ok(f'it folds up by itself: links {[(s[2], s[4]) for s in seen]}', [s[3] for s in seen] == [0, 1, 2, 3] and q[1] == 79 and q[2] == 15); ok('the slider follows', await E("document.querySelector('#bar').value") == '1000')
            ok('79 edges, 15 lamps', '79 of 79' in await g.inner_text('#hud') and await E("document.querySelectorAll('#dots .on').length") == 15); await dark(False); await g.wait_for_timeout(1500); await pic('up'); await dark(True)
            # touch the gold: the middle of a plate, where it stands in the picture
            await E('polygon.to({ yaw: 0, pitch: .1 })'); await E('polygon.snap()'); mid = lambda n: E("n => { const J = polygon.body.J, i = J.faces.findIndex(f => f.n === n), s = J.faces[i].s; let x = 0, y = 0; for (let k = 0; k < s.length; k += 2) { x += s[k] / s.length * 2; y += s[k + 1] / s.length * 2; } const m = polygon.body.pose(1).plates[i]; return polygon.look([m[0] * x + m[1] * y + m[3], m[4] * x + m[5] * y + m[7], m[8] * x + m[9] * y + m[11]]); }", n)
            async def tap(n):
                x, y = await mid(n); await (g.touchscreen.tap(x, y) if phone else g.mouse.click(x, y))
            got = []
            for n, k in (('crown_front', 0), ('belly', 1), ('glove_front_L', 2), ('glove_front_R', 3), ('boot_front_L', 4), ('boot_front_R', 5)): await tap(n); await g.wait_for_timeout(250); got.append((await E('polygon.now.lit'), k)); await g.wait_for_timeout(500)
            ok(f'six golden parts answer {got}', all(a == b for a, b in got)); x, y = await mid('face_front'); await (g.touchscreen.tap(x, y) if phone else g.mouse.click(x, y)); await g.wait_for_timeout(200); ok('sound is ready', await E('!!polygon.ac'))
            # the game: watch it, copy it, twice right, then one mistake
            face = ['crown_front', 'belly', 'glove_front_L', 'glove_front_R', 'boot_front_L', 'boot_front_R']; await g.click('#game'); await E('polygon.to({ yaw: 0 })')
            for n in (1, 2, 3):
                show = []; last = -1
                while await E('polygon.now.game') != 2:
                    k = int(await E('polygon.now.lit')); (show.append(k) if k >= 0 and k != last and await E('polygon.now.game') == 1 else None); last = k; await g.wait_for_timeout(30)
                if n < 3:
                    for k in show: await tap(face[k]); await g.wait_for_timeout(180)
                    ok(f'round {n}: copied {show}, {await g.inner_text("#say")}', len(show) == n and await until(f'polygon.now.score === {n}', 5))
                else: await tap(face[(show[0] + 1) % 6]); ok('a mistake ends the game', await until('polygon.now.game === 0', 5) and await until("/You got 2/.test(document.querySelector('#say').textContent)", 5))
            await g.click('#tip'); ok('it falls over and gets dizzy', await until("polygon.st.tip > 1.5 && polygon.X.grid() === 64 && document.querySelector('#tip').textContent === 'Help it up'")); await dark(False); await g.wait_for_timeout(1200); await pic('tip'); await dark(True); await g.click('#tip'); ok('and stands up again', await until('polygon.st.tip === 0'))
            await g.click('#inside'); ok('look inside', await until('polygon.st.inside === 1')); await dark(False); await g.wait_for_timeout(1500); await pic('inside'); await E("(e => { e.value = 620; e.dispatchEvent(new Event('input')); })(document.querySelector('#bar'))"); await g.wait_for_timeout(1500); await pic('inside_half'); await dark(True); await g.click('#inside')
            await g.click('#fold'); a = await until('polygon.st.t === 1 || polygon.st.t === 0'); await g.click('#fold'); ok('fold and unfold', a and await until('polygon.st.t === 0') and await E('polygon.closed') == 0 and 'Nothing is closed' in await g.inner_text('#say')); await dark(False); await g.wait_for_timeout(1200); await pic('flat'); await dark(True)
            await g.click('#snd'); ok('sound off', 'off' in await g.inner_text('#snd')); await g.click('#lang'); ok('Japanese', '立ち上がる' in await g.inner_text('h1') and await E('document.documentElement.lang') == 'ja'); ok('nothing is wider than the page', await E('document.documentElement.scrollWidth') <= size[0]); await E('polygon.to({ t: 1, yaw: -.42, pitch: .21 })'); await dark(False); await g.wait_for_timeout(1500); await pic('ja'); await g.click('#lang'); await g.wait_for_timeout(300); await pic('whole')
            ok('no errors ' + ' '.join(err), not err); ok('asks no server', not ask); await c.close()
        await b.close(); print('NG', len(bad)); sys.exit(bool(bad))
asyncio.run(main())
