#!/usr/bin/env python3
"""Compares the pins in src/ with ../../shape/data/pins.json, which hardware/tools/design.py writes and hardware/tools/check_boards.py compares with the finished board.
Copyright (c) 2026 haruka_apps. MIT License."""
import json, os, re
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); J = json.load(open(root + '/../shape/data/pins.json')); net = {g: n for n, g in J['gpio'].items()} | {g: 'TOUCH_' + n for n, g in J['touch'].items()}
read = lambda f: open(f'{root}/src/{f}', encoding='utf-8').read(); src = {}; bad = []
def add(g, n):
    if src.setdefault(int(g), n) != n: bad.append((g, n, src[int(g)]))
for f in ('wires.rs', 'touch.rs', 'serial.rs'): [add(m[1], m[2]) for m in re.finditer(r"GPIO(\d+)<'static>[,;]?\s*(?:// |/\* )(\w+)", read(f))]
[add(m[1], m[2]) for m in re.finditer(r"p\.GPIO(\d+)(?:[);]+|\), Level::\w+\);|,) // (\w+)", read('main.rs'))]
bad += [(g, n, net.get(g)) for g, n in src.items() if net.get(g) != n]
order = re.findall(r'\("(\w+)", Part::\w+\)', open(root + '/../software/figure/src/senses.rs').read())
want = [J['touch'][n] for n in order]; main = read('main.rs'); got = [int(g) for g in re.findall(r'p\.GPIO(\d+)', main.split('Touch::new(')[1].split(')')[0])]; pins = [int(g) for g in re.search(r'let pins = \[(.*?)\]', read('touch.rs'))[1].split(',')]; head = [int(m[1]) for m in re.finditer(r"_: p::GPIO(\d+)<'static>", read('touch.rs'))]
if not want == got == pins == head: bad.append(('gold', want, got, pins, head))
if [int(g) for g in re.findall(r'p\.GPIO(\d+)', main.split('Board::new(')[1].split(')')[0])] != [J['gpio']['I2C_SDA'], J['gpio']['I2C_SCL']]: bad.append('I2C')
if 'p.UART0, p.GPIO43)' not in main or net[43] != 'UART_TX': bad.append('UART')
missing = {g: n for g, n in net.items() if g not in src and n not in ('BOOT', 'USB_DP', 'USB_DM')}
print(len(src), 'pins compared, wrong:', bad, 'not used:', missing); assert len(src) == 23 and not bad and not missing, sorted(src.items())
