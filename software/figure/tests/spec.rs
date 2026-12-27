//! The answers of the first program, which was written in JavaScript (../../shape/data/test_vectors.json), and the numbers of the boards.
use polygon_figure::{face, generation, senses::*, tune::*, *};
use serde_json::Value;

fn data(name: &str) -> Value {
    serde_json::from_str(&std::fs::read_to_string(format!("{}/../../shape/data/{name}", env!("CARGO_MANIFEST_DIR"))).unwrap()).unwrap()
}
fn base64(s: &str) -> Vec<u8> {
    let v = |c: u8| b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/".iter().position(|x| *x == c).unwrap() as u32;
    let s = s.trim_end_matches('=').as_bytes();
    s.chunks(4).flat_map(|c| { let n = c.iter().fold(0, |a, c| a << 6 | v(*c)) << (6 * (4 - c.len())); (0..c.len() - 1).map(move |k| (n >> (16 - 8 * k)) as u8) }).collect()
}
fn mood(s: &str) -> Mood {
    match s { "happy" => Mood::Happy, "dizzy" => Mood::Dizzy, "wow" => Mood::Wow, _ => Mood::Calm }
}

#[test]
fn faces() {
    let j = data("test_vectors.json");
    let mut out = Box::new([[0; 3]; 4096]);
    for f in j["faces"].as_array().unwrap() {
        let s = &f["state"];
        let g = |k: &str| s[k].as_f64().unwrap() as f32;
        let (gen, n) = (f["gen"].as_u64().unwrap() as usize, f["n"].as_u64().unwrap() as usize);
        face::draw(gen, &Face { gx: g("gx"), gy: g("gy"), blink: g("blink"), mouth: g("mouth"), mood: mood(s["mood"].as_str().unwrap()) }, &mut out);
        let want = match f["rgb"].as_str() {
            Some(h) => (0..h.len() / 2).map(|i| u8::from_str_radix(&h[2 * i..2 * i + 2], 16).unwrap()).collect(),
            None => base64(f["rgb_base64"].as_str().unwrap()),
        };
        assert_eq!(want.len(), n * n * 3);
        let bad = out[..n * n].as_flattened().iter().zip(&want).filter(|(a, b)| a.abs_diff(**b) > 1).count();
        println!("{} {gen}: {bad} of {}", f["name"], want.len());
        // the finest one is cut to steps of 8: a number that is almost a multiple of 8 may fall on the other side
        assert!(bad <= if gen == 3 { 12 } else { 0 });
    }
}

#[test]
fn voices() {
    let j = data("test_vectors.json");
    assert_eq!(j["voices"]["rate"], RATE);
    for (k, v) in j["voices"]["voices"].as_array().unwrap().iter().enumerate() {
        assert_eq!(v["length"], LOOP);
        let mut t = Tune::new();
        t.only(k);
        let mut b = vec![0.; LOOP as usize];
        t.play(&mut b); // the end of the last note sounds into the beginning, so the second round counts
        t.play(&mut b);
        let every = v["every"].as_u64().unwrap() as usize;
        let most = v["s16"].as_array().unwrap().iter().enumerate().map(|(i, w)| (w.as_i64().unwrap() - (b[i * every] * 32767.).round() as i64).abs()).max().unwrap();
        println!("voice {k}: at most {most} of 32767 apart, loudest {}", b.iter().fold(0f32, |a, b| a.max(b.abs())));
        assert!(most <= 2);
    }
    let mut t = Tune::new();
    t.voices([0.8; 4]);
    let mut b = vec![0.; 2 * LOOP as usize];
    t.play(&mut b);
    println!("all: loudest {}", b.iter().fold(0f32, |a, b| a.max(b.abs())));
}

#[test]
fn game() {
    let j = data("test_vectors.json");
    // JavaScript counts with f64, and loses the lowest bits here
    let mut x = 7.;
    let mut c = || { x = ((x * 1_103_515_245. + 12_345.) as u64 & 0x7FFF_FFFF) as f64; (x / 0x7FFF_FFFF as f64) as f32 };
    let mut g = Game::new();
    g.start(&mut c);
    (0..12).for_each(|_| g.next(&mut c));
    let got: Vec<String> = g.parts().iter().map(|p| format!("{p:?}").to_lowercase()).collect();
    let want: Vec<String> = j["game"][0]["sequence"].as_array().unwrap().iter().map(|s| s.as_str().unwrap().to_lowercase()).collect();
    assert_eq!(got, want);
}

/// A TCA9555 with the line of the board on it. `open`: edges that are not soldered.
fn read(line: &mut Line, links: &[Vec<u64>], open: &[u64]) {
    for _ in 0..45 {
        let ask = u16::from_le_bytes(line.ask());
        let mut low = !ask;
        assert_eq!(low.count_ones(), 1);
        for _ in 0..16 {
            for (k, l) in links.iter().enumerate() {
                let (a, b) = (1 << input_of(k), 1 << input_of(k + 1));
                if low & (a | b) != 0 && l.iter().all(|s| !open.contains(s)) {
                    low |= a | b;
                }
            }
        }
        line.answer((!low).to_le_bytes());
    }
}

#[test]
fn line() {
    let (j, f, p) = (data("test_vectors.json"), data("figure.json"), data("pins.json"));
    let tap: Vec<&str> = p["tap"].as_array().unwrap().iter().map(|t| t.as_str().unwrap()).collect();
    (0..16).for_each(|t| assert_eq!(tap[input_of(t)], format!("T{t}")));
    let links: Vec<Vec<u64>> = serde_json::from_value(f["mesh"]["links"].clone()).unwrap();
    for t in j["links"].as_array().unwrap() {
        let mut l = Line::default();
        read(&mut l, &links, &serde_json::from_value::<Vec<u64>>(t["open_seams"].clone()).unwrap());
        assert!(l.sure);
        assert_eq!((l.closed as u64, l.links() as u64, generation(l.links()) as u64), (t["mask"].as_u64().unwrap(), t["closed_links"].as_u64().unwrap(), t["gen"].as_u64().unwrap()));
    }
    // one edge opens again: seen, and only its own link
    let mut l = Line::default();
    read(&mut l, &links, &[]);
    assert_eq!(l.closed, 0x7FFF);
    read(&mut l, &links, &[links[4][2]]);
    assert_eq!(l.closed, 0x7FFF & !(1 << 4));
}

#[test]
fn gold() {
    let p = data("pins.json");
    let mut names: Vec<&str> = p["touch"].as_object().unwrap().keys().map(|k| k.as_str()).collect();
    let mut mine: Vec<&str> = GOLD.iter().map(|g| g.0).collect();
    names.sort();
    mine.sort();
    assert_eq!(names, mine);
    // numbers as a finger on bare gold could make them (a guess: there is no board yet)
    let rest: [u32; 10] = [90_000, 42_000, 43_000, 30_000, 35_000, 36_000, 25_000, 26_000, 25_500, 26_500];
    let mut s = Skin::new();
    let mut seed = 1u32;
    let mut go = |s: &mut Skin, on: &[usize], n: usize| -> Vec<Feel> {
        (0..n).filter_map(|_| {
            s.read(core::array::from_fn(|k| {
                seed = seed.wrapping_mul(1_103_515_245).wrapping_add(12_345);
                let noise = (seed >> 16) % 300;
                rest[k] + noise + if on.contains(&k) { 14_000 } else { on.len() as u32 * 500 }
            }))
        }).collect()
    };
    assert_eq!(go(&mut s, &[], 500), []);
    for (k, g) in GOLD.iter().enumerate() {
        assert_eq!(go(&mut s, &[k], 20), [Feel::Press(g.1)], "{}", g.0);
        assert_eq!(go(&mut s, &[], 20), []);
    }
    assert_eq!(go(&mut s, &[0], 130), [Feel::Press(Part::Crown), Feel::Play]);
    assert_eq!(go(&mut s, &[], 20), []);
    let both = go(&mut s, &[0, 3], 130);
    assert!(both.len() == 2 && both[1] == Feel::Mute, "{both:?}");
    assert_eq!(go(&mut s, &[], 20), []);
    // a warm room moves the numbers slowly: no touch
    let v: Vec<Feel> = (0..3000).filter_map(|i| s.read(rest.map(|r| r + r * i / 15_000))).collect();
    assert_eq!(v, []);
}

#[test]
fn balance() {
    let at = |deg: f32| [0.1 + deg.to_radians().sin(), 0.02, deg.to_radians().cos()];
    let mut b = Balance::default();
    let mut go = |deg, n| { (0..n).for_each(|_| b.read(at(deg), 0.05)); (b.lying, b.dizzy) };
    assert_eq!(go(0., 40), (false, false));
    assert_eq!(go(15., 40), (false, false));
    assert_eq!(go(40., 4), (false, false));
    assert_eq!(go(40., 30), (true, false));
    assert_eq!(go(90., 30), (true, true));
    assert_eq!(go(3., 40), (false, false));
}

#[test]
fn a_day() {
    let mut f = Figure::new(99);
    let mut heard = vec![];
    let go = |f: &mut Figure, s: f32, heard: &mut Vec<Sound>| (0..(s * 30.) as usize).for_each(|_| { f.tick(1. / 30., Some(3.2)); heard.extend(std::iter::from_fn(|| f.sound())) });
    f.links(15, false);
    let mut gens = vec![];
    for _ in 0..40 { go(&mut f, 0.1, &mut heard); if gens.last() != Some(&f.gen) { gens.push(f.gen); } }
    assert_eq!(gens, [0, 1, 2, 3]); // one after the other
    assert_eq!(f.voices(), [0.8; 4]);
    f.press(Part::Heart);
    go(&mut f, 0.2, &mut heard);
    assert_eq!((f.face().mood, f.lit()), (Mood::Happy, Some(Part::Heart)));
    assert!(f.face().gy < -0.5);
    // the game, five rounds without a fault, then one
    go(&mut f, 2., &mut heard);
    f.play(true);
    for n in 1..=5 {
        while f.game.state != State::You { go(&mut f, 0.1, &mut heard); assert!(f.voices()[0] < 0.2); }
        let k: Vec<Part> = f.game.parts().to_vec();
        assert_eq!(k.len(), n);
        for k in k { f.press(k); go(&mut f, 0.1, &mut heard); }
        assert_eq!(f.score, n);
    }
    while f.game.state != State::You { go(&mut f, 0.1, &mut heard); }
    let wrong = if f.game.parts()[0] == Part::Heart { Part::BootL } else { Part::Heart };
    f.press(wrong);
    assert_eq!((f.game.state, f.score, f.face().mood), (State::Off, 5, Mood::Wow));
    // down and up
    go(&mut f, 2., &mut heard);
    heard.clear();
    f.lie(true); f.dizzy(true);
    go(&mut f, 1., &mut heard);
    assert_eq!((f.face().mood, heard.last()), (Mood::Dizzy, Some(&Sound::Down)));
    f.lie(false);
    go(&mut f, 0.5, &mut heard);
    assert_eq!((f.face().mood, heard.last()), (Mood::Happy, Some(&Sound::Up)));
    // three minutes alone: asleep. A finger wakes it
    go(&mut f, 170., &mut heard);
    assert_eq!(f.light(), 1.);
    go(&mut f, 15., &mut heard);
    assert_eq!((f.light(), f.voices()), (0., [0.; 4]));
    f.press(Part::GloveL);
    go(&mut f, 0.4, &mut heard);
    assert_eq!(f.light(), 1.);
    // an edge opens: back at once
    f.links(4, false);
    go(&mut f, 0.1, &mut heard);
    assert_eq!(f.gen, 1);
}

#[test]
fn blips() {
    for s in Part::ALL.map(Sound::Part).into_iter().chain([Sound::Seal, Sound::Down, Sound::Up]) {
        let b = Blip::new(s);
        let v: Vec<f32> = b.collect();
        assert_eq!(v.len(), b.len() as usize);
        let most = v.iter().fold(0f32, |a, b| a.max(b.abs()));
        assert!(most > 0.08 && most < 0.18 && v.last().unwrap().abs() < 0.001, "{s:?} {most}");
    }
}
