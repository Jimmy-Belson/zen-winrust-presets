//! Alt+Tab on the thread of fate: the windows in a row inside one dark frame, tied to each other by knots, the chosen one
//! larger and lit. The name is under the picture.

use super::*;
use super::icons::{Thumbnail, card_icon, fit_thumbnail};
use crate::{fate, mac::fill_round};

/// A picture at rest, in halves of the hover previews' size like the plain grid (see `lay`), logical px.
const PIC: (f32, f32) = (196.0, 118.0);
/// How much larger the chosen one is.
const GROW: f32 = 1.22;
const NAME: f32 = 30.0; // the row under a picture
const AIR: f32 = 12.0; // between two rows
const GAP_W: f32 = 52.0; // a knot and what ties it to both sides
const EDGE: f32 = 28.0; // from the frame to the cards
const RAD: f32 = 9.0;

/// Where everything is, px from the window's corner.
pub(crate) struct Hang {
    w: i32,
    h: i32,
    cards: Vec<RECT>,         // picture and name
    ties: Vec<(f32, f32, f32)>, // from the right side of a card to the left side of the next, and at what height
    s: f32,
}

/// The picture's place in card `c`.
fn picture(c: &RECT, s: f32) -> RECT {
    RECT { bottom: c.bottom - (NAME * s) as i32, ..*c }
}

/// Lays `n` cards with pictures of `cw` x `ch` px (unless they have to shrink) into at most `aw` x `ah`, card `sel`
/// chosen. The size of the whole does not depend on which one that is.
fn hang(n: usize, sel: usize, (aw, ah): (i32, i32), (cw, ch): (f32, f32), s: f32) -> Hang {
    let (gap, more, edge, name) = ((GAP_W * s) as i32, cw * (GROW - 1.0), EDGE * s, (NAME * s) as i32);
    let cell = ch * GROW + name as f32 + AIR * s;
    let (at, tw, th) = grid(n, aw - (2.0 * edge + more) as i32, ah - (2.0 * edge) as i32 + gap, cw as i32, cell as i32 - gap, gap);
    let mut out = Hang { w: 1, h: 1, cards: Vec::with_capacity(n), ties: vec![], s };
    let Some(first) = at.first() else { return out };
    let (cw, tall) = ((first.right - first.left) as f32, (first.bottom - first.top + gap) as f32); // everything shrinks with the cards
    let more = cw * (GROW - 1.0);
    let ch = ((tall - name as f32 - AIR * s) / GROW).max(8.0 * s);
    out.w = (tw as f32 + more + 2.0 * edge).ceil() as i32;
    out.h = ((th + gap) as f32 - AIR * s + 2.0 * edge).ceil() as i32;
    let mut i = 0;
    while i < n {
        let m = at[i..].iter().take_while(|r| r.top == at[i].top).count();
        let has = (i..i + m).contains(&sel);
        let row = m as f32 * cw + (m as i32 - 1) as f32 * gap as f32 + if has { more } else { 0.0 };
        let mut x = (out.w as f32 - row) / 2.0;
        let mid = (edge + at[i].top as f32 + ch * GROW / 2.0).round(); // the thread's height: the middle of every picture
        for j in i..i + m {
            let k = if j == sel { GROW } else { 1.0 };
            let c = RECT { left: x.round() as i32, top: (mid - ch * k / 2.0).round() as i32, right: (x + cw * k).round() as i32, bottom: (mid + ch * k / 2.0).round() as i32 + name };
            if j > i {
                out.ties.push((out.cards[j - 1].right as f32, c.left as f32, mid));
            }
            out.cards.push(c);
            x += cw * k + gap as f32;
        }
        i += m;
    }
    out
}

thread_local! {
    static HANG: RefCell<Option<Hang>> = const { RefCell::new(None) }; // what the open switcher shows
}

/// Lays the cards out for a monitor of `scr` x `sch` and keeps that for the next paint: the window's size and the cards.
pub(crate) unsafe fn lay(n: usize, sel: usize, scr: i32, sch: i32) -> (i32, i32, Vec<RECT>) {
    let k = if opt(Opt::BigAltTab) != 0 { 5.0 } else { 3.0 } / 2.0;
    let s = display_scale();
    let h = hang(n, sel, (scr * 19 / 20, sch * 9 / 10), (PIC.0 * k * s, PIC.1 * k * s), s);
    let r = (h.w, h.h, h.cards.clone());
    HANG.set(Some(h));
    r
}

/// The × of card `c`, at the end of its name.
pub(crate) fn close_rect(c: &RECT) -> RECT {
    let (n, name) = (sc(20), sc(NAME as i32));
    let top = c.bottom - name + (name - n) / 2 + sc(1);
    RECT { left: c.right - n, top, right: c.right, bottom: top + n }
}

/// Where the preview goes in card `c`: inside the rim of its picture.
fn area(c: &RECT) -> RECT {
    let (p, d) = (picture(c, display_scale()), sc(3));
    RECT { left: p.left + d, top: p.top + d, right: p.right - d, bottom: p.bottom - d }
}

/// The same for card `r` of popup `host`, which may be the dock's preview.
pub(super) fn area_for(host: HWND, r: &RECT) -> RECT {
    if host == SWWND.get() && fate::on() { area(r) } else { preview_area_with(r, false) }
}

/// The live previews move with their cards.
pub(crate) unsafe fn refit(ids: &mut [Option<Thumbnail>], cards: &[RECT]) {
    for (t, c) in ids.iter_mut().zip(cards) {
        let Some(t) = t else { continue };
        let mut src = SIZE { cx: 0, cy: 0 };
        if DwmQueryThumbnailSourceSize(t.id, &mut src) < 0 {
            continue;
        }
        let Some(to) = fit_thumbnail(area(c), src) else { continue };
        t.destination = to;
        let p = DWM_THUMBNAIL_PROPERTIES { dwFlags: DWM_TNP_RECTDESTINATION, rcDestination: to, rcSource: zeroed(), opacity: 255, fVisible: 1, fSourceClientAreaOnly: 0 };
        DwmUpdateThumbnailProperties(t.id, &p);
    }
}

unsafe fn close_hot(host: HWND, c: &RECT) -> bool {
    let mut pt = POINT { x: 0, y: 0 };
    GetCursorPos(&mut pt);
    windows_sys::Win32::Graphics::Gdi::ScreenToClient(host, &mut pt);
    let x = close_rect(c);
    pt.x >= x.left && pt.x < x.right && pt.y >= x.top && pt.y < x.bottom
}

pub(crate) unsafe fn paint(host: HWND, wins: &[HWND], ids: &[Option<Thumbnail>], sel: usize, hover: Option<usize>) {
    let mut ps: PAINTSTRUCT = zeroed();
    let dc = BeginPaint(host, &mut ps);
    let mut r: RECT = zeroed();
    GetClientRect(host, &mut r);
    HANG.with_borrow(|h| {
        if let Some(h) = h {
            let titles: Vec<String> = wins.iter().map(|&w| win_title(w)).collect();
            paint_on(host, dc, r, ps.rcPaint, h, &titles, ids, sel, hover, |c| close_hot(host, c));
        }
    });
    EndPaint(host, &ps);
}

#[allow(clippy::too_many_arguments)]
unsafe fn paint_on(host: HWND, dc: HDC, r: RECT, rc_paint: RECT, h: &Hang, titles: &[String], ids: &[Option<Thumbnail>], sel: usize, hover: Option<usize>, is_close_hot: impl Fn(&RECT) -> bool) {
    let Some(frame) = preview_material::Frame::new(host, dc, r, rc_paint, true) else { return };
    let (mem, paint, s) = (frame.dc(), frame.paint(), h.s);
    let white = rgb(255, 255, 255);
    let box_of = |dc: HDC, c: &RECT, out: f32, rad: f32, col: u32, a: f32| fill_round(dc, c.left as f32 - out, c.top as f32 - out, (c.right - c.left) as f32 + 2.0 * out, (c.bottom - c.top) as f32 + 2.0 * out, (rad + out).max(0.0), col, a);
    // one dark frame around all of them; a breath of the desktop is seen through it
    let line = s.max(1.0);
    fill(mem, r, pal().line, 0);
    box_of(mem, &r, -line, 18.0 * s, pal().bg, 1.0);
    if let Some(m) = frame.mask() {
        fill(m, r, 0, 0);
        box_of(m, &r, 0.0, 18.0 * s, white, 1.0);
        box_of(m, &r, -line, 18.0 * s, rgb(242, 242, 242), 1.0);
    }
    if let Some(c) = h.cards.get(sel) {
        let p = picture(c, s);
        for i in 0..8 {
            box_of(mem, &p, (12.0 - 1.5 * i as f32) * s, RAD * s, pal().accent, 0.025 + 0.012 * i as f32);
        }
    }
    for (i, &(x0, x1, y)) in h.ties.iter().enumerate() {
        fate::tied(mem, x0, x1, y, if i % 2 == 0 { 1 } else { 4 }, s); // the bar's own two knots, in turn
    }
    let f = CreateFontW(-sc(12), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, wide(ui_face()).as_ptr());
    let of = SelectObject(mem, f);
    SetBkMode(mem, TRANSPARENT as i32);
    for (k, c) in h.cards.iter().enumerate() {
        if !rects_intersect(inflate_rect(*c, sc(14)), paint) {
            continue;
        }
        let (on, pointed) = (k == sel, hover == Some(k));
        let p = picture(c, s);
        box_of(mem, &p, 0.0, RAD * s, if on { pal().accent } else if pointed { mix(pal().line, pal().accent, 0.5) } else { pal().line }, 1.0);
        box_of(mem, &p, -2.0 * s, RAD * s, if on { pal().active } else { pal().hover }, 1.0);
        let ic = card_icon(host, k);
        let ic = if ic.is_null() { LoadIconW(null_mut(), IDI_APPLICATION) } else { ic };
        // under the preview, for a window that has none to show
        let a = ids.get(k).and_then(Option::as_ref).map_or_else(|| area(c), |t| t.destination);
        let n = sc(48).min(a.right - a.left).min(a.bottom - a.top);
        if n > 0 {
            DrawIconEx(mem, (a.left + a.right - n) / 2, (a.top + a.bottom - n) / 2, ic, n, n, 0, null_mut(), DI_NORMAL);
        }
        // icon and name in the middle under the picture; the room for the × is left free on both sides
        let title = titles.get(k).map_or("", |t| t);
        let (icon, room) = (sc(22), c.right - c.left - 2 * sc(24));
        let tw = winrust_common::dwrite::measure_text(mem, title, 4000, DT_SINGLELINE | DT_NOPREFIX).0 + sc(2);
        let tw = tw.min(room - icon).max(0);
        let x = (c.left + c.right - icon - tw) / 2;
        let under = RECT { left: x + icon, top: p.bottom + sc(3), right: x + icon + tw, bottom: c.bottom + sc(1) };
        DrawIconEx(mem, x, (under.top + under.bottom) / 2 - sc(8), ic, sc(16), sc(16), 0, null_mut(), DI_NORMAL);
        text_clipped(mem, title, under, paint, if on { pal().text } else { mix(pal().text, pal().dim, 0.5) }, 0);
        if on || pointed {
            let (x, hot) = (close_rect(c), is_close_hot(c));
            if hot {
                fill(mem, x, 0x001C_2BC4, sc(4));
            }
            close_glyph(mem, x, paint, if hot { white } else { pal().text });
        }
    }
    SelectObject(mem, of);
    DeleteObject(f);
    frame.present(dc);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn neighbours_are_tied_and_the_window_keeps_its_size() {
        for (n, s) in [(1usize, 1.0f32), (2, 1.0), (3, 1.0), (7, 1.0), (11, 1.25), (30, 1.0), (60, 1.5)] {
            let area = (2432, 1296);
            let of = |sel: usize| hang(n, sel, area, (PIC.0 * 1.5 * s, PIC.1 * 1.5 * s), s);
            let size = (of(0).w, of(0).h);
            for sel in 0..n {
                let h = of(sel);
                assert_eq!((h.w, h.h), size, "{n} windows, {sel} chosen");
                assert_eq!(h.cards.len(), n);
                assert!(h.w <= area.0 && h.h <= area.1 + 40, "{n}: {} x {}", h.w, h.h);
                for (i, c) in h.cards.iter().enumerate() {
                    assert!(c.left > 0 && c.right < h.w && c.bottom < h.h && c.top > 0, "{n}/{sel}/{i}");
                    assert!(h.cards.iter().skip(i + 1).all(|d| !rects_intersect(*c, *d)), "{n}/{sel}/{i}: cards overlap");
                }
                let rows = 1 + h.cards.windows(2).filter(|c| c[1].left < c[0].left).count();
                assert_eq!(h.ties.len(), n - rows, "a knot between any two in a row");
                for &(x0, x1, y) in &h.ties {
                    assert!((x1 - x0 - GAP_W * s).abs() <= 2.0, "{n}/{sel}: {x0} {x1}");
                    let beside = h.cards.iter().filter(|c| (c.right as f32 == x0 || c.left as f32 == x1) && { let p = picture(c, s); y > p.top as f32 && y < p.bottom as f32 }).count();
                    assert!(beside >= 2, "{n}/{sel}: the thread meets a picture on both sides");
                }
                let widest = h.cards.iter().map(|c| c.right - c.left).max().unwrap();
                assert_eq!(h.cards[sel].right - h.cards[sel].left, widest);
            }
        }
        assert!(hang(0, 0, (100, 100), (30.0, 20.0), 1.0).cards.is_empty());
    }

    /// A picture to look at: FATE_SHOTS=<folder>, `-- --ignored hung_picture`.
    #[test]
    #[ignore]
    fn hung_picture() {
        unsafe {
            let (mut tok, mut inp): (usize, GdiplusStartupInput) = (0, zeroed());
            inp.GdiplusVersion = 1;
            GdiplusStartup(&mut tok, &inp, null_mut());
            for (n, sel) in [(4usize, 1usize), (9, 6)] {
                let h = hang(n, sel, (2432, 1296), (PIC.0 * 1.5, PIC.1 * 1.5), 1.0);
                let full = RECT { left: 0, top: 0, right: h.w, bottom: h.h };
                let (bmp, bits) = crate::mac::dib(null_mut(), h.w, h.h);
                let dc = CreateCompatibleDC(null_mut());
                let old = SelectObject(dc, bmp);
                let titles: Vec<String> = ["Zen", "Проводник", "Discord", "Steam", "Path of Exile 2", "Telegram", "Очень длинное имя окна, которое не помещается под картинкой", "Блокнот", "Claude"].iter().map(|t| t.to_string()).collect();
                paint_on(null_mut(), dc, full, full, &h, &titles, &[], sel, None, |_| false);
                GdiFlush();
                crate::fate::save("hung", n, bits, h.w, h.h);
                SelectObject(dc, old);
                DeleteObject(bmp);
                DeleteDC(dc);
            }
        }
    }
}
