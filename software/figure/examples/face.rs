//! Draws one face as text, to compare it with the one that the firmware draws (firmware/tools/run_qemu.py).
//!     cargo run --release --example face -- 64 0.1 -0.2 0 0.5 Calm
//! prints 64 x 64 colours, two digits each for red, green and blue.
use polygon_figure::{face, Face, Mood};
fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let f = |k: usize| a[k].parse::<f32>().unwrap();
    let gen = face::GRID.iter().position(|n| n.to_string() == a[0]).unwrap();
    let mood = [Mood::Calm, Mood::Happy, Mood::Dizzy, Mood::Wow].into_iter().find(|m| format!("{m:?}") == a[5]).unwrap();
    let mut out = Box::new([[0; 3]; 4096]);
    face::draw(gen, &Face { gx: f(1), gy: f(2), blink: f(3), mouth: f(4), mood }, &mut out);
    println!("{}", out[..face::GRID[gen].pow(2)].iter().map(|c| format!("{:02x}{:02x}{:02x}", c[0], c[1], c[2])).collect::<String>());
}
