//! topbar: the bar's windows on the beach (`scene=3` in panel.txt). Start and menus are deep water over a strip of sand, the
//! quick settings are sand with pools that fill when a switch is on, the calendar is a board with tags on ropes, the volume
//! is a wave, a notification is a signpost.

use super::*;
use winrust_common::scene::beach::{self, CREAM, INK};

pub(crate) static ART: &[u8] = include_bytes!("shore.bin");
const PALM: usize = 0;
const SUN: usize = 1;
const POOL: usize = 2;
const WIDE: usize = 4;
pub(crate) const PIN: usize = 6;
const TAG: usize = 7;
pub(crate) const DIAL: usize = 10;
pub(crate) const SHADE: usize = 11;
const WAVE: usize = 12;
const BOARD: usize = 13;
const NAIL: usize = 14;
pub(crate) const COVER: usize = 15;
/// How far the post of a signpost stands out under it, logical px; how deep its point is.
pub(crate) const POST: i32 = 30;
pub(crate) const POINT_W: i32 = 26;
/// The sand under a menu and under Start.
pub(crate) const MENU_SAND: i32 = 24;
const START_SAND: i32 = 76;

pub(crate) fn on() -> bool { mac() && beach::on() }

/// The palette of what is written in window `k`.
pub(crate) fn sheet(k: fly::Kind) -> Option<winrust_common::scene::tape::Paper> {
    match k {
        _ if !on() => None,
        fly::Kind::Quick | fly::Kind::Volume => Some(beach::sand()),
        fly::Kind::Cal => Some(beach::wood()),
        _ => None,
    }
}

/// Planks across `r`, one under the other, with their nails.
pub(crate) unsafe fn boards(dc: HDC, r: RECT, high: i32, dark: bool) {
    let s = display_scale();
    let (mut y, mut n) = (r.top, 0);
    while y < r.bottom {
        let b = (y + high).min(r.bottom);
        let b = if r.bottom - b < high / 3 { r.bottom } else { b };
        beach::plank(dc, RECT { top: y, bottom: b, ..r }, s, 2.0 * s, dark, n);
        for x in [r.left + sc(10), r.right - sc(10)] { beach::put(dc, ART, NAIL, x as f32, (y + b) as f32 / 2.0, s, 0.0); }
        (y, n) = (b, n + 1);
    }
}

/// The ground of window `k` over its glass.
pub(crate) unsafe fn ground(dc: HDC, r: RECT, k: fly::Kind) {
    let s = display_scale();
    match k {
        fly::Kind::Quick | fly::Kind::Volume => beach::beach(dc, r, s),
        fly::Kind::Cal => boards(dc, r, sc(52), true),
        fly::Kind::Menu | fly::Kind::Start => {
            let sand = sc(if k == fly::Kind::Menu { MENU_SAND } else { START_SAND });
            beach::deep(dc, r);
            beach::band(dc, RECT { top: r.bottom - sand, ..r }, s);
            if k == fly::Kind::Menu {
                beach::put(dc, beach::own(), beach::SHELL, (r.left + sc(24)) as f32, (r.bottom - sc(8)) as f32, 0.55 * s, -0.2);
                beach::put(dc, beach::own(), beach::STAR, (r.right - sc(26)) as f32, (r.bottom - sc(7)) as f32, 0.5 * s, 0.3);
            }
        }
        _ => beach::deep(dc, r),
    }
    crate::fate::frame(dc, r, sc(16) as f32, s, false);
}

/// Start's head: the sun beside the search.
pub(crate) unsafe fn start_head(dc: HDC, w: i32, typed: bool) {
    let s = display_scale();
    beach::put(dc, ART, SUN, sc(31) as f32, sc(33) as f32, if typed { 0.8 } else { 0.6 } * s, 0.0);
    let f = RECT { left: sc(56), top: sc(14), right: sc(w - 16), bottom: sc(52) };
    crate::mac::fill_round(dc, f.left as f32, f.top as f32, (f.right - f.left) as f32, (f.bottom - f.top) as f32, sc(19) as f32, rgb(5, 34, 50), 0.85);
}
/// What stands on Start's sand, between the name and the power buttons.
pub(crate) unsafe fn start_sand(dc: HDC, h: i32) {
    let s = display_scale();
    beach::put(dc, ART, PALM, sc(250) as f32, sc(h - 49) as f32, 0.47 * s, 0.0);
    beach::turtle(dc, sc(160), sc(h - 15), 0.8 * s);
    beach::put(dc, beach::own(), beach::SHELL, sc(203) as f32, sc(h - 18) as f32, 0.55 * s, 0.25);
    beach::put(dc, beach::own(), beach::STAR, sc(284) as f32, sc(h - 15) as f32, 0.55 * s, -0.2);
}

/// The palm, its foot at (`cx`, `foot`).
pub(crate) unsafe fn palm(dc: HDC, cx: f32, foot: f32, k: f32) { beach::put(dc, ART, PALM, cx + 13.0 * k, foot - 74.0 * k, k, 0.0); }

/// A switch: a hollow in the sand, full of water while it is on.
pub(crate) unsafe fn pool(dc: HDC, r: RECT, on: bool, over: bool) {
    let wide = r.right - r.left > (r.bottom - r.top) * 2;
    let g = if over { sc(2) } else { 0 };
    beach::put_in(dc, ART, if wide { WIDE } else { POOL } + usize::from(!on), RECT { left: r.left - g, top: r.top - g, right: r.right + g, bottom: r.bottom + g });
}
/// What is written on a pool, and the quieter of the two.
pub(crate) fn pool_ink(on: bool) -> (u32, u32) { if on { (rgb(3, 44, 66), rgb(4, 62, 84)) } else { (INK, rgb(98, 66, 34)) } }

/// A slider: the turtle walks along a groove and leaves water behind.
pub(crate) unsafe fn slider(dc: HDC, x0: f32, x1: f32, x: f32, y: f32, s: f32) {
    let bar = |a: f32, b: f32, y: f32, h: f32, c: u32, k: f32| crate::mac::fill_round(dc, a, y, (b - a).max(0.0), h, h / 2.0, c, k);
    bar(x0 - 4.0 * s, x1 + 4.0 * s, y - 3.0 * s, 10.0 * s, rgb(255, 240, 207), 0.9);
    bar(x0 - 4.0 * s, x1 + 4.0 * s, y - 5.0 * s, 10.0 * s, rgb(168, 122, 66), 1.0);
    if x > x0 { bar(x0 - 4.0 * s, x, y - 5.0 * s, 10.0 * s, rgb(20, 150, 170), 1.0); bar(x0 - 1.0 * s, x - 2.0 * s, y - 4.0 * s, 3.0 * s, rgb(127, 240, 228), 0.8); }
    beach::turtle(dc, x as i32, (y + 5.0 * s) as i32, 0.72 * s);
}

/// How a day hangs on its rope.
#[derive(Clone, Copy, PartialEq)]
pub(crate) enum Day { Past, Next, Today }
pub(crate) unsafe fn tag(dc: HDC, cell: RECT, d: Day, picked: bool, over: bool, zoom: f32) {
    let (s, today) = (display_scale(), d == Day::Today);
    let k = if today { 1.0 } else if picked || over { 0.98 } else { 0.9 } * s * zoom;
    beach::put(dc, ART, TAG + match d { Day::Past => 0, Day::Next => 1, Day::Today => 2 }, (cell.left + cell.right) as f32 / 2.0 + 1.0 * s, (cell.top + cell.bottom) as f32 / 2.0 + 2.0 * s, k, 0.0);
    if picked && !today {
        let (cx, y) = ((cell.left + cell.right) / 2, cell.bottom - sc(3));
        fill(dc, RECT { left: cx - sc(9), top: y, right: cx + sc(9), bottom: y + sc(2) }, beach::CORAL, 0);
    }
}
pub(crate) fn tag_ink(d: Day) -> u32 { match d { Day::Past => rgb(62, 36, 16), Day::Next => INK, Day::Today => rgb(255, 255, 255) } }

/// The volume in a window `w` x `h`: the louder, the higher the wave and the board on it.
pub(crate) unsafe fn volume(dc: HDC, w: i32, h: i32, level: i32, muted: bool, glyph: &str) {
    let s = display_scale();
    let k = if muted { 0.0 } else { level.clamp(0, 100) as f32 / 100.0 };
    let r = RECT { left: 0, top: 0, right: w, bottom: h };
    beach::deep(dc, r);
    beach::put(dc, ART, SUN, w as f32 - 74.0 * s, 12.0 * s, 0.9 * s, 0.0);
    let tall = (h as f32 * (0.26 + 0.9 * k)) as i32;
    beach::put_in(dc, ART, WAVE, RECT { left: 0, top: h - tall, right: w, bottom: h });
    // the board lies on the slope, flat on still water
    let up = tall as f32 / 150.0;
    beach::put(dc, ART, BOARD, w as f32 * 0.47, h as f32 - 97.0 * up - 1.0 * s, 0.5 * s, 1.57 - 0.42 * k);
    SetBkMode(dc, TRANSPARENT as i32);
    let font = |px: i32, wt: i32, face: &str| CreateFontW(-sc(px), 0, 0, 0, wt, 0, 0, 0, 1, 0, 0, 5, 0, wide(face).as_ptr());
    let (g, f) = (font(18, 400, winrust_common::style::icon_face()), font(30, 600, ui_face()));
    let old = SelectObject(dc, g);
    text(dc, glyph, RECT { left: sc(14), top: sc(8), right: sc(44), bottom: sc(38) }, CREAM, DT_CENTER);
    SelectObject(dc, f);
    let say = if muted { 0 } else { level.clamp(0, 100) }.to_string();
    let at = RECT { left: w - sc(110), top: sc(18), right: w - sc(18), bottom: sc(60) };
    text(dc, &say, RECT { left: at.left + sc(1), top: at.top + sc(2), right: at.right + sc(1), bottom: at.bottom + sc(2) }, rgb(4, 30, 46), DT_RIGHT);
    text(dc, &say, at, rgb(255, 255, 255), DT_RIGHT);
    SelectObject(dc, old);
    DeleteObject(g);
    DeleteObject(f);
    crate::fate::frame(dc, r, sc(16) as f32, s, false);
}

/// The signpost a notification is written on: planks as high as the window without its post.
pub(crate) unsafe fn signpost(dc: HDC, r: RECT) {
    let s = display_scale();
    let low = r.bottom - sc(POST);
    beach::plank(dc, RECT { left: sc(34), top: low - sc(6), right: sc(52), bottom: r.bottom + sc(4) }, s, 2.0 * s, true, 3);
    let (rows, h) = (((low as f32 / (32.0 * s)).round() as i32).max(1), low);
    for i in 0..rows { beach::plank(dc, RECT { left: 0, top: h * i / rows, right: r.right, bottom: h * (i + 1) / rows }, s, 0.0, false, i + 4); }
    // the pale chevron before the point
    let g = crate::mac::canvas(dc);
    if !g.is_null() {
        use windows_sys::Win32::Graphics::GdiPlus::{GdipFillPolygon, PointF};
        let (x, d, t, hf) = ((r.right - sc(POINT_W)) as f32, sc(POINT_W) as f32, 7.0 * s, h as f32);
        let v = [(x - 12.0 * s, 0.0), (x - 12.0 * s + t, 0.0), (x - 12.0 * s + t + d, hf / 2.0), (x - 12.0 * s + t, hf), (x - 12.0 * s, hf), (x - 12.0 * s + d, hf / 2.0)].map(|(x, y)| PointF { X: x, Y: y });
        let mut br: *mut GpSolidFill = null_mut();
        GdipCreateSolidFill(0xE0FD_F3DF, &mut br);
        GdipFillPolygon(g, br as *mut GpBrush, v.as_ptr(), v.len() as i32, FillModeAlternate);
        GdipDeleteBrush(br as *mut GpBrush);
        GdipDeleteGraphics(g);
    }
    for y in [14, h * 100 / sc(100) - 14] { beach::put(dc, ART, NAIL, sc(43) as f32, sc(y) as f32, s, 0.0); }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_pictures_are_whole() {
        for n in 0..16 {
            let (w, h) = beach::size(ART, n);
            assert!(w >= 20.0 && h >= 20.0, "{n}");
            assert!(beach::scaled(ART, n, 24, 24).iter().any(|p| p >> 24 > 100), "{n}");
        }
    }

    /// Pictures to look at: FATE_SHOTS=<folder> and WINRUST_DATA=<settings>, `-- --ignored shore_pictures`.
    #[test]
    #[ignore]
    fn shore_pictures() {
        unsafe {
            let (mut tok, mut inp): (usize, GdiplusStartupInput) = (0, zeroed());
            inp.GdiplusVersion = 1;
            GdiplusStartup(&mut tok, &inp, null_mut());
            SCALE.set(1.0);
            let dc = CreateCompatibleDC(null_mut());
            for level in [0, 30, 64, 100] {
                let (w, h) = (320, 104);
                let (bmp, bits) = crate::mac::dib(null_mut(), w, h);
                let old = SelectObject(dc, bmp);
                volume(dc, w, h, level, false, "\u{E995}");
                GdiFlush();
                crate::fate::save("wave", level as usize, bits, w, h);
                SelectObject(dc, old);
                DeleteObject(bmp);
            }
            DeleteDC(dc);
            crate::desk_widgets::pictures();
        }
    }
}