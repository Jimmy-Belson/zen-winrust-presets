//! The dock as surfboards stuck in the sand (`shape=12`): one for every app, the clock on a long board lying beside them.
//! The boards are pictures (boards.bin, twice the size they are shown at) put down with the lean and height of the moment;
//! they rock a little: the finished frame is shown with every board's rows moved sideways, more the higher they are.

static RAW: &[u8] = include_bytes!("boards.bin");
const MOUND: usize = 9;
const WATER: usize = 10;
pub(crate) const STAR: usize = 11;
pub(crate) const SHELL: usize = 12;
const SHADOW: usize = 13;
const LONG: usize = 14;
/// How far over the window's lower edge the boards stand.
pub(crate) const FOOT: f32 = 16.0;

struct Pic { w: usize, h: usize, px: &'static [u8] }

fn word(i: usize) -> usize { u32::from_le_bytes([RAW[i], RAW[i + 1], RAW[i + 2], RAW[i + 3]]) as usize }

fn pic(n: usize) -> Pic {
    let count = word(0);
    let mut at = 4 + count * 8;
    for i in 0..n { at += word(4 + i * 8) * word(8 + i * 8) * 4; }
    let (w, h) = (word(4 + n * 8), word(8 + n * 8));
    Pic { w, h, px: &RAW[at..at + w * h * 4] }
}

impl Pic {
    fn one(&self, x: i32, y: i32) -> [f32; 4] {
        if x < 0 || y < 0 || x as usize >= self.w || y as usize >= self.h { return [0.0; 4]; }
        let i = (y as usize * self.w + x as usize) * 4;
        [self.px[i] as f32, self.px[i + 1] as f32, self.px[i + 2] as f32, self.px[i + 3] as f32]
    }
    /// The colour at (x, y), smooth between the dots.
    fn at(&self, x: f32, y: f32) -> [f32; 4] {
        let (x, y) = (x - 0.5, y - 0.5);
        let (ix, iy) = (x.floor(), y.floor());
        let (fx, fy) = (x - ix, y - iy);
        let (ix, iy) = (ix as i32, iy as i32);
        let (a, b, c, d) = (self.one(ix, iy), self.one(ix + 1, iy), self.one(ix, iy + 1), self.one(ix + 1, iy + 1));
        std::array::from_fn(|i| (a[i] * (1.0 - fx) + b[i] * fx) * (1.0 - fy) + (c[i] * (1.0 - fx) + d[i] * fx) * fy)
    }
}

/// Lays a premultiplied colour over a premultiplied pixel.
fn over(p: &mut u32, c: [f32; 4], a: f32) {
    if c[3] * a < 0.5 { return; }
    let k = 1.0 - c[3] * a / 255.0;
    let ch = |i: usize| (c[i] * a + (*p >> (i * 8) & 255) as f32 * k + 0.5).min(255.0) as u32;
    let top = ch(3);
    *p = top << 24 | ch(2).min(top) << 16 | ch(1).min(top) << 8 | ch(0).min(top);
}

struct Paper<'a> { px: &'a mut [u32], w: i32, h: i32 }

impl Paper<'_> {
    /// Puts picture `n` down with its point `pin` at `to`, `sx` by `sy` as large, leaning by `lean`.
    fn put(&mut self, n: usize, to: (f32, f32), pin: (f32, f32), (sx, sy): (f32, f32), lean: f32, a: f32) {
        let p = pic(n);
        let (sin, cos) = lean.sin_cos();
        let ends = [(0.0, 0.0), (p.w as f32, 0.0), (0.0, p.h as f32), (p.w as f32, p.h as f32)].map(|(x, y)| {
            let (u, v) = ((x - pin.0) * sx, (y - pin.1) * sy);
            (to.0 + u * cos - v * sin, to.1 + u * sin + v * cos)
        });
        let low = |f: fn(&(f32, f32)) -> f32| ends.iter().map(f).fold(f32::MAX, f32::min).floor() as i32 - 1;
        let top = |f: fn(&(f32, f32)) -> f32| ends.iter().map(f).fold(f32::MIN, f32::max).ceil() as i32 + 1;
        for y in low(|e| e.1).max(0)..top(|e| e.1).min(self.h) {
            for x in low(|e| e.0).max(0)..top(|e| e.0).min(self.w) {
                let (dx, dy) = (x as f32 + 0.5 - to.0, y as f32 + 0.5 - to.1);
                let c = p.at(pin.0 + (dx * cos + dy * sin) / sx, pin.1 + (dy * cos - dx * sin) / sy);
                over(&mut self.px[(y * self.w + x) as usize], c, a);
            }
        }
    }
    /// The long board from `x0` to `x1`, its middle at `mid`: its ends keep their form, the wood between is cut to length.
    fn long(&mut self, x0: f32, x1: f32, mid: f32, s: f32) {
        let p = pic(LONG);
        let (len, k) = (x1 - x0, 2.0 / s);
        let nose = |d: f32| if d < 70.0 * s { d * k / 0.7 } else { 200.0 + (d - 70.0 * s) * k }; // the point is a little blunter than drawn
        let (left, right) = (12.0, p.w as f32 - 12.0);
        for y in (mid - 32.0 * s) as i32..((mid + 34.0 * s) as i32).min(self.h) {
            for x in ((x0 - 4.0) as i32).max(0)..((x1 + 4.0) as i32).min(self.w) {
                if y < 0 { continue; }
                let d = x as f32 + 0.5 - x0;
                let sy = 62.0 + (y as f32 + 0.5 - mid) * k;
                let t = ((d - len * 0.5) / (40.0 * s) + 0.5).clamp(0.0, 1.0); // one end's wood goes over into the other's
                let a = if t < 1.0 { p.at((left + d * k).min(right - 210.0), sy) } else { [0.0; 4] };
                let b = if t > 0.0 { p.at((right - nose(len - d)).max(left + 70.0), sy) } else { [0.0; 4] };
                over(&mut self.px[(y * self.w + x) as usize], std::array::from_fn(|i| a[i] * (1.0 - t) + b[i] * t), 1.0);
            }
        }
    }
    /// The light disc an app's icon lies on.
    fn disc(&mut self, x: f32, y: f32, r: f32) {
        for py in ((y - r - 5.0) as i32).max(0)..((y + r + 6.0) as i32).min(self.h) {
            for px in ((x - r - 5.0) as i32).max(0)..((x + r + 6.0) as i32).min(self.w) {
                let (dx, dy) = (px as f32 + 0.5 - x, py as f32 + 0.5 - y);
                let i = (py * self.w + px) as usize;
                let far = (dx * dx + (dy - 1.5) * (dy - 1.5)).sqrt() - r;
                over(&mut self.px[i], [2.0 * 0.4, 10.0 * 0.4, 22.0 * 0.4, 102.0], (1.0 - far / 4.0).clamp(0.0, 1.0));
                over(&mut self.px[i], [223.0, 243.0, 253.0, 255.0], (0.5 + r - (dx * dx + dy * dy).sqrt()).clamp(0.0, 1.0) * 0.95);
            }
        }
    }
    fn dot(&mut self, x: f32, y: f32, r: f32) {
        for py in (y - r - 1.0) as i32..((y + r + 2.0) as i32).min(self.h) {
            for px in ((x - r - 1.0) as i32).max(0)..((x + r + 2.0) as i32).min(self.w) {
                let d = ((px as f32 + 0.5 - x).powi(2) + (py as f32 + 0.5 - y).powi(2)).sqrt();
                if py >= 0 { over(&mut self.px[(py * self.w + px) as usize], [69.0, 181.0, 255.0, 255.0], (0.5 + r - d).clamp(0.0, 1.0)); }
            }
        }
    }
}

/// One board: where it is stuck in the sand, its size in px, its lean (radians), which picture, how much it is the one in
/// front, whether its app runs, where its icon lies and the radius of the disc under it (0 without one).
#[derive(Clone, Copy)]
pub(crate) struct Board {
    pub(crate) x: f32,
    pub(crate) y: f32,
    pub(crate) w: f32,
    pub(crate) h: f32,
    pub(crate) lean: f32,
    pub(crate) kind: usize,
    pub(crate) front: f32,
    pub(crate) open: bool,
    pub(crate) icon: (f32, f32),
    pub(crate) disc: f32,
}

/// A picture made once: its place from its anchor, its size, its pixels.
struct Made { key: [u32; 8], x: i32, y: i32, w: i32, h: i32, px: Vec<u32> }
thread_local! {
    static MADE: std::cell::RefCell<Vec<std::rc::Rc<Made>>> = const { std::cell::RefCell::new(Vec::new()) }; // the last used one last
}
/// The picture `key`, made by `make` in a box of `w` x `h` px whose dot (`x`, `y`) is the anchor, unless it is kept.
fn kept(key: [u32; 8], (x, y, w, h): (i32, i32, i32, i32), make: impl FnOnce(&mut Paper)) -> std::rc::Rc<Made> {
    MADE.with_borrow_mut(|v| {
        if let Some(i) = v.iter().position(|m| m.key == key) {
            let m = v.remove(i);
            v.push(m.clone());
            return m;
        }
        let mut px = vec![0u32; (w * h) as usize];
        make(&mut Paper { px: &mut px, w, h });
        let m = std::rc::Rc::new(Made { key, x, y, w, h, px });
        v.push(m.clone());
        if v.len() > 60 { v.remove(0); } // sizes passed through while a board rises
        m
    })
}
/// Lays `m` with its anchor at (`x`, `y`) into `px`.
fn stamp(px: &mut [u32], w: i32, h: i32, m: &Made, x: i32, y: i32) {
    let (left, top) = (x - m.x, y - m.y);
    for j in (-top).max(0)..m.h.min(h - top) {
        let from = &m.px[(j * m.w) as usize..((j + 1) * m.w) as usize];
        let (a, b) = ((-left).max(0), m.w.min(w - left));
        if a >= b { return; }
        let row = ((top + j) * w) as usize;
        for (i, &s) in from[a as usize..b as usize].iter().enumerate() {
            let k = s >> 24;
            if k == 0 { continue; }
            let p = &mut px[row + (left + a) as usize + i];
            if k == 255 { *p = s; continue; }
            let q = 256 - (k + (k >> 7)); // of what is under it
            *p = s + (((*p & 0x00FF_00FF) * q >> 8 & 0x00FF_00FF) | ((*p >> 8 & 0x00FF_00FF) * q & 0xFF00_FF00));
        }
    }
}

/// The surface of the dock: the boards, the long one between `long.0` and `long.1` at the height `long.2`, small things in the sand.
pub(crate) fn boards_body(w: i32, h: i32, s: f32, boards: &[Board], long: (f32, f32, f32), things: &[(usize, f32)]) -> Vec<u32> {
    let mut px = vec![0u32; (w * h) as usize];
    let one = s / 2.0; // the pictures are twice as large
    let q = |v: f32| (v * 4.0).round() as i32 as u32; // a quarter of a px is as fine as it is seen
    let up = |v: f32| v.ceil() as i32;
    for b in boards {
        let k = b.w / 50.0;
        let m = kept([1, q(b.w), q(s * 100.0), (b.front * 32.0).round() as u32, 0, 0, 0, 0], (up(60.0 * s), up(30.0 * s), up(200.0 * s), up(56.0 * s)), |p| {
            let at = (up(60.0 * s) as f32, up(30.0 * s) as f32);
            p.put(SHADOW, at, (24.0, 44.0), (k / 2.0, one), 0.0, 1.0);
            if b.front > 0.01 { p.put(WATER, (at.0, at.1 + 2.0 * s), (100.0, 36.0), (k / 2.0, one), 0.0, b.front); }
        });
        stamp(&mut px, w, h, &m, b.x.round() as i32, b.y.round() as i32);
    }
    for b in boards {
        let (ax, ay) = (up(56.0 * s), up(b.h + 24.0 * s));
        let (dx, dy) = (b.icon.0 - b.x, b.icon.1 - b.y);
        let m = kept([2, b.kind as u32, q(b.w), q(b.h), b.lean.to_bits(), q(b.disc), b.open as u32 | q(s * 100.0) << 1, q(dx) ^ q(dy) << 12], (ax, ay, 2 * ax, ay + up(30.0 * s)), |p| {
            let at = (ax as f32, ay as f32);
            p.put(b.kind, at, (68.0, 264.0), (b.w / 100.0, b.h / 244.0), b.lean, 1.0);
            if b.disc > 0.0 { p.disc(at.0 + dx, at.1 + dy, b.disc); }
            p.put(MOUND, at, (80.0, 36.0), (b.w / 100.0, one), 0.0, 1.0);
            if b.open { p.dot(at.0 - s, at.1 + 7.0 * s, 2.6 * s); }
        });
        stamp(&mut px, w, h, &m, b.x.round() as i32, b.y.round() as i32);
    }
    for &(n, x) in things {
        let r = up(24.0 * s);
        let m = kept([3, n as u32, q(s * 100.0), 0, 0, 0, 0, 0], (r, r, 2 * r, 2 * r), |p| p.put(n, (r as f32, r as f32), (pic(n).w as f32 / 2.0, 36.0), (one, one), 0.0, 1.0));
        stamp(&mut px, w, h, &m, x.round() as i32, (h as f32 - 13.0 * s).round() as i32);
    }
    let (len, tall, pad) = ((long.1 - long.0).round(), up(34.0 * s), up(6.0 * s));
    let m = kept([4, len as u32, q(s * 100.0), 0, 0, 0, 0, 0], (pad, tall, len as i32 + 2 * pad, 2 * tall), |p| p.long(pad as f32, pad as f32 + len, tall as f32, s));
    stamp(&mut px, w, h, &m, long.0.round() as i32, long.2.round() as i32);
    px
}
/// `from` with the rows of every board (`cells`: its columns) moved sideways for the moment `t`.
pub(super) fn rock(from: &[u32], to: &mut [u32], w: i32, h: i32, cells: &[(i32, i32)], s: f32, t: f64) {
    let foot = h as f32 - FOOT * s;
    for (n, &(a, b)) in cells.iter().enumerate() {
        let (a, b) = (a.clamp(0, w), b.clamp(0, w));
        let sway = 1.5 * s * ((t * 1.35).rem_euclid(std::f64::consts::TAU) as f32 + n as f32 * 1.7).sin();
        for y in 0..h {
            let row = (y * w) as usize;
            let d = sway * ((foot - y as f32) / (122.0 * s)).max(0.0);
            let (whole, k) = (d.floor() as i32, ((d - d.floor()) * 256.0) as u32);
            let at = |x: i32| if (a..b).contains(&x) { from[row + x as usize] } else { 0 };
            for x in a..b {
                let (p, q) = (at(x - whole), at(x - whole - 1));
                to[row + x as usize] = if p == q { p } else {
                    let ch = |sh: u32| (((p >> sh & 0x00FF_00FF) * (256 - k) + (q >> sh & 0x00FF_00FF) * k) >> 8 & 0x00FF_00FF) << sh;
                    ch(0) | ch(8)
                };
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_pictures_are_whole() {
        assert_eq!(word(0), 15);
        let p = pic(LONG);
        assert_eq!(p.px.as_ptr_range().end, RAW.as_ptr_range().end);
        for n in 0..9 { assert_eq!((pic(n).w, pic(n).h), (136, 280)); assert_eq!(pic(n).one(68, 140)[3], 255.0); }
    }

    #[test]
    fn boards_stand_whole_and_rock_only_over_the_sand() {
        let (w, h) = (900, 178);
        let b = |x: f32, front: f32| Board { x, y: 160.0, w: 50.0 + 8.0 * front, h: 122.0 + 34.0 * front, lean: 0.03, kind: 1, front, open: true, icon: (x + 2.0, 104.0), disc: 18.0 };
        let px = boards_body(w, h, 1.0, &[b(60.0, 0.0), b(118.0, 1.0)], (300.0, 880.0, 135.0), &[(STAR, 200.0), (SHELL, 230.0)]);
        for p in &px { assert!([p >> 16 & 255, p >> 8 & 255, p & 255].iter().all(|&c| c <= p >> 24)); }
        for (x, y) in [(60, 104), (118, 60), (330, 135), (600, 135), (840, 135)] { assert_eq!(px[(y * w + x) as usize] >> 24, 255, "{x} {y}"); }
        for (x, y) in [(60, 20), (250, 100), (890, 100)] { assert_eq!(px[(y * w + x) as usize], 0, "{x} {y}"); }
        let mut to = px.clone();
        rock(&px, &mut to, w, h, &[(20, 89), (89, 160)], 1.0, 1.0);
        assert!(to != px);
        for y in 0..h as usize { assert_eq!(to[y * 900 + 160..(y + 1) * 900], px[y * 900 + 160..(y + 1) * 900], "the clock lies still"); }
        assert_eq!(to[170 * 900..], px[170 * 900..], "the sand lies still");
    }
}