//! The cassette (`scene=2`, `folders=2` in panel.txt): a paper label with coloured stripes, reels that wind the tape from one
//! to the other, folders that are cassettes in their box. What lies on the paper is painted with a palette of its own.

use super::{C, col, len, mix, over, step};
use crate::style::{Pal, pal, rgb, scene_cfg};
use std::cell::Cell;
use windows_sys::Win32::Foundation::RECT;
use windows_sys::Win32::Graphics::Gdi::*;

pub const CREAM: u32 = rgb(244, 228, 207);
pub const INK: u32 = rgb(58, 29, 46);
pub const RED: u32 = rgb(226, 89, 63);
pub const ORANGE: u32 = rgb(255, 157, 110);
pub const SUN: u32 = rgb(255, 207, 107);
pub const TAPE: u32 = rgb(168, 103, 79);
const WOUND: C = [75.0, 42.0, 36.0];

/// The windows are cassettes.
pub fn on() -> bool {
    scene_cfg().tape
}

// ---- painting on the paper

/// Dark ink on the label, whatever colours the user has.
pub static PAPER: Pal = Pal { bg: CREAM, line: rgb(220, 196, 174), hover: rgb(234, 213, 188), active: rgb(227, 205, 180), accent: RED, text: INK, dim: rgb(118, 82, 92) };

thread_local! {
    static ON_PAPER: Cell<bool> = const { Cell::new(false) };
}

/// While it lives, this thread paints with the paper's palette (`pal()`), or, made by `off`, with the user's again.
pub struct Paper(bool);
pub fn paper() -> Paper {
    Paper(ON_PAPER.replace(true))
}
pub fn off() -> Paper {
    Paper(ON_PAPER.replace(false))
}
impl Drop for Paper {
    fn drop(&mut self) {
        ON_PAPER.set(self.0);
    }
}
pub fn on_paper() -> bool {
    ON_PAPER.get()
}
/// The user's own palette, also while the paper is painted.
pub fn night() -> &'static Pal {
    let _off = off();
    pal()
}

// ---- pictures

/// A reel: its hub of radius `r` px with six teeth, `wound` px of tape around it, `turn` degrees on. Premultiplied, square.
pub fn reel_px(r: f32, wound: f32, turn: f32, hole: C) -> (i32, Vec<u32>) {
    let n = (2.0 * (r + wound)).ceil() as i32 + 2;
    let (mid, all) = (n as f32 / 2.0, r + wound);
    let (sin, cos) = turn.to_radians().sin_cos();
    let mut px = vec![0u32; (n * n) as usize];
    for y in 0..n {
        for x in 0..n {
            let (dx, dy) = (x as f32 + 0.5 - mid, y as f32 + 0.5 - mid);
            let d = len(dx, dy);
            let p = &mut px[(y * n + x) as usize];
            if wound > 0.3 {
                let ring = 0.5 + 0.5 * ((d - r) * 2.4).cos();
                *p = over(*p, mix(WOUND, [112.0, 68.0, 57.0], ring * 0.7), step(d - all));
            }
            let hub = step(d - r);
            if hub <= 0.0 {
                continue;
            }
            *p = over(*p, col(CREAM), hub);
            // in the frame of the nearest tooth
            let (ux, uy) = (dx * cos + dy * sin, dy * cos - dx * sin);
            let a = (uy.atan2(ux) / std::f32::consts::FRAC_PI_3).round() * std::f32::consts::FRAC_PI_3;
            let (along, across) = (ux * a.cos() + uy * a.sin(), (uy * a.cos() - ux * a.sin()).abs());
            let tooth = (across - r * 0.13).max(r * 0.62 - along).max(along - r * 0.96);
            *p = over(*p, hole, step(tooth).max(step(d - r * 0.42)));
        }
    }
    (n, px)
}

/// A box with round corners as a distance, px.
fn plate(x: f32, y: f32, (x0, y0, w, h): (f32, f32, f32, f32), r: f32) -> f32 {
    let (qx, qy) = ((x - x0 - w / 2.0).abs() - w / 2.0 + r, (y - y0 - h / 2.0).abs() - h / 2.0 + r);
    qx.max(qy).min(0.0) + len(qx.max(0.0), qy.max(0.0)) - r
}

/// A folder as a cassette in its box, `n` px square.
pub fn case_px(n: i32, shell: C, rim: C) -> Vec<u32> {
    let k = n as f32 / 64.0; // drawn on a 64 unit square
    let line = (1.1 * k).max(0.55);
    let mut px = vec![0u32; (n * n) as usize];
    for y in 0..n {
        for x in 0..n {
            let (fx, fy) = ((x as f32 + 0.5) / k, (y as f32 + 0.5) / k);
            let p = &mut px[(y * n + x) as usize];
            // the box behind: a tab and an edge
            let tab = plate(fx, fy, (4.0, 11.0, 23.0, 14.0), 3.0).min(plate(fx, fy, (4.0, 16.0, 56.0, 14.0), 3.0)) * k;
            *p = over(*p, mix(shell, [0.0; 3], 0.28), step(tab));
            let body = plate(fx, fy, (4.0, 20.0, 56.0, 37.0), 5.0) * k;
            *p = over(*p, rim, step(body));
            *p = over(*p, shell, step(body + 2.0 * line));
            *p = over(*p, col(CREAM), step(plate(fx, fy, (9.5, 25.0, 45.0, 17.5), 2.0) * k));
            for (i, c) in [RED, ORANGE, SUN].into_iter().enumerate() {
                *p = over(*p, col(c), step(plate(fx, fy, (9.5, 27.5 + 4.2 * i as f32, 45.0, 3.0), 0.0) * k));
            }
            *p = over(*p, col(TAPE), step(plate(fx, fy, (22.0, 48.2, 20.0, 2.6), 0.0) * k));
            for cx in [21.5, 42.5] {
                let d = len(fx - cx, fy - 49.5);
                *p = over(*p, col(CREAM), step((d - 4.4) * k));
                *p = over(*p, shell, step((d - 1.7) * k));
            }
        }
    }
    px
}

/// The case in the palette's colours.
pub fn case(n: i32) -> Vec<u32> {
    let p = pal();
    case_px(n, col(p.active), col(p.accent))
}

// ---- into a window

/// The stripes of the label, filling `r` from top to bottom.
///
/// # Safety
/// `dc` must be a valid device context for the whole call.
pub unsafe fn stripes(dc: HDC, r: RECT) {
    let h = r.bottom - r.top;
    for (i, c) in [RED, ORANGE, SUN].into_iter().enumerate() {
        let i = i as i32;
        let band = RECT { top: r.top + h * i / 3, bottom: r.top + h * (i + 1) / 3, ..r };
        unsafe {
            let b = CreateSolidBrush(c);
            FillRect(dc, &band, b);
            DeleteObject(b);
        }
    }
}

/// A reel with its middle at (`cx`, `cy`), all lengths in px; `turn` in degrees (it looks the same every 60).
///
/// # Safety
/// `dc` must be a valid device context for the whole call.
pub unsafe fn reel(dc: HDC, cx: i32, cy: i32, r: f32, wound: f32, turn: f32) {
    let (r, wound, turn) = ((r * 4.0).round() / 4.0, (wound.max(0.0) * 4.0).round() / 4.0, (turn.rem_euclid(60.0) / 2.0).round() * 2.0);
    let hole = night().bg;
    unsafe {
        super::with_in(&super::REELS, 60, [4, r.to_bits(), wound.to_bits(), turn.to_bits(), hole, 0, 0, 0], || { let (n, px) = reel_px(r, wound, turn, col(hole)); (n, n, px) }, |src, w, h| super::lay(dc, cx - w / 2, cy - h / 2, src, w, h, 255));
    }
}

/// The tape between two reels in the middle of `r`: `done` (0..1) of it has gone from the left one to the right one.
///
/// # Safety
/// `dc` must be a valid device context for the whole call.
pub unsafe fn reels(dc: HDC, r: RECT, hub: f32, most: f32, done: f32, s: f32) {
    let done = done.clamp(0.0, 1.0);
    let cy = (r.top + r.bottom) / 2;
    let (x0, x1) = (r.left + (hub + most).ceil() as i32, r.right - (hub + most).ceil() as i32);
    let y = cy + (hub + 1.0) as i32;
    unsafe {
        let b = CreateSolidBrush(TAPE);
        FillRect(dc, &RECT { left: x0, top: y, right: x1, bottom: y + (1.6 * s).round().max(1.0) as i32 }, b);
        DeleteObject(b);
        // the wound tape keeps its area: that is how thick each reel gets
        let area = (hub + most).powi(2) - hub * hub;
        let thick = |k: f32| (hub * hub + area * k).sqrt() - hub;
        reel(dc, x0, cy, hub, thick(1.0 - done), 10.0);
        reel(dc, x1, cy, hub, thick(done), 34.0);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sound(px: &[u32]) -> bool {
        px.iter().all(|p| [p >> 16 & 255, p >> 8 & 255, p & 255].iter().all(|&c| c <= p >> 24))
    }

    #[test]
    fn a_reel_is_round_and_the_same_every_sixth_turn() {
        for (r, wound) in [(4.5, 0.0), (8.0, 6.0), (9.0, 12.5)] {
            let (n, a) = reel_px(r, wound, 0.0, [0.0; 3]);
            let (_, b) = reel_px(r, wound, 60.0, [0.0; 3]);
            assert!(sound(&a));
            assert_eq!(a[0], 0);
            assert_eq!(a[(n / 2 * n + n / 2) as usize] >> 24, 255);
            let off = a.iter().zip(&b).map(|(x, y)| (x & 255).abs_diff(y & 255)).max().unwrap();
            assert!(off <= 3, "{off}");
            assert!(a != reel_px(r, wound, 30.0, [0.0; 3]).1);
        }
    }

    #[test]
    fn cases_are_solid_at_every_size() {
        for n in [16, 20, 24, 32, 48, 96, 256] {
            let px = case_px(n, [99.0, 50.0, 127.0], [224.0, 127.0, 214.0]);
            assert!(sound(&px));
            assert_eq!(px[0] >> 24, 0);
            assert_eq!(px[(n / 2 * n + n / 2) as usize] >> 24, 255);
        }
    }

    #[test]
    fn the_paper_is_left_as_it_was_found() {
        assert!(!on_paper());
        {
            let _a = paper();
            assert_eq!(pal().bg, CREAM);
            assert!(night().bg != CREAM || crate::style::panel_cfg().color == CREAM);
            {
                let _b = off();
                assert!(!on_paper());
            }
            assert!(on_paper());
        }
        assert!(!on_paper());
    }
}
