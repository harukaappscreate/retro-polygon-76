#!/usr/bin/env python3
"""Runs the firmware in Espressif's QEMU, in the version that plays with itself: its edges close one after the other, the tune gets its four voices,
it plays three rounds of its game and makes a mistake in the fourth, and falls over. Every face that it draws on the way is compared, dot by dot,
with the same face drawn by this computer.
  BARE=/tmp/bare.bin ./build.sh ; tools/run_qemu.py qemu-system-xtensa /tmp/bare.bin
Copyright (c) 2026 haruka_apps. MIT License."""
import os, re, subprocess, sys, tempfile, threading, time
Q, image = sys.argv[1:3]; f = tempfile.NamedTemporaryFile(suffix='.bin', delete=False); f.write(open(image, 'rb').read().ljust(16 << 20, b'\xff')); f.close(); here = os.path.dirname(os.path.abspath(__file__))
p = subprocess.Popen([Q, '-nographic', '-M', 'esp32s3', '-m', '8M', '-drive', f'file={f.name},if=mtd,format=raw', '-monitor', 'none', '-serial', 'stdio'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); buf = b''
def read():
    global buf
    while b := p.stdout.read1(4096): buf += b
threading.Thread(target=read, daemon=True).start(); end = time.time() + 180
while time.time() < end and not re.search(rb'loudest \d+\r', buf): time.sleep(.2)
p.kill(); os.unlink(f.name); text = buf.decode('latin1').replace('\r', ''); bad = 0
def ok(what, c):
    global bad; print('OK ' if c else 'NG ', what); bad += not c
ok('it starts: ' + (re.search(r'RETRO POLYGON 76 \S+', text) or ['nothing'])[0], 'RETRO POLYGON 76' in text and 'PANIC' not in text)
gens = re.findall(r'generation (\d): (.*)', text); ok('four generations, one after the other', [g for g, _ in gens] == list('1234')); [print('    ', *g) for g in gens]
rounds = re.findall(r'^((?:\w+ )+)score (\d)$', text, re.M); ok(f'the game: {[(r.strip(), int(s)) for r, s in rounds]}', [int(s) for _, s in rounds] == [1, 2, 3, 3] and all(b.startswith(a) for (a, _), (b, _) in zip(rounds[:2], rounds[1:3])))
faces = re.findall(r'FACE (\d+) gx (\S+) gy (\S+) blink (\S+) mouth (\S+) mood (\w+) :(.*?) END', text, re.S); ok(f'{len(faces)} faces, the last one is dizzy', len(faces) == 5 and faces[-1][5] == 'Dizzy')
for n, *s, runs in faces:
    got = ''.join(c * int(k, 16) for r in runs.split() for k, c in [r.split('.')])
    want = subprocess.run(['cargo', 'run', '-q', '--release', '-p', 'polygon-figure', '--example', 'face', '--', n, *s], cwd=here + '/../../software', capture_output=True, text=True).stdout.strip()
    k = sum(got[i:i + 6] != want[i:i + 6] for i in range(0, len(want), 6)); ok(f'face of {n} x {n} dots, {s[-1]}: {k} dots are different', want and len(got) == len(want) and k == 0)
peak = int((re.search(r'loudest (\d+)', text) or ['', '0'])[1]); ok(f'the sound was made, loudest sample {peak} of 32767', 6000 < peak < 32000); print('NG', bad); sys.exit(bool(bad))
