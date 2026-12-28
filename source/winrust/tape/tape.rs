//! topbar: the bar's windows as cassettes (`scene=2` in panel.txt): paper labels, the keys of a tape deck, reels, a needle.
//! And the halo, the star with its eight broken rays, for what has to be noticed: the chosen window, a notification.

use super::*;
use windows_sys::Win32::Graphics::GdiPlus::{GdipDrawBeziers, GdipDrawLines, GdipFillPolygon, PointF};
use winrust_common::scene::tape::{self, CREAM, INK, ORANGE, RED};

/// The glass style with `scene=2`.
pub(crate) fn on() -> bool {
    mac() && tape::on()
}
/// Start, the calendar and the rest are laid out for a theme: the thread's or the cassette's.
pub(crate) fn dressed() -> bool {
    on() || crate::fate::on()
}

fn argb(c: u32, a: f32) -> u32 {
    ((a.clamp(0.0, 1.0) * 255.0).round() as u32) << 24 | (c & 255) << 16 | (c & 0xFF00) | (c >> 16 & 255)
}
unsafe fn round(dc: HDC, r: RECT, rad: i32, c: u32, a: f32) {
    crate::mac::fill_round(dc, r.left as f32, r.top as f32, (r.right - r.left) as f32, (r.bottom - r.top) as f32, rad as f32, c, a);
}
unsafe fn pen(dc: HDC, c: u32, w: f32, draw: impl FnOnce(*mut GpGraphics, *mut GpPen)) {
    let g = crate::mac::canvas(dc);
    if g.is_null() {
        return;
    }
    let mut p: *mut GpPen = null_mut();
    GdipCreatePen1(argb(c, 1.0), w, UnitPixel, &mut p);
    if !p.is_null() {
        GdipSetPenStartCap(p, LineCapRound);
        GdipSetPenEndCap(p, LineCapRound);
        draw(g, p);
        GdipDeletePen(p);
    }
    GdipDeleteGraphics(g);
}

/// The ground of a window over its glass: paper, or the shell's dark; and a thin rim.
pub(crate) unsafe fn ground(dc: HDC, r: RECT, rad: i32, paper: bool) {
    if paper { round(dc, r, 0, CREAM, 1.0) } else { round(dc, r, 0, pal().bg, 0.95) }
    crate::fate::frame(dc, r, rad as f32, display_scale(), false);
}

/// The mark of the chosen row: "play".
pub(crate) unsafe fn play_mark(dc: HDC, x: i32, cy: i32, c: u32) {
    let s = display_scale();
    let (x, y) = (x as f32, cy as f32);
    poly(dc, &[(x, y - 5.0 * s), (x + 7.5 * s, y), (x, y + 5.0 * s)], c, 1.0);
}

unsafe fn poly(dc: HDC, pts: &[(f32, f32)], c: u32, a: f32) {
    let g = crate::mac::canvas(dc);
    if g.is_null() {
        return;
    }
    fill_poly(g, pts, c, a);
    GdipDeleteGraphics(g);
}
unsafe fn fill_poly(g: *mut GpGraphics, pts: &[(f32, f32)], c: u32, a: f32) {
    let v: Vec<PointF> = pts.iter().map(|&(x, y)| PointF { X: x, Y: y }).collect();
    let mut br: *mut GpSolidFill = null_mut();
    GdipCreateSolidFill(argb(c, a), &mut br);
    if !br.is_null() {
        GdipFillPolygon(g, br as *mut GpBrush, v.as_ptr(), v.len() as i32, FillModeAlternate);
        GdipDeleteBrush(br as *mut GpBrush);
    }
}

/// The halo as polygons around (0, 0), `r` px to the tips of the longer rays, squeezed to `flat` of its height.
pub(crate) fn rays(r: f32, flat: f32) -> Vec<Vec<(f32, f32)>> {
    let mut v = Vec::with_capacity(9);
    let star = |i: usize| {
        let (k, a) = (if i % 2 == 0 { 0.36 } else { 0.36 * 0.24 }, (45.0 * i as f32 - 90.0).to_radians());
        (r * k * a.cos(), r * k * a.sin() * flat)
    };
    v.push((0..8).map(star).collect());
    for (i, deg) in [22.0f32, 68.0, 112.0, 158.0, 202.0, 248.0, 292.0, 338.0].into_iter().enumerate() {
        let (uy, ux) = deg.to_radians().sin_cos();
        let (a, b, w) = (r * 0.42, r * if i % 2 == 0 { 0.82 } else { 1.0 }, r * 0.035 + 0.5);
        let m = a + (b - a) * 0.42;
        v.push([(ux * a, uy * a), (ux * m - uy * w, uy * m + ux * w), (ux * b, uy * b), (ux * m + uy * w, uy * m - ux * w)].map(|(x, y)| (x, y * flat)).to_vec());
    }
    v
}
pub(crate) unsafe fn halo_on(g: *mut GpGraphics, cx: f32, cy: f32, r: f32, flat: f32, c: u32, a: f32) {
    for p in rays(r, flat) {
        fill_poly(g, &p.iter().map(|&(x, y)| (cx + x, cy + y)).collect::<Vec<_>>(), c, a);
    }
}
pub(crate) unsafe fn halo(dc: HDC, cx: f32, cy: f32, r: f32, c: u32) {
    let g = crate::mac::canvas(dc);
    if !g.is_null() {
        halo_on(g, cx, cy, r, 1.0, c, 1.0);
        GdipDeleteGraphics(g);
    }
}

/// How much of the notification's upper left and lower right corner is cut off, logical px.
pub(crate) const CUT: i32 = 14;

/// The rim of a card with two corners cut off.
pub(crate) unsafe fn cut_card(dc: HDC, r: RECT) {
    let (s, c) = (display_scale(), sc(CUT) as f32);
    let d = 0.9 * s;
    let (x0, y0, x1, y1) = (r.left as f32 + d, r.top as f32 + d, r.right as f32 - d, r.bottom as f32 - d);
    let v: Vec<PointF> = [(x0 + c, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1), (x0, y1), (x0, y0 + c), (x0 + c, y0)].iter().map(|&(x, y)| PointF { X: x, Y: y }).collect();
    pen(dc, pal().accent, 1.7 * s, |g, p| { GdipDrawLines(g, p, v.as_ptr(), v.len() as i32); });
}
/// A key of the deck in `r`: up it stands on its shadow, pressed (`down`) it is light and lies lower. How far it moved, px.
pub(crate) unsafe fn key(dc: HDC, r: RECT, down: bool, over: bool) -> i32 {
    let (s, rad) = (display_scale(), sc(5));
    let (depth, dy) = (sc(4), if down { sc(3) } else { 0 });
    round(dc, RECT { top: r.top + depth, ..r }, rad, mix(pal().bg, 0, 0.45), 1.0);
    let top = RECT { top: r.top + dy, bottom: r.bottom - depth + dy, ..r };
    round(dc, top, rad, if down { CREAM } else { pal().line }, 1.0);
    if !down {
        let d = s.max(1.0) as i32;
        round(dc, RECT { left: top.left + d, top: top.top + d, right: top.right - d, bottom: top.bottom - d }, rad - d, if over { mix(pal().active, pal().text, 0.1) } else { pal().active }, 1.0);
    } else if over {
        round(dc, top, rad, 0, 0.05);
    }
    dy - depth / 2
}

/// A slider: the tape goes from the left reel to the right one, the handle stands where it is.
pub(crate) unsafe fn slider(dc: HDC, x0: f32, x1: f32, x: f32, y: f32, s: f32) {
    let k = ((x - x0) / (x1 - x0).max(1.0)).clamp(0.0, 1.0);
    let (hub, most) = (5.0 * s, 6.0 * s);
    let thick = |k: f32| (hub * hub + ((hub + most).powi(2) - hub * hub) * k).sqrt() - hub;
    let bar = |a: f32, b: f32, c: u32| crate::mac::fill_round(dc, a, y - 3.5 * s, (b - a).max(0.0), 7.0 * s, 3.5 * s, c, 1.0);
    bar(x0, x1, mix(pal().bg, 0, 0.45));
    bar(x0, x, ORANGE);
    tape::reel(dc, (x0 + 4.0 * s) as i32, y as i32, hub, thick(1.0 - k), 300.0 * k);
    tape::reel(dc, (x1 - 4.0 * s) as i32, y as i32, hub, thick(k), 300.0 * k);
    crate::mac::fill_round(dc, x - 4.0 * s, y - 10.0 * s, 8.0 * s, 20.0 * s, 3.0 * s, mix(pal().bg, 0, 0.45), 1.0);
    crate::mac::fill_round(dc, x - 3.0 * s, y - 9.0 * s, 6.0 * s, 18.0 * s, 2.0 * s, CREAM, 1.0);
}

/// The meter of a tape deck in `r`: a scale, its loud end in red, and the needle at `level` of 100.
pub(crate) unsafe fn meter(dc: HDC, r: RECT, level: i32) {
    let s = display_scale();
    let (w, h) = ((r.right - r.left) as f32, (r.bottom - r.top) as f32);
    // a flat arc: its ends 14 px lower than its middle
    let (half, sag) = (w / 2.0 - 6.0 * s, 14.0 * s);
    let rad = (half * half + sag * sag) / (2.0 * sag);
    let (cx, top) = ((r.left + r.right) as f32 / 2.0, r.top as f32 + (h - 34.0 * s).max(0.0) / 2.0 + 7.0 * s);
    let wide = (half / rad).asin();
    let at = |k: f32, out: f32| { let a = wide * (2.0 * k - 1.0); (cx + (rad + out) * a.sin(), top + rad - (rad + out) * a.cos()) };
    let arc = |from: f32, to: f32| (0..=24).map(|i| at(from + (to - from) * i as f32 / 24.0, 0.0)).map(|(x, y)| PointF { X: x, Y: y }).collect::<Vec<_>>();
    for (a, b, c) in [(0.0, 0.75, INK), (0.75, 1.0, RED)] {
        let v = arc(a, b);
        pen(dc, c, 1.5 * s, |g, p| { GdipDrawLines(g, p, v.as_ptr(), v.len() as i32); });
    }
    for i in 0..=10 {
        let k = i as f32 / 10.0;
        let ((ax, ay), (bx, by)) = (at(k, 0.0), at(k, if i % 5 == 0 { 7.0 } else { 4.5 } * s));
        pen(dc, if i > 7 { RED } else { INK }, 1.5 * s, |g, p| { GdipDrawLine(g, p, ax, ay, bx, by); });
    }
    // the needle turns on an axis far below the glass: only its upper end is seen
    let k = level.clamp(0, 100) as f32 / 100.0;
    let (tip, foot) = (at(k, 4.0 * s), at(k, -26.0 * s));
    pen(dc, RED, 2.4 * s, |g, p| { GdipDrawLine(g, p, foot.0, foot.1, tip.0, tip.1); });
}

/// Today, ringed by hand with a red pen.
pub(crate) unsafe fn ringed(dc: HDC, r: RECT) {
    let s = display_scale();
    let (cx, cy, a, b) = ((r.left + r.right) as f32 / 2.0, (r.top + r.bottom) as f32 / 2.0, (r.right - r.left) as f32 / 2.0 - 1.0 * s, (r.bottom - r.top) as f32 / 2.0 - 3.0 * s);
    let k = 0.56;
    let v: Vec<PointF> = [(-a * 0.95, -b * 0.2), (-a * 0.8, -b * 1.05), (-a * k + a * 0.4, -b * 1.08), (a * 0.1, -b * 1.0), (a * 0.75, -b * 0.92), (a * 1.02, -b * 0.4), (a * 0.98, b * 0.12), (a * 0.92, b * 0.8), (a * k, b * 1.04), (-a * 0.05, b), (-a * 0.7, b * 0.96), (-a * 1.04, b * 0.45), (-a * 0.9, -b * 0.34)]
        .iter().map(|&(x, y)| PointF { X: cx + x, Y: cy + y }).collect();
    pen(dc, RED, 2.0 * s, |g, p| { GdipDrawBeziers(g, p, v.as_ptr(), v.len() as i32); });
}

/// How much of the year is behind on this day, in percent.
pub(crate) fn year_done((y, m, d): (i32, i32, i32)) -> i32 {
    let day = |y, m: u32, d: u32| crate::lunar::days_from_civil(y, m, d);
    let (from, to) = (day(y, 1, 1), day(y + 1, 1, 1));
    (day(y, m as u32, d as u32) - from + 1) * 100 / (to - from)
}
pub(crate) fn year_text(done: i32) -> String {
    if matches!(winrust_common::lang!(), winrust_common::Lang::Ru) { format!("Год записан на {done} %") } else { format!("{done} % of the year is on tape") }
}

// ---- the music in the dock's window

static READING: AtomicBool = AtomicBool::new(false);
thread_local! {
    static HEARD: RefCell<(String, bool, i32)> = const { RefCell::new((String::new(), false, -1)) }; // what the window shows now
}

/// What plays: "title, artist", whether it runs, and how far it is (0..1).
fn song() -> Option<(String, bool, f32)> {
    let m = crate::quick::MEDIA.lock().ok()?.clone()?;
    let on = if m.playing { crate::quick::wall_ms().saturating_sub(m.at) as i64 } else { 0 };
    let done = if m.len > 0 { (m.pos + on).clamp(0, m.len) as f32 / m.len as f32 } else { 0.0 };
    let name = [m.title.trim(), m.artist.trim()].into_iter().filter(|t| !t.is_empty()).collect::<Vec<_>>().join(", ");
    Some((name, m.playing, done))
}

/// Once a second, while the dock is a cassette: asks what plays every other time, and has the dock painted when it changed.
pub(crate) unsafe fn listen(hwnd: HWND) {
    if !on() || IsWindowVisible(hwnd) == 0 || FULLSCREEN.load(Relaxed) {
        liquid::play(false, 0.0);
        return;
    }
    thread_local! { static AGE: Cell<u32> = const { Cell::new(0) }; }
    if AGE.replace(AGE.get().wrapping_add(1)) % 2 == 0 {
        crate::shared::spawn_one(&READING, crate::quick::read_media);
    }
    let (name, playing, done) = song().unwrap_or_default();
    liquid::play(playing, done);
    let now = (name, playing, (done * 200.0) as i32);
    if HEARD.with_borrow(|h| *h != now) {
        HEARD.set(now);
        InvalidateRect(hwnd, null(), 0);
    }
}

/// The song between the reels of the dock's window, from `a` to `b`.
pub(crate) unsafe fn paint_song(dc: HDC, a: i32, b: i32, h: i32, font: HFONT, over: f32) {
    let _night = tape::off();
    let s = display_scale();
    let x = ((liquid::REEL_X + 17.0) * s) as i32;
    let (l, r) = (a + x, b - x);
    let mid = ((liquid::TOP + liquid::BANDS + 2.0) * s + h as f32 - (liquid::LOW + 2.0) * s) / 2.0;
    let now = song().filter(|n| !n.0.is_empty());
    SelectObject(dc, font);
    let quiet = t!("Ничего не играет", "Nothing playing", ar: "لا شيء قيد التشغيل", ja: "再生中のメディアはありません", pt: "Nada em reprodução", zh: "没有正在播放的内容", es: "Nada en reproducción", tw: "目前沒有播放任何內容", uk: "Нічого не відтворюється", fr: "Aucune lecture en cours", de: "Keine Wiedergabe", tr: "Çalan bir şey yok");
    let (name, playing, done) = now.unwrap_or((quiet.to_string(), false, 0.0));
    let up = if done > 0.0 { (5.0 * s) as i32 } else { 0 };
    let half = (10.0 * s) as i32;
    let c = if playing { pal().text } else { pal().dim };
    text(dc, &name, RECT { left: l, top: mid as i32 - half - up, right: r, bottom: mid as i32 + half - up }, mix(c, ORANGE, over), DT_CENTER);
    if done > 0.0 {
        let (y, th, w) = (mid + 6.0 * s, 3.0 * s, (r - l) as f32);
        crate::mac::fill_round(dc, l as f32, y, w, th, th / 2.0, pal().hover, 1.0);
        crate::mac::fill_round(dc, l as f32, y, (w * done).max(th), th, th / 2.0, ORANGE, 1.0);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_year_is_recorded_day_by_day() {
        assert_eq!(year_done((2026, 1, 1)), 0);
        assert_eq!(year_done((2026, 7, 2)), 50);
        assert_eq!(year_done((2026, 12, 28)), 99);
        assert_eq!(year_done((2026, 12, 31)), 100);
        assert_eq!(year_done((2028, 12, 31)), 100);
        assert_eq!(year_text(99), "Год записан на 99 %");
    }

    /// The dock to look at: FATE_SHOTS=<folder> and WINRUST_DATA=<settings>, `-- --ignored cassette_picture`.
    #[test]
    #[ignore]
    fn cassette_picture() {
        unsafe {
            let (mut tok, mut inp): (usize, GdiplusStartupInput) = (0, zeroed());
            inp.GdiplusVersion = 1;
            GdiplusStartup(&mut tok, &inp, null_mut());
            SCALE.set(1.0);
            let mut m = crate::quick::Media::default();
            (m.title, m.artist, m.playing, m.pos, m.len, m.at) = ("Sparkle".into(), "RADWIMPS".into(), true, 150_000, 400_000, crate::quick::wall_ms());
            *crate::quick::MEDIA.lock().unwrap() = Some(m);
            liquid::play(true, 0.38);
            let (w, h) = (1920, crate::mac::bar_height());
            let (bmp, bits) = crate::mac::dib(null_mut(), w, h);
            let dc = CreateCompatibleDC(null_mut());
            let old = SelectObject(dc, bmp);
            liquid::islands(Some(crate::mac::islands(w)));
            liquid::base(null_mut(), bits, w, h, crate::mac::radius(h), liquid::Mat::Bar, true);
            SetBkMode(dc, TRANSPARENT as i32);
            let t = std::time::Instant::now();
            crate::mac::paint(dc, RECT { left: 0, top: 0, right: w, bottom: h }, bar_fonts());
            liquid::finish(null_mut(), bits, w, h);
            eprintln!("{h} px high, painted in {:?}", t.elapsed());
            crate::fate::save("cassette", 0, bits, w, h);
            SelectObject(dc, old);
            DeleteObject(bmp);
            DeleteDC(dc);
        }
    }
    #[test]
    fn the_halo_has_a_star_and_eight_rays_inside_its_circle() {
        let v = rays(100.0, 0.62);
        assert_eq!(v.len(), 9);
        assert!(v.iter().flatten().all(|&(x, y)| x * x + (y / 0.62) * (y / 0.62) <= 100.5 * 100.5));
        assert!(v[1..].iter().all(|p| p.len() == 4));
    }
}
