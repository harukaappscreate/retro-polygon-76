#!/usr/bin/env python3
"""The moving pictures of the README, filmed from the finished page with a clock that goes step by step: python3 gifs.py ../../../docs/index.html OUT_FOLDER [fold inside play]
Needs playwright, Chrome and ffmpeg. Copyright (c) 2026 haruka_apps. MIT License."""
import asyncio, base64, os, subprocess, sys
from playwright.async_api import async_playwright
PAGE, OUT = 'file://' + os.path.abspath(sys.argv[1]), sys.argv[2]; WHICH = sys.argv[3:] or ['fold', 'inside', 'play']; TMP = os.environ.get('TMPDIR', '/tmp') + '/film76'
CLOCK = """(() => { let now = 1000, q = []; performance.now = () => now; window.requestAnimationFrame = f => (q.push(f), q.length); window.film = ms => { now += ms; const r = q; q = []; r.forEach(f => f(now)); }; })(); Math.random = () => .55;"""
async def film(g, name, w, h, steps, ms=80, colors=128):
    d = f'{TMP}/{name}'; subprocess.run(['rm', '-rf', d]); os.makedirs(d); n = 0; await g.set_viewport_size(dict(width=w, height=900)); await g.add_style_tag(content=f'#stage,#gl{{height:{h}px!important}}'); await g.wait_for_timeout(300)
    for js, t in steps:
        if js: await g.evaluate(js)
        for _ in range(round(t / ms)):
            u = await g.evaluate(f"(polygon.dark = true, film({ms / 4}), film({ms / 4}), film({ms / 4}), film({ms / 4}), polygon.snap(), document.querySelector('#gl').toDataURL('image/png'))"); open(f'{d}/{n:04d}.png', 'wb').write(base64.b64decode(u.split(',')[1])); n += 1
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(1000 / ms), '-i', f'{d}/%04d.png', '-filter_complex', f'split[a][b];[a]palettegen=max_colors={colors}:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle', f'{OUT}/{name}.gif']); print(name, n, 'pictures', os.path.getsize(f'{OUT}/{name}.gif') // 1024, 'KB', flush=True)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); g = await b.new_page(viewport=dict(width=800, height=900)); await g.add_init_script(CLOCK)
        await g.goto(PAGE); await g.add_style_tag(content='h1,#lang,#state{display:none!important}')
        while not await g.evaluate('!!window.polygon'): await asyncio.sleep(.2)
        go = "polygon.dark = true; for (let i = 0; i < 30; i++) film(40);"; fold = "polygon.st.dirn = 1; polygon.wait(0);"
        if 'fold' in WHICH: await film(g, 'fold', 800, 600, [("polygon.to({ t: 0, yaw: 0, pitch: .06 }); " + go, 700), ("document.querySelector('#fold').click()", 10700), ("polygon.turn(.45)", 1500), ("polygon.turn(-.42)", 1900)])
        if 'inside' in WHICH: await film(g, 'inside', 640, 520, [("polygon.to({ t: 0, yaw: 0, pitch: .06, inside: 1 }); " + go, 400), ("document.querySelector('#fold').click()", 10900), ("polygon.to({ inside: 1 })", 400), ("polygon.to({ inside: 0 }); polygon.st.inside = 1", 1500)])
        if 'play' in WHICH: await film(g, 'play', 640, 520, [("polygon.to({ t: 1, yaw: -.35, pitch: .16, inside: 0 }); " + go, 500), ("polygon.press(2)", 900), ("polygon.press(3)", 900), ("polygon.press(4)", 900), ("polygon.press(0)", 1500), ("polygon.press(1)", 1500), ("document.querySelector('#tip').click()", 2300), ("document.querySelector('#tip').click()", 2100)])
        await b.close()
asyncio.run(main())
