//! The beach (`scene=3`, `folders=3` in panel.txt): deep water over a strip of sand, wooden planks, wet sand under what is
//! chosen, a turtle that comes to it, folders that are chests. The things are pictures (beach.bin, twice their size), the
//! surfaces are worked out from three textures; both once per size, then only copied.

use super::{C, len, mix, over, step};
use crate::style::{Pal, rgb, scene_cfg};
use std::cell::RefCell;
use windows_sys::Win32::Foundation::RECT;
use windows_sys::Win32::Graphics::Gdi::*;

static OWN: &[u8] = include_bytes!("beach.bin");
/// The pictures here; the bar has a set of its own.
pub fn own() -> &'static [u8] { OWN }
pub const TURTLE: usize = 0;
pub const SHELL: usize = 1;
pub const STAR: usize = 2;
const CHEST: usize = 3;
const DRY: usize = 4;
const WET: usize = 5;
const OAK: usize = 6;

pub const CREAM: u32 = rgb(253, 243, 223);
pub const INK: u32 = rgb(58, 34, 18);
pub const CORAL: u32 = rgb(232, 105, 92);
pub const SUN: u32 = rgb(255, 198, 92);
pub const SEA: u32 = rgb(31, 169, 180);

/// The windows are the beach.
pub fn on() -> bool { scene_cfg().beach }

/// What is written on sand, and on wood.
pub static SAND: Pal = Pal { bg: rgb(240, 216, 168), line: rgb(203, 164, 108), hover: rgb(228, 198, 143), active: rgb(214, 178, 118), accent: rgb(12, 122, 146), text: INK, dim: rgb(112, 78, 44) };
pub static WOOD: Pal = Pal { bg: rgb(104, 64, 38), line: rgb(70, 40, 22), hover: rgb(126, 80, 48), active: rgb(142, 92, 56), accent: rgb(255, 170, 120), text: CREAM, dim: rgb(226, 197, 158) };
pub fn sand() -> super::tape::Paper { super::tape::sheet(2) }
pub fn wood() -> super::tape::Paper { super::tape::sheet(3) }

// ---- pictures

struct Art { w: usize, h: usize, px: &'static [u8] }

fn art(raw: &'static [u8], n: usize) -> Art {
    let word = |i: usize| u32::from_le_bytes([raw[i], raw[i + 1], raw[i + 2], raw[i + 3]]) as usize;
    let mut at = 4 + word(0) * 8;
    for i in 0..n { at += word(4 + i * 8) * word(8 + i * 8) * 4; }
    let (w, h) = (word(4 + n * 8), word(8 + n * 8));
    Art { w, h, px: &raw[at..at + w * h * 4] }
}
impl Art {
    fn one(&self, x: i32, y: i32) -> [f32; 4] {
        if x < 0 || y < 0 || x as usize >= self.w || y as usize >= self.h { return [0.0; 4]; }
        let i = (y as usize * self.w + x as usize) * 4;
        [self.px[i] as f32, self.px[i + 1] as f32, self.px[i + 2] as f32, self.px[i + 3] as f32]
    }
    fn at(&self, x: f32, y: f32) -> [f32; 4] {
        let (x, y) = (x - 0.5, y - 0.5);
        let (ix, iy) = (x.floor(), y.floor());
        let (fx, fy, ix, iy) = (x - ix, y - iy, ix as i32, iy as i32);
        let (a, b, c, d) = (self.one(ix, iy), self.one(ix + 1, iy), self.one(ix, iy + 1), self.one(ix + 1, iy + 1));
        std::array::from_fn(|i| (a[i] * (1.0 - fx) + b[i] * fx) * (1.0 - fy) + (c[i] * (1.0 - fx) + d[i] * fx) * fy)
    }
    /// A dot of a texture that goes on without an end (every other tile is turned over).
    fn cloth(&self, x: i32, y: i32) -> C {
        let fold = |v: i32, n: i32| { let v = v.rem_euclid(2 * n); if v < n { v } else { 2 * n - 1 - v } };
        let p = self.one(fold(x, self.w as i32), fold(y, self.h as i32));
        [p[2], p[1], p[0]]
    }
}

/// The size of picture `n`, in its own dots (two to a logical px).
pub fn size(raw: &'static [u8], n: usize) -> (f32, f32) { let a = art(raw, n); (a.w as f32, a.h as f32) }

/// Picture `n` filling `w` x `h` px. Premultiplied.
pub fn scaled(raw: &'static [u8], n: usize, w: i32, h: i32) -> Vec<u32> { turned(raw, n, (w as f32, h as f32), w, h, 0.0) }
/// The picture at the size `to`, turned by `lean` in the middle of a box of `w` x `h` px.
fn turned(raw: &'static [u8], n: usize, to: (f32, f32), w: i32, h: i32, lean: f32) -> Vec<u32> {
    let a = art(raw, n);
    let (kx, ky) = (a.w as f32 / to.0, a.h as f32 / to.1);
    let m = (kx.max(ky).ceil() as i32).clamp(1, 16); // so many looks at the picture for a dot, each way
    let (sin, cos) = lean.sin_cos();
    let mut out = Vec::with_capacity((w * h) as usize);
    for y in 0..h {
        for x in 0..w {
            let mut s = [0.0f32; 4];
            for j in 0..m {
                for i in 0..m {
                    let (dx, dy) = (x as f32 + (i as f32 + 0.5) / m as f32 - w as f32 / 2.0, y as f32 + (j as f32 + 0.5) / m as f32 - h as f32 / 2.0);
                    let p = a.at((dx * cos + dy * sin + to.0 / 2.0) * kx, (dy * cos - dx * sin + to.1 / 2.0) * ky);
                    for c in 0..4 { s[c] += p[c]; }
                }
            }
            let v = s.map(|v| (v / (m * m) as f32 + 0.5) as u32);
            out.push(v[3] << 24 | v[2].min(v[3]) << 16 | v[1].min(v[3]) << 8 | v[0].min(v[3]));
        }
    }
    out
}

/// A folder as a chest, `n` px square.
pub fn chest(n: i32) -> Vec<u32> { scaled(OWN, CHEST, n, n) }

// ---- surfaces

fn put_dot(p: &mut u32, c: C, a: f32) { *p = over(*p, c.map(|v| v.clamp(0.0, 255.0)), a); }
fn lit(c: C, k: f32) -> C { c.map(|v| v * k) }
/// How far (x, y) is outside a box with round corners.
fn round(x: f32, y: f32, w: f32, h: f32, r: f32) -> f32 {
    let (qx, qy) = ((x - w / 2.0).abs() - w / 2.0 + r, (y - h / 2.0).abs() - h / 2.0 + r);
    qx.max(qy).min(0.0) + len(qx.max(0.0), qy.max(0.0)) - r
}
fn each(w: i32, h: i32, mut f: impl FnMut(i32, i32, f32, f32, &mut u32)) -> Vec<u32> {
    let mut px = vec![0u32; (w.max(0) * h.max(0)) as usize];
    for y in 0..h { for x in 0..w { f(x, y, x as f32 + 0.5, y as f32 + 0.5, &mut px[(y * w + x) as usize]); } }
    px
}
fn shoreline(x: f32, s: f32) -> f32 { (7.0 + 4.0 * (x * 0.021 / s).sin() + 2.4 * (x * 0.047 / s + 1.0).sin()) * s }

/// Deep water with light falling into it.
pub fn deep_px(w: i32, h: i32) -> Vec<u32> {
    each(w, h, |_, _, x, y, p| {
        let v = y / h as f32;
        let mut c = mix([17.0, 82.0, 109.0], [8.0, 45.0, 67.0], v);
        for q in [0.16, 0.46, 0.78] {
            let from = w as f32 * (q - 0.13 * v);
            let wide = w as f32 * (0.05 + 0.06 * v);
            c = mix(c, [255.0; 3], 0.035 * step((x - from - wide / 2.0).abs() - wide / 2.0) * (1.0 - 0.5 * v));
        }
        put_dot(p, c, 1.0);
    })
}
/// A strip of sand with the water's edge on it.
pub fn band_px(w: i32, h: i32, s: f32) -> Vec<u32> {
    let t = art(OWN, DRY);
    each(w, h, |ix, iy, x, y, p| {
        let d = shoreline(x, s) - y;
        put_dot(p, lit(t.cloth(ix, iy), 1.05 - 0.2 * y / h as f32), step(d));
        put_dot(p, [160.0, 244.0, 234.0], 0.6 * step(d.abs() - 1.0 * s));
    })
}
/// Sand all over, the sea at its lower end.
pub fn beach_px(w: i32, h: i32, s: f32) -> Vec<u32> {
    let t = art(OWN, DRY);
    each(w, h, |ix, iy, x, y, p| {
        let v = y / h as f32;
        put_dot(p, lit(t.cloth(ix, iy), 1.06 - 0.12 * v), 1.0);
        let d = h as f32 - 26.0 * s + shoreline(x, s) - y;
        let k = (-d / (26.0 * s)).clamp(0.0, 1.0);
        put_dot(p, mix([88.0, 214.0, 212.0], [18.0, 126.0, 160.0], k), step(d));
        put_dot(p, [255.0, 252.0, 244.0], step(d.abs() - 1.7 * s));
        put_dot(p, [150.0, 104.0, 56.0], 0.25 * step((d - 5.0 * s).abs() - 3.0 * s)); // the sand is wet where the water was
    })
}
/// Wet sand under what is chosen.
pub fn wet_px(w: i32, h: i32, s: f32) -> Vec<u32> {
    let t = art(OWN, WET);
    each(w, h, |ix, iy, x, y, p| {
        let swell = 1.2 * s * (x * 0.03 / s).sin();
        let d = round(x, y, w as f32, h as f32 - 1.5 * s, (8.0 * s).min(h as f32 / 2.0)) + 1.2 * s + swell * 0.6;
        put_dot(p, [150.0, 240.0, 232.0], 0.55 * step(round(x, y - 1.3 * s, w as f32, h as f32 - 1.5 * s, (8.0 * s).min(h as f32 / 2.0)) + 1.2 * s + swell * 0.6));
        put_dot(p, lit(t.cloth(ix + 40, iy + 9), 1.06 - 0.2 * y / h as f32), step(d));
    })
}
/// A plank; `seed`: which part of the tree.
pub fn plank_px(w: i32, h: i32, s: f32, rad: f32, dark: bool, seed: i32) -> Vec<u32> {
    let t = art(OWN, OAK);
    each(w, h, |ix, iy, x, y, p| {
        let d = round(x, y, w as f32, h as f32, rad);
        let k = if dark { 0.66 } else { 1.0 } * (1.1 - 0.24 * y / h as f32);
        put_dot(p, [40.0, 20.0, 8.0], step(d));
        put_dot(p, lit(t.cloth(ix + seed * 211, iy + seed * 23), k), step(d + 1.1 * s));
        put_dot(p, [255.0, 217.0, 164.0], 0.32 * step((y - 1.9 * s).abs() - 0.6 * s) * step(d + 3.0 * s));
    })
}
/// The open tab: a mound of sand.
pub fn mound_px(w: i32, h: i32, s: f32) -> Vec<u32> {
    let t = art(OWN, DRY);
    each(w, h, |ix, iy, x, y, p| {
        let side = 7.0 * s * (1.0 - (y / h as f32).powi(3)); // steep sides that flow out into the ground
        put_dot(p, lit(t.cloth(ix, iy + 20), 1.07 - 0.16 * y / h as f32), step(round(x - side, y, w as f32 - 2.0 * side, h as f32 * 2.0, 11.0 * s)));
    })
}
/// A rope that hangs `sag` px through between the two ends of `w` px.
pub fn rope_px(w: i32, sag: f32, s: f32) -> (i32, Vec<u32>) {
    let h = (sag + 8.0 * s).ceil() as i32;
    (h, each(w, h, |_, _, x, y, p| {
        let k = x / w as f32;
        let d = (y - 4.0 * s - sag * 4.0 * k * (1.0 - k)).abs();
        put_dot(p, [92.0, 60.0, 28.0], step(d - 2.6 * s));
        let twist = 0.5 + 0.5 * ((x + y * 1.4) / (1.5 * s)).sin();
        put_dot(p, mix([222.0, 192.0, 136.0], [150.0, 110.0, 60.0], twist * 0.8), step(d - 1.8 * s));
    }))
}

// ---- into a window

thread_local! {
    static SHEETS: RefCell<Vec<super::Pic>> = const { RefCell::new(Vec::new()) };
    static THINGS: RefCell<Vec<super::Pic>> = const { RefCell::new(Vec::new()) };
}

unsafe fn sheet(dc: HDC, r: RECT, kind: u32, s: f32, extra: u32, make: impl FnOnce(i32, i32) -> Vec<u32>) {
    let (w, h) = (r.right - r.left, r.bottom - r.top);
    if w <= 0 || h <= 0 || w > 8000 || h > 4000 { return; }
    unsafe { super::with_in(&SHEETS, 40, [50, kind, w as u32, h as u32, s.to_bits(), extra, 0, 0], || (w, h, make(w, h)), |src, w, h| super::lay(dc, r.left, r.top, src, w, h, 255)); }
}
/// # Safety
/// `dc` must be a valid device context for the whole call; so for all of these.
pub unsafe fn deep(dc: HDC, r: RECT) { unsafe { sheet(dc, r, 1, 1.0, 0, deep_px) } }
/// # Safety
/// As `deep`.
pub unsafe fn band(dc: HDC, r: RECT, s: f32) {
    // dragged wider, a window makes a new one now and then, not at every step
    let wide = (r.right - r.left + 511) / 512 * 512;
    let saved = unsafe { SaveDC(dc) };
    unsafe {
        IntersectClipRect(dc, r.left, r.top, r.right, r.bottom);
        sheet(dc, RECT { right: r.left + wide, ..r }, 2, s, 0, |w, h| band_px(w, h, s));
        RestoreDC(dc, saved);
    }
}
/// # Safety
/// As `deep`.
pub unsafe fn beach(dc: HDC, r: RECT, s: f32) { unsafe { sheet(dc, r, 3, s, 0, |w, h| beach_px(w, h, s)) } }
/// # Safety
/// As `deep`.
pub unsafe fn wet(dc: HDC, r: RECT, s: f32) { unsafe { sheet(dc, r, 4, s, 0, |w, h| wet_px(w, h, s)) } }
/// # Safety
/// As `deep`.
pub unsafe fn plank(dc: HDC, r: RECT, s: f32, rad: f32, dark: bool, seed: i32) { unsafe { sheet(dc, r, 5, s, rad.to_bits() ^ (seed as u32) << 1 ^ dark as u32, |w, h| plank_px(w, h, s, rad, dark, seed)) } }
/// # Safety
/// As `deep`.
pub unsafe fn mound(dc: HDC, r: RECT, s: f32) { unsafe { sheet(dc, r, 6, s, 0, |w, h| mound_px(w, h, s)) } }
/// A rope from (`x0`, `y`) to (`x1`, `y`).
///
/// # Safety
/// As `deep`.
pub unsafe fn rope(dc: HDC, x0: i32, x1: i32, y: i32, sag: f32, s: f32) {
    let h = (sag + 8.0 * s).ceil() as i32;
    let top = y - (4.0 * s) as i32;
    unsafe { sheet(dc, RECT { left: x0, top, right: x1, bottom: top + h }, 7, s, sag.to_bits(), |w, _| rope_px(w, sag, s).1) }
}
/// Picture `n` of `raw`, its middle at (`cx`, `cy`), `k` px to a logical px, turned by `lean` radians.
///
/// # Safety
/// As `deep`.
pub unsafe fn put(dc: HDC, raw: &'static [u8], n: usize, cx: f32, cy: f32, k: f32, lean: f32) {
    let (w, h) = size(raw, n);
    let (w, h) = (((w * k / 2.0).round() as i32).max(1), ((h * k / 2.0).round() as i32).max(1));
    let (sin, cos) = (lean.sin().abs(), lean.cos().abs());
    let (bw, bh) = if lean == 0.0 { (w, h) } else { ((w as f32 * cos + h as f32 * sin).ceil() as i32 + 2, (w as f32 * sin + h as f32 * cos).ceil() as i32 + 2) };
    let (x, y) = ((cx - bw as f32 / 2.0).round() as i32, (cy - bh as f32 / 2.0).round() as i32);
    unsafe { super::with_in(&THINGS, 90, [52, raw.as_ptr() as usize as u32, n as u32, w as u32, h as u32, lean.to_bits(), 0, 0], || (bw, bh, turned(raw, n, (w as f32, h as f32), bw, bh, lean)), |src, w, h| super::lay(dc, x, y, src, w, h, 255)); }
}
/// The same stretched over `r`.
///
/// # Safety
/// As `deep`.
pub unsafe fn put_in(dc: HDC, raw: &'static [u8], n: usize, r: RECT) {
    let (w, h) = (r.right - r.left, r.bottom - r.top);
    if w <= 0 || h <= 0 || w > 3000 || h > 3000 { return; }
    unsafe { super::with_in(&THINGS, 90, [51, raw.as_ptr() as usize as u32, n as u32, w as u32, h as u32, 0, 0, 0], || (w, h, scaled(raw, n, w, h)), |src, w, h| super::lay(dc, r.left, r.top, src, w, h, 255)); }
}
/// The turtle, its feet at `foot`.
///
/// # Safety
/// As `deep`.
pub unsafe fn turtle(dc: HDC, cx: i32, foot: i32, k: f32) { unsafe { put(dc, OWN, TURTLE, cx as f32, foot as f32 - 15.0 * k, k, 0.0) } }

#[cfg(test)]
mod tests {
    use super::*;

    fn sound(px: &[u32]) -> bool { px.iter().all(|p| [p >> 16 & 255, p >> 8 & 255, p & 255].iter().all(|&c| c <= p >> 24)) }

    #[test]
    fn surfaces_are_whole_at_every_size() {
        for s in [1.0f32, 1.5] {
            let at = |px: &[u32], w: i32, x: i32, y: i32| px[(y * w + x) as usize] >> 24;
            assert!(deep_px(300, 200).iter().all(|p| p >> 24 == 255));
            assert!(beach_px(300, 200, s).iter().all(|p| p >> 24 == 255));
            let b = band_px(600, 60, s);
            assert!(sound(&b) && at(&b, 600, 300, 59) == 255 && at(&b, 600, 100, 0) == 0);
            for (w, h) in [(200, 30), (40, 24)] {
                for px in [wet_px(w, h, s), plank_px(w, h, s, 5.0, false, 1), plank_px(w, h, s, 0.0, true, 2)] { assert!(sound(&px) && at(&px, w, w / 2, h / 2) == 255); }
            }
            let m = mound_px(200, 28, s);
            assert!(sound(&m) && at(&m, 200, 100, 14) == 255 && at(&m, 200, 0, 0) == 0);
            let (h, r) = rope_px(300, 20.0, s);
            assert!(sound(&r) && at(&r, 300, 150, (20.0 + 4.0 * s) as i32) == 255 && h > 20);
        }
    }

    #[test]
    fn chests_are_solid_at_every_size() {
        for n in [16, 20, 24, 32, 48, 96, 256] {
            let px = chest(n);
            assert!(sound(&px));
            assert_eq!(px[0] >> 24, 0);
            assert!(px[(n / 2 * n + n / 2) as usize] >> 24 > 250);
        }
    }

    #[test]
    fn the_pictures_are_whole() {
        let last = art(OWN, OAK);
        assert_eq!(last.px.as_ptr_range().end, OWN.as_ptr_range().end);
        assert!(sound(&turned(OWN, TURTLE, (42.0, 26.0), 52, 40, 0.3)));
    }
}