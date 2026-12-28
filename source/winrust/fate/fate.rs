//! topbar: the thread of fate. With `scene=1` in panel.txt the bar's own windows are tied together by one glowing thread:
//! what is switched on is ringed by it, sliders run along it, Alt+Tab hangs the windows on it. This module draws the
//! thread and what goes with it; where it lies is up to each window.

use super::*;
use windows_sys::Win32::Graphics::GdiPlus::{GdipDrawEllipse, GdipDrawLines, GdipDrawPath, GdipSetPenLineJoin, LineJoinRound, PointF};
use winrust_common::scene;

pub(crate) type P = (f32, f32);

/// The windows wear the thread: the glass style with `scene=1`.
pub(crate) fn on() -> bool {
    mac() && scene::on()
}

/// Its light: strokes from wide and faint to narrow, (width in logical px, opacity).
const GLOW: [(f32, f32); 4] = [(10.0, 0.05), (7.0, 0.08), (4.8, 0.13), (3.2, 0.2)];
/// Its own width, logical px.
const CORD: f32 = 1.9;

fn argb(c: u32, a: f32) -> u32 {
    ((a.clamp(0.0, 1.0) * 255.0).round() as u32) << 24 | (c & 255) << 16 | (c & 0xFF00) | (c >> 16 & 255)
}

/// Runs `draw` with a round pen for each stroke of the light and then for the thread itself.
unsafe fn strokes(dc: HDC, s: f32, c: u32, glow: bool, wide: f32, draw: impl Fn(*mut GpGraphics, *mut GpPen)) {
    let g = crate::mac::canvas(dc);
    if g.is_null() {
        return;
    }
    for &(w, a) in GLOW.iter().take(if glow { 4 } else { 0 }).chain([&(wide, 1.0)]) {
        let mut pen: *mut GpPen = null_mut();
        GdipCreatePen1(argb(c, a), (w * s).max(1.0), UnitPixel, &mut pen);
        if pen.is_null() {
            continue;
        }
        GdipSetPenStartCap(pen, LineCapRound);
        GdipSetPenEndCap(pen, LineCapRound);
        GdipSetPenLineJoin(pen, LineJoinRound);
        draw(g, pen);
        GdipDeletePen(pen);
    }
    GdipDeleteGraphics(g);
}

unsafe fn lines(dc: HDC, pts: &[P], s: f32, c: u32, glow: bool, wide: f32) {
    if pts.len() < 2 {
        return;
    }
    let v: Vec<PointF> = pts.iter().map(|&(x, y)| PointF { X: x, Y: y }).collect();
    strokes(dc, s, c, glow, wide, |g, pen| {
        GdipDrawLines(g, pen, v.as_ptr(), v.len() as i32);
    });
}

/// The thread through `pts` (px), glowing; `s` px in a logical px.
pub(crate) unsafe fn cord(dc: HDC, pts: &[P], s: f32) {
    lines(dc, pts, s, pal().accent, true, CORD);
}

/// The same in colour `c` without its light: the part of a slider that is not reached yet.
pub(crate) unsafe fn plain(dc: HDC, pts: &[P], s: f32, c: u32) {
    lines(dc, pts, s, c, false, CORD);
}

/// The night of the palette over a panel's glass: a breath of what is behind it is left.
pub(crate) unsafe fn tint(dc: HDC, r: RECT) {
    crate::mac::fill_round(dc, r.left as f32, r.top as f32, (r.right - r.left) as f32, (r.bottom - r.top) as f32, 0.0, pal().bg, 0.84);
}

/// A ring of the thread around (`cx`, `cy`), `r` px to its middle.
pub(crate) unsafe fn ring(dc: HDC, cx: f32, cy: f32, r: f32, s: f32) {
    strokes(dc, s, pal().accent, true, CORD, |g, pen| {
        GdipDrawEllipse(g, pen, cx - r, cy - r, 2.0 * r, 2.0 * r);
    });
}

/// A frame of the thread just inside `rc`, corners of `rad` px.
pub(crate) unsafe fn frame(dc: HDC, rc: RECT, rad: f32, s: f32, glow: bool) {
    let d = 0.9 * s;
    let (x, y) = (rc.left as f32 + d, rc.top as f32 + d);
    let (w, h) = ((rc.right - rc.left) as f32 - 2.0 * d, (rc.bottom - rc.top) as f32 - 2.0 * d);
    if w <= 0.0 || h <= 0.0 {
        return;
    }
    let path = crate::mac::round_path(x, y, w, h, (rad - d).max(0.0));
    strokes(dc, s, pal().accent, glow, 1.6, |g, pen| {
        GdipDrawPath(g, pen, path);
    });
    GdipDeletePath(path);
}

/// A bead on the thread: a ring of it around the dark, or all of it.
pub(crate) unsafe fn bead(dc: HDC, cx: f32, cy: f32, s: f32, full: bool) {
    let r = 5.0 * s;
    crate::mac::fill_round(dc, cx - r, cy - r, 2.0 * r, 2.0 * r, r, pal().accent, 1.0);
    if !full {
        let r = 3.1 * s;
        crate::mac::fill_round(dc, cx - r, cy - r, 2.0 * r, 2.0 * r, r, pal().bg, 1.0);
    }
}

/// A wave from `x0` to `x1` around `y`, `amp` px high: it starts and ends on the line, so a straight thread can go on from it.
pub(crate) fn wave(x0: f32, x1: f32, y: f32, amp: f32, len: f32, phase: f32) -> Vec<P> {
    let n = ((x1 - x0) / 2.0).ceil().max(1.0) as usize;
    (0..=n)
        .map(|i| {
            let x = x0 + (x1 - x0) * i as f32 / n as f32;
            let ends = ((x - x0).min(x1 - x) / (len * 0.55)).clamp(0.0, 1.0);
            let ends = ends * ends * (3.0 - 2.0 * ends);
            (x, y + amp * ends * ((x - x0) / len * std::f32::consts::TAU + phase).sin())
        })
        .collect()
}

/// A slider: the thread as far as `x` with a knot there, the rest of the way plain.
pub(crate) unsafe fn slider(dc: HDC, x0: f32, x1: f32, x: f32, y: f32, s: f32) {
    plain(dc, &[(x0, y), (x1, y)], s, pal().line);
    cord(dc, &[(x0, y), (x.max(x0 + 1.0), y)], s);
    scene::knot(dc, x.round() as i32, y.round() as i32, 1, s);
}

/// The thread straight from `x0` to `x1` with knot `n` in its middle.
pub(crate) unsafe fn tied(dc: HDC, x0: f32, x1: f32, y: f32, n: u8, s: f32) {
    let (mid, half) = (((x0 + x1) / 2.0).round(), scene::KNOT_W as f32 / 2.0 * s);
    cord(dc, &[(x0, y), (mid - half + s, y)], s);
    cord(dc, &[(mid + half - s, y), (x1, y)], s);
    scene::knot(dc, mid as i32, y.round() as i32, n, s);
}

/// The row under the pointer or the chosen one: a breath of the accent and a mark of it at the left.
pub(crate) unsafe fn row(dc: HDC, rc: RECT, rad: i32, c: u32) {
    let (x, y, w, h) = (rc.left as f32, rc.top as f32, (rc.right - rc.left) as f32, (rc.bottom - rc.top) as f32);
    crate::mac::fill_round(dc, x, y, w, h, rad as f32, c, 0.18);
    let (bar, air) = (sc(3) as f32, (h * 0.2).round());
    crate::mac::fill_round(dc, x, y + air, bar, h - 2.0 * air, bar / 2.0, c, 1.0);
}

/// Text on such a row.
pub(crate) fn ink() -> u32 {
    mix(pal().accent, if style().light() { rgb(0, 0, 0) } else { rgb(255, 255, 255) }, 0.6)
}

/// `n` with the Russian noun it asks for.
pub(crate) fn count_ru(n: u64, one: &str, few: &str, many: &str) -> String {
    let word = match (n % 10, n % 100) {
        (_, 11..=14) => many,
        (1, _) => one,
        (2..=4, _) => few,
        _ => many,
    };
    format!("{n} {word}")
}

fn russian() -> bool {
    matches!(winrust_common::lang!(), winrust_common::Lang::Ru)
}

/// How long ago `then` was (unix seconds, 0 = not known), `midnight`: when today began.
pub(crate) fn ago(then: u64, now: u64, midnight: u64) -> String {
    let ru = russian();
    let gone = now.saturating_sub(then);
    if then == 0 {
        return if ru { "открывали раньше" } else { "earlier" }.into();
    }
    let (minutes, hours) = (gone / 60, gone / 3600);
    if minutes < 1 {
        return if ru { "только что" } else { "just now" }.into();
    }
    if minutes < 60 {
        return if ru { format!("{} назад", count_ru(minutes, "минуту", "минуты", "минут")) } else { format!("{minutes} min ago") };
    }
    if then >= midnight || hours < 5 {
        return if ru { format!("{} назад", count_ru(hours, "час", "часа", "часов")) } else { format!("{hours} h ago") };
    }
    let days = midnight.saturating_sub(then).div_ceil(86_400);
    if days <= 1 {
        return if ru { "вчера" } else { "yesterday" }.into();
    }
    if ru { format!("{} назад", count_ru(days, "день", "дня", "дней")) } else { format!("{days} days ago") }
}

/// What the header of Start says at this hour.
pub(crate) fn greeting(hour: u16) -> &'static str {
    let ru = russian();
    match hour {
        5..=11 => if ru { "Доброе утро" } else { "Good morning" },
        12..=16 => if ru { "Добрый день" } else { "Good afternoon" },
        17..=22 => if ru { "Добрый вечер" } else { "Good evening" },
        _ => if ru { "Доброй ночи" } else { "Good night" },
    }
}

/// The line under the month: how far the New Year is.
pub(crate) fn new_year(today: (i32, i32, i32)) -> String {
    let day = |y, m: u32, d: u32| crate::lunar::days_from_civil(y, m, d);
    let left = day(today.0 + 1, 1, 1) - day(today.0, today.1 as u32, today.2 as u32);
    let ru = russian();
    if (today.1, today.2) == (1, 1) {
        return if ru { "С Новым годом!" } else { "Happy New Year!" }.into();
    }
    if ru { format!("До Нового года {}", count_ru(left as u64, "день", "дня", "дней")) } else { format!("{left} days to the New Year") }
}

/// A frame as a picture for the eye: FATE_SHOTS=<folder>.
#[cfg(test)]
pub(crate) unsafe fn save(name: &str, n: usize, bits: *mut u32, w: i32, h: i32) {
    let px = std::slice::from_raw_parts(bits, (w * h) as usize);
    let mut out = Vec::from(*b"BM");
    for v in [54 + px.len() as u32 * 4, 0, 54, 40, w as u32, (-h) as u32] {
        out.extend_from_slice(&v.to_le_bytes());
    }
    out.extend_from_slice(&[1, 0, 32, 0]);
    for v in [0u32, px.len() as u32 * 4, 2835, 2835, 0, 0] {
        out.extend_from_slice(&v.to_le_bytes());
    }
    out.extend(px.iter().flat_map(|p| p.to_le_bytes()));
    std::fs::write(std::path::PathBuf::from(std::env::var_os("FATE_SHOTS").unwrap()).join(format!("{name}-{n}.bmp")), out).unwrap();
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn russian_counts_take_their_noun() {
        let d = |n| count_ru(n, "день", "дня", "дней");
        assert_eq!([d(1), d(2), d(4), d(5), d(11), d(12), d(21), d(22), d(111), d(365)], ["1 день", "2 дня", "4 дня", "5 дней", "11 дней", "12 дней", "21 день", "22 дня", "111 дней", "365 дней"]);
    }

    #[test]
    fn a_wave_starts_and_ends_on_the_line() {
        let v = wave(10.0, 110.0, 20.0, 6.0, 24.0, 1.3);
        assert_eq!((v[0], v[v.len() - 1]), ((10.0, 20.0), (110.0, 20.0)));
        let far = v.iter().map(|p| (p.1 - 20.0).abs()).fold(0.0, f32::max);
        assert!(far > 5.0 && far <= 6.0, "{far}");
        assert!(wave(10.0, 10.5, 20.0, 6.0, 24.0, 0.0).len() >= 2);
    }

    #[test]
    fn the_last_use_is_told_by_the_calendar_day() {
        let (midnight, now) = (1_000_000, 1_000_000 + 15 * 3600);
        assert_eq!(ago(now - 30, now, midnight), "только что");
        assert_eq!(ago(now - 120, now, midnight), "2 минуты назад");
        assert_eq!(ago(now - 3700, now, midnight), "1 час назад");
        assert_eq!(ago(midnight - 60, now, midnight), "вчера");
        assert_eq!(ago(midnight - 86_400 - 60, now, midnight), "2 дня назад");
        assert_eq!(ago(midnight - 60, midnight + 600, midnight), "11 минут назад");
        assert_eq!(ago(0, now, midnight), "открывали раньше");
    }

    #[test]
    fn the_new_year_is_counted_in_days() {
        assert_eq!(new_year((2026, 12, 28)), "До Нового года 4 дня");
        assert_eq!(new_year((2026, 12, 31)), "До Нового года 1 день");
        assert_eq!(new_year((2027, 1, 1)), "С Новым годом!");
        assert_eq!(new_year((2027, 1, 2)), "До Нового года 364 дня");
    }
}
