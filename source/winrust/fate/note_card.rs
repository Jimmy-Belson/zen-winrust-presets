//! New notifications as a card on the thread of fate: a rim of it, and a coil of it at the top right like a tag.

use super::*;
use crate::fate;
use winrust_common::{dwrite, scene};

const W: i32 = 344;
const LINES: i32 = 4; // of one notification's text
const LEFT: i32 = 70;
const HEAD: i32 = 36; // the app's name with the air over it
const FOOT: i32 = 14;
const FLAGS: u32 = DT_WORDBREAK | DT_NOPREFIX | DT_END_ELLIPSIS | 0x2000 /* DT_EDITCONTROL: no half line */;

thread_local! {
    static NOTES: RefCell<Vec<(String, String)>> = const { RefCell::new(Vec::new()) }; // the app and what it says
}

/// Something else is said now.
pub(super) fn forget() {
    NOTES.take();
}
pub(super) fn shown() -> bool {
    NOTES.with_borrow(|n| !n.is_empty())
}

unsafe fn font(px: i32, weight: i32, face: &str) -> HFONT {
    CreateFontW(-sc(px), 0, 0, 0, weight, 0, 0, 0, 1, 0, 0, 5, 0, wide(face).as_ptr())
}

/// How tall each one is, px.
unsafe fn heights(dc: HDC, notes: &[(String, String)]) -> Vec<i32> {
    let f = font(13, 400, ui_face());
    let old = SelectObject(dc, f);
    let line = dwrite::measure_text(dc, "Ag", sc(200), DT_NOPREFIX).1.max(1);
    let v = notes
        .iter()
        .map(|(_, t)| {
            let h = if t.is_empty() { 0 } else { dwrite::measure_text(dc, t, sc(W - LEFT - 18), DT_WORDBREAK | DT_NOPREFIX).1.min(line * LINES) };
            (sc(HEAD) + h + sc(FOOT)).max(sc(68))
        })
        .collect();
    SelectObject(dc, old);
    DeleteObject(f);
    v
}

/// Shows them over the bar at screen x `cx`; false when nothing may pop up now.
pub(crate) unsafe fn show_notes(mut notes: Vec<(String, String)>, cx: i32) -> bool {
    let tw = TIPWND.get();
    if tw.is_null() || notes.is_empty() || tip_suppressed() {
        return false;
    }
    notes.drain(..notes.len().saturating_sub(3)); // the last three
    liquid::forget(tw);
    TIP_OSD.set(None);
    set_tip_transparent(tw, false);
    shot::forget_notice();
    thumb_drop();
    TIP.set(String::new());
    TIP_BTNS.set(Vec::new());
    let dc = GetDC(tw);
    let h: i32 = heights(dc, &notes).iter().sum();
    ReleaseDC(tw, dc);
    NOTES.set(notes);
    place_tip(tw, sc(W), h, cx, 28);
    InvalidateRect(tw, null(), 1);
    true
}

pub(super) unsafe fn paint(dc: HDC, r: RECT) {
    let s = display_scale();
    let notes = NOTES.with_borrow(|n| n.clone());
    let tall = heights(dc, &notes);
    let (name, body, bell) = (font(14, 600, ui_face()), font(13, 400, ui_face()), font(18, 400, winrust_common::style::icon_face()));
    let old = SelectObject(dc, name);
    SetBkMode(dc, TRANSPARENT as i32);
    fate::tint(dc, r);
    fate::frame(dc, r, sc(14) as f32, s, true);
    // the tag: a coil on a short end tied to the rim
    let (kx, ky) = (r.right - sc(46), sc(19));
    fate::cord(dc, &[((kx + sc(20)) as f32, ky as f32), ((r.right - sc(1)) as f32, ky as f32)], s);
    scene::knot(dc, kx, ky, 4, s);
    let mut y = 0;
    for ((app, said), h) in notes.iter().zip(tall) {
        if y > 0 {
            fill(dc, RECT { left: sc(16), top: y, right: r.right - sc(16), bottom: y + sc(1).max(1) }, crate::mac::hair(), 0);
        }
        let d = sc(38);
        crate::mac::fill_round(dc, sc(16) as f32, (y + sc(15)) as f32, d as f32, d as f32, d as f32 / 2.0, pal().hover, 1.0);
        SelectObject(dc, bell);
        text(dc, "\u{EA8F}", RECT { left: sc(16), top: y + sc(15), right: sc(16) + d, bottom: y + sc(15) + d }, pal().accent, DT_CENTER);
        SelectObject(dc, name);
        text(dc, app, RECT { left: sc(LEFT), top: y + sc(12), right: r.right - sc(if y == 0 { 76 } else { 18 }), bottom: y + sc(33) }, pal().text, DT_LEFT);
        SelectObject(dc, body);
        dwrite::draw_text(dc, said, RECT { left: sc(LEFT), top: y + sc(HEAD), right: r.right - sc(18), bottom: y + h - sc(FOOT) + sc(2) }, mix(pal().text, pal().dim, 0.45), FLAGS);
        y += h;
    }
    SelectObject(dc, old);
    for f in [name, body, bell] {
        DeleteObject(f);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Pictures to look at: FATE_SHOTS=<folder>, `-- --ignored tip_pictures`.
    #[test]
    #[ignore]
    fn tip_pictures() {
        unsafe {
            let (mut tok, mut inp): (usize, GdiplusStartupInput) = (0, zeroed());
            inp.GdiplusVersion = 1;
            GdiplusStartup(&mut tok, &inp, null_mut());
            NOTES.set(vec![("Discord".into(), "Новое сообщение: го в зомбоид, сервер поднял, все уже зашли и ждут тебя у школы".into()), ("Почта".into(), "Письмо".into())]);
            let dc = CreateCompatibleDC(null_mut());
            let h = heights(dc, &NOTES.with_borrow(|n| n.clone())).iter().sum();
            let on = |name: &str, n: usize, w: i32, h: i32, draw: &dyn Fn(RECT)| {
                let (bmp, bits) = crate::mac::dib(null_mut(), w, h);
                let old = SelectObject(dc, bmp);
                let r = RECT { left: 0, top: 0, right: w, bottom: h };
                fill(dc, r, pal().bg, 0);
                draw(r);
                GdiFlush();
                crate::fate::save(name, n, bits, w, h);
                SelectObject(dc, old);
                DeleteObject(bmp);
            };
            on("note", 0, sc(W), h, &|r| paint(dc, r));
            for v in [4, 35, 62, 100] {
                on("volume", v as usize, sc(super::super::vol_osd::osd_w()), sc(52), &|r| super::super::vol_osd::paint_level(dc, r.right, r.bottom, v));
            }
            DeleteDC(dc);
        }
    }
}
