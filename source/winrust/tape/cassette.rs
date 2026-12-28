//! The dock as one cassette lying along the screen's lower edge (`shape=10`): the shell with its screws and the thick part at
//! the bottom, the paper label everything stands on, and the window with both reels. While music plays only the columns of
//! the reels are drawn anew (see sway.rs).

use super::shape::{P, blend, polygon, round_box, step};
use std::ops::Range;
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering::Relaxed};
use winrust_common::{scene::tape, style::pal};

static PLAYING: AtomicBool = AtomicBool::new(false);
static DONE: AtomicU32 = AtomicU32::new(0); // f32 bits: how much of the track is behind

/// What the reels show: whether they turn, and how far the track is (0..1).
pub(crate) fn play(on: bool, done: f32) {
    PLAYING.store(on, Relaxed);
    DONE.store(done.clamp(0.0, 1.0).to_bits(), Relaxed);
}
pub(super) fn playing() -> bool {
    PLAYING.load(Relaxed)
}

/// The label's place, px from the dock's edges: left and right, top, bottom; and how tall its stripes are.
pub(crate) const SIDE: f32 = 22.0;
pub(crate) const TOP: f32 = 5.0;
pub(crate) const LOW: f32 = 10.0;
pub(crate) const BANDS: f32 = 7.2;
/// Of the window: from its end to the middle of a reel, the hub, and the most tape around it.
pub(crate) const REEL_X: f32 = 21.0;
const HUB: f32 = 7.5;
const MOST: f32 = 6.5;

fn rgb(c: u32) -> [f32; 3] {
    [(c & 255) as f32, (c >> 8 & 255) as f32, (c >> 16 & 255) as f32]
}

/// Draws the columns `cols` of the dock, `w` x `h` px, `s` px in a logical px; `parts[1]` is the window with the reels.
pub(super) fn body(px: &mut [u32], w: i32, h: i32, s: f32, parts: &[(i32, i32)], t: f64, cols: Range<i32>) {
    let p = {
        let _off = tape::off();
        *pal()
    };
    let (wf, hf) = (w as f32, h as f32);
    let cols = cols.start.max(0)..cols.end.min(w);
    for y in 0..h {
        px[(y * w + cols.start) as usize..(y * w + cols.end) as usize].fill(0);
    }
    let mut lay = |x0: f32, x1: f32, y0: f32, y1: f32, c: [f32; 3], d: &dyn Fn(f32, f32) -> f32| {
        for y in (y0.floor() as i32).max(0)..(y1.ceil() as i32).min(h) {
            for x in (x0.floor() as i32).max(cols.start)..(x1.ceil() as i32).min(cols.end) {
                let a = step(d(x as f32 + 0.5, y as f32 + 0.5));
                if a > 0.0 {
                    let i = (y * w + x) as usize;
                    px[i] = blend(px[i], c, a, false);
                }
            }
        }
    };
    let (shell, low, rim, night, edge) = (rgb(p.active), rgb(p.hover), rgb(p.accent), rgb(p.bg), rgb(p.line));
    let r = 10.0 * s;
    let outline = |x: f32, y: f32| round_box(x, y, wf, hf + 2.0 * r, [r; 4]);
    lay(0.0, wf, 0.0, hf, rim, &outline);
    lay(0.0, wf, 0.0, hf, shell, &|x, y| outline(x, y) + 1.5 * s);
    let band = hf - 7.0 * s;
    lay(0.0, wf, band, hf, low, &|x, y| (outline(x, y) + 1.5 * s).max(band - y));
    // the thick part, with the holes for the drive
    let (cx, top) = (wf / 2.0, hf - 8.0 * s);
    let half = (240.0 * s).min(wf * 0.3);
    let hump: Vec<P> = vec![(cx - half + 9.0 * s, top), (cx + half - 9.0 * s, top), (cx + half, hf + 2.0), (cx - half, hf + 2.0)];
    lay(cx - half - 2.0, cx + half + 2.0, top - 2.0, hf, edge, &|x, y| polygon(x, y, &hump));
    lay(cx - half - 2.0, cx + half + 2.0, top - 2.0, hf, night, &|x, y| polygon(x, y, &hump) + 1.0 * s);
    let deep = [night[0] * 0.62, night[1] * 0.62, night[2] * 0.62];
    for k in [-0.72, -0.58, 0.58, 0.72] {
        let x0 = cx + half * k;
        lay(x0 - 3.0 * s, x0 + 3.0 * s, hf - 7.0 * s, hf, edge, &|x, y| ((x - x0).powi(2) + (y - hf + 3.4 * s).powi(2)).sqrt() - 1.9 * s);
    }
    // a screw in each upper corner
    for x0 in [11.0 * s, wf - 11.0 * s] {
        let y0 = 12.5 * s;
        lay(x0 - 5.0 * s, x0 + 5.0 * s, y0 - 5.0 * s, y0 + 5.0 * s, deep, &|x, y| ((x - x0).powi(2) + (y - y0).powi(2)).sqrt() - 3.6 * s);
        lay(x0 - 5.0 * s, x0 + 5.0 * s, y0 - 5.0 * s, y0 + 5.0 * s, rgb(p.dim), &|x, y| (((x - x0) - (y - y0)).abs() * 0.707 - 0.55 * s).max(((x - x0).powi(2) + (y - y0).powi(2)).sqrt() - 2.5 * s));
    }
    // the label and its stripes
    let label = |x: f32, y: f32| round_box(x - SIDE * s, y - TOP * s, wf - 2.0 * SIDE * s, hf - (TOP + LOW) * s, [5.0 * s; 4]);
    lay(SIDE * s, wf - SIDE * s, TOP * s, hf - LOW * s, rgb(tape::CREAM), &label);
    for (i, c) in [tape::RED, tape::ORANGE, tape::SUN].into_iter().enumerate() {
        let (a, b) = ((TOP + BANDS / 3.0 * i as f32) * s, (TOP + BANDS / 3.0 * (i + 1) as f32) * s);
        lay(SIDE * s, wf - SIDE * s, a, b, rgb(c), &|x, y| label(x, y).max(a - y).max(y - b));
    }
    // the window: both reels, the tape between them
    let Some(&(a, b)) = parts.get(1) else { return };
    let (a, b, y0, y1) = (a as f32, b as f32, (TOP + BANDS + 2.0) * s, hf - (LOW + 2.0) * s);
    let hole = |x: f32, y: f32| round_box(x - a, y - y0, b - a, y1 - y0, [(y1 - y0) / 2.0; 4]);
    lay(a, b, y0, y1, [211.0, 185.0, 162.0], &hole);
    lay(a, b, y0, y1, deep, &|x, y| hole(x, y) + 1.4 * s);
    let (done, mid) = (f32::from_bits(DONE.load(Relaxed)), (y0 + y1) / 2.0);
    let (x0, x1) = (a + REEL_X * s, b - REEL_X * s);
    let line = y1 - 5.0 * s;
    lay(x0, x1, line - s, line + s, rgb(tape::TAPE), &|_, y| (y - line).abs() - 0.8 * s);
    let area = (HUB + MOST).powi(2) - HUB * HUB;
    let turn = if playing() { (t * 74.0).rem_euclid(60.0) as f32 } else { 0.0 };
    for (x, k, on) in [(x0, 1.0 - done, 0.0), (x1, done, 24.0)] {
        let (n, pic) = tape::reel_px(HUB * s, ((HUB * HUB + area * k).sqrt() - HUB) * s, turn + on, deep);
        let (left, top) = ((x - n as f32 / 2.0).round() as i32, (mid - n as f32 / 2.0).round() as i32);
        for y in 0..n {
            for x in 0..n {
                let (tx, ty, src) = (left + x, top + y, pic[(y * n + x) as usize]);
                if src >> 24 == 0 || !cols.contains(&tx) || !(0..h).contains(&ty) {
                    continue;
                }
                let d = &mut px[(ty * w + tx) as usize];
                let k = 255 - (src >> 24);
                let ch = |sh: u32| (src >> sh & 255) + ((*d >> sh & 255) * k + 127) / 255;
                *d = ch(24).min(255) << 24 | ch(16).min(255) << 16 | ch(8).min(255) << 8 | ch(0).min(255);
            }
        }
    }
}

/// The columns the reels turn in.
fn reel_cols(s: f32, (a, b): (i32, i32)) -> [Range<i32>; 2] {
    let half = ((HUB + MOST + 1.5) * s).ceil() as i32;
    let (x0, x1) = (a + (REEL_X * s) as i32, b - (REEL_X * s) as i32);
    [x0 - half..x0 + half + 1, x1 - half..x1 + half + 1]
}

/// The moment `t` drawn into the frame; the columns to show.
pub(super) fn spin(px: &mut [u32], w: i32, h: i32, s: f32, parts: &[(i32, i32)], t: f64) -> Vec<(i32, i32)> {
    let Some(&at) = parts.get(1) else { return Vec::new() };
    reel_cols(s, at)
        .into_iter()
        .map(|c| {
            let c = c.start.max(0)..c.end.min(w);
            body(px, w, h, s, parts, t, c.clone());
            (c.start, c.end)
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn turning_changes_only_the_reels_and_is_what_a_full_frame_shows() {
        for s in [1.0f32, 1.25, 2.0] {
            let (w, h) = ((1400.0 * s) as i32, (62.0 * s) as i32);
            let parts = [(0, w), ((530.0 * s) as i32, (870.0 * s) as i32)];
            let mut a = vec![0u32; (w * h) as usize];
            play(true, 0.3);
            body(&mut a, w, h, s, &parts, 0.0, 0..w);
            let was = a.clone();
            let cols = spin(&mut a, w, h, s, &parts, 0.21);
            for y in 0..h {
                for x in 0..w {
                    let i = (y * w + x) as usize;
                    if a[i] != was[i] {
                        assert!(cols.iter().any(|c| (c.0..c.1).contains(&x)), "{x},{y} is no reel");
                    }
                }
            }
            assert!(a != was);
            let mut full = vec![0u32; (w * h) as usize];
            body(&mut full, w, h, s, &parts, 0.21, 0..w);
            assert!(full == a, "the reels are drawn the same either way");
            play(false, 0.0);
            for p in &a {
                assert!([p >> 16 & 255, p >> 8 & 255, p & 255].iter().all(|&c| c <= p >> 24), "{p:08X}");
            }
            assert_eq!(a[0], 0, "round upper corners");
            assert_eq!(a[(h / 2 * w + (100.0 * s) as i32) as usize], 0xFFF4_E4CF, "the label is paper");
        }
    }
}
