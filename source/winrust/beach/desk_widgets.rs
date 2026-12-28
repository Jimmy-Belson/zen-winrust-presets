//! Two things that lie on the desktop with the beach (`scene=3`): a sundial, whose palm throws its shadow on the hour, and
//! what plays now, with the turtle walking from the start of the song to its end. They stand right over the desktop, under
//! every window, can be dragged, and are painted only when something on them changes.

use super::*;
use crate::shore::{self, ART};
use winrust_common::scene::beach::{self, CREAM, INK};

const CLASS: &str = "topbar_beach";
const DIAL: (i32, i32) = (250, 250);
const SONG: (i32, i32) = (300, 168);

struct Thing { hwnd: isize, said: String }
thread_local! { static THINGS: RefCell<[Option<Thing>; 2]> = const { RefCell::new([None, None]) }; }
static READING: AtomicBool = AtomicBool::new(false);

fn file() -> Option<std::path::PathBuf> { Some(winrust_common::style::data_dir()?.join("beach-widgets.txt")) }
fn size(n: usize) -> (i32, i32) { let (w, h) = [DIAL, SONG][n]; (sc(w), sc(h)) }

/// Where the user left it, else at the upper right; always on the screen.
fn place(n: usize) -> (i32, i32) {
    let ((w, h), [l, t, r, b]) = (size(n), barmon::rect());
    let kept = file().and_then(|f| std::fs::read_to_string(f).ok()).and_then(|s| {
        let v: Vec<i32> = s.lines().nth(n)?.split_whitespace().filter_map(|x| x.parse().ok()).collect();
        (v.len() == 2).then(|| (v[0], v[1]))
    });
    let (x, y) = kept.unwrap_or((r - sc(if n == 0 { 385 } else { 410 }), t + sc(if n == 0 { 70 } else { 345 })));
    (x.clamp(l, (r - w).max(l)), y.clamp(t, (b - h).max(t)))
}
unsafe fn keep_places() {
    let at = THINGS.with_borrow(|v| std::array::from_fn::<_, 2, _>(|n| v[n].as_ref().map(|t| { let mut r: RECT = zeroed(); GetWindowRect(t.hwnd as HWND, &mut r); (r.left, r.top) }).unwrap_or_else(|| place(n))));
    if let Some(f) = file() { let _ = std::fs::write(f, format!("{} {}\n{} {}\n", at[0].0, at[0].1, at[1].0, at[1].1)); }
}

type Song = (String, String, bool, i64, i64);
fn song() -> Option<Song> {
    let m = crate::quick::MEDIA.lock().ok()?.clone()?;
    let on = if m.playing { crate::quick::wall_ms().saturating_sub(m.at) as i64 } else { 0 };
    Some((m.title.trim().to_string(), m.artist.trim().to_string(), m.playing, (m.pos + on).clamp(0, m.len.max(0)), m.len))
}

/// Once a second, from the bar: makes them, takes them away, paints what changed.
pub(crate) unsafe fn tick() {
    let want = shore::on() && !fly::PREVIEW.load(Relaxed);
    if !want {
        THINGS.with_borrow_mut(|v| for t in v.iter_mut().filter_map(Option::take) { DestroyWindow(t.hwnd as HWND); });
        return;
    }
    if FULLSCREEN.load(Relaxed) { return; }
    thread_local! { static AGE: Cell<u32> = const { Cell::new(0) }; }
    if AGE.replace(AGE.get().wrapping_add(1)) % 2 == 0 { crate::shared::spawn_one(&READING, crate::quick::read_media); }
    let t = crate::display_now();
    let now = song().filter(|s| !s.0.is_empty());
    for n in 0..2 {
        if n == 1 && now.is_none() {
            if let Some(t) = THINGS.with_borrow_mut(|v| v[1].take()) { DestroyWindow(t.hwnd as HWND); }
            continue;
        }
        let Some(hwnd) = THINGS.with_borrow(|v| v[n].as_ref().map(|t| t.hwnd)).map(|h| h as HWND).filter(|&h| IsWindow(h) != 0).or_else(|| make(n)) else { continue };
        settle(hwnd);
        let say = if n == 0 { format!("{}:{:02}", t.wHour, t.wMinute) } else { let s = now.as_ref().unwrap(); format!("{}|{}|{}|{}|{}", s.0, s.1, s.2, s.3 / 1000, s.4) };
        let new = THINGS.with_borrow_mut(|v| { let old = v[n].as_mut(); old.is_some_and(|t| if t.said == say { false } else { t.said = say.clone(); true }) });
        if new { show(hwnd, n, &now, (t.wHour as u32, t.wMinute as u32)); }
    }
}

unsafe fn make(n: usize) -> Option<HWND> {
    let hi = GetModuleHandleW(null());
    let class = wide(CLASS);
    RegisterClassW(&WNDCLASSW { lpfnWndProc: Some(proc), hInstance: hi, lpszClassName: class.as_ptr(), hCursor: LoadCursorW(null_mut(), IDC_ARROW), ..zeroed() });
    let ((x, y), (w, h)) = (place(n), size(n));
    let hwnd = CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_LAYERED, class.as_ptr(), null(), WS_POPUP, x, y, w, h, null_mut(), null_mut(), hi, null());
    if hwnd.is_null() { return None; }
    SetWindowLongPtrW(hwnd, GWLP_USERDATA, n as isize);
    THINGS.with_borrow_mut(|v| v[n] = Some(Thing { hwnd: hwnd as isize, said: String::new() }));
    Some(hwnd)
}

/// Right over the desktop, under everything else.
unsafe fn settle(hwnd: HWND) {
    let desk = FindWindowW(wide("Progman").as_ptr(), null());
    if desk.is_null() { return; }
    let ours = |w: HWND| THINGS.with_borrow(|v| v.iter().flatten().any(|t| t.hwnd == w as isize));
    let mut w = GetWindow(desk, GW_HWNDPREV);
    let mut over = w;
    if over == hwnd { over = GetWindow(over, GW_HWNDPREV); }
    while !w.is_null() && ours(w) {
        if w == hwnd && IsWindowVisible(hwnd) != 0 { return; }
        w = GetWindow(w, GW_HWNDPREV);
    }
    if !w.is_null() && w != hwnd { over = w; }
    SetWindowPos(hwnd, if over.is_null() { HWND_TOP } else { over }, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW);
}

/// The three buttons of the player, in its window.
fn keys() -> [RECT; 3] { std::array::from_fn(|i| { let x = sc(196 + 30 * i as i32); RECT { left: x, top: sc(66), right: x + sc(28), bottom: sc(94) } }) }

unsafe extern "system" fn proc(h: HWND, msg: u32, wp: WPARAM, lp: LPARAM) -> LRESULT {
    match msg {
        WM_MOUSEACTIVATE => return 3, // MA_NOACTIVATE
        WM_LBUTTONDOWN => {
            let (x, y) = ((lp & 0xFFFF) as i16 as i32, (lp >> 16 & 0xFFFF) as i16 as i32);
            if GetWindowLongPtrW(h, GWLP_USERDATA) == 1 {
                if let Some(i) = keys().iter().position(|r| x >= r.left && x < r.right && y >= r.top && y < r.bottom) {
                    crate::quick::media(i as u8);
                    return 0;
                }
            }
            windows_sys::Win32::UI::Input::KeyboardAndMouse::ReleaseCapture();
            SendMessageW(h, WM_NCLBUTTONDOWN, 2 /* HTCAPTION */, 0);
            keep_places();
            return 0;
        }
        _ => {}
    }
    DefWindowProcW(h, msg, wp, lp)
}

/// GDI leaves alpha at 0 where it wrote text: inside `r`, which was solid before, it is put right.
unsafe fn solid(bits: *mut u32, w: i32, h: i32, r: RECT) {
    GdiFlush();
    let px = std::slice::from_raw_parts_mut(bits, (w * h) as usize);
    for y in r.top.max(0)..r.bottom.min(h) { for x in r.left.max(0)..r.right.min(w) { px[(y * w + x) as usize] |= 0xFF00_0000; } }
}

unsafe fn paint(dc: HDC, bits: *mut u32, n: usize, now: &Option<Song>, (hour, minute): (u32, u32)) {
    let (s, (w, h)) = (display_scale(), size(n));
    SetBkMode(dc, TRANSPARENT as i32);
    let font = |px: i32, wt: i32, face: &str| CreateFontW(-sc(px), 0, 0, 0, wt, 0, 0, 0, 1, 0, 0, 5, 0, wide(face).as_ptr());
    if n == 0 {
        beach::put(dc, ART, shore::DIAL, w as f32 / 2.0, h as f32 / 2.0, s, 0.0);
        // the shadow falls from the foot of the palm to the hour
        let a = ((hour % 12) as f32 + minute as f32 / 60.0) * std::f32::consts::PI / 6.0;
        let (cx, cy, k) = (w as f32 / 2.0, h as f32 / 2.0, 0.92 * s);
        beach::put(dc, ART, shore::SHADE, cx + a.sin() * 51.0 * k, cy - a.cos() * 51.0 * k, k, a);
        shore::palm(dc, cx, cy + 4.0 * s, 0.62 * s);
        let r = RECT { left: w / 2 - sc(44), top: h / 2 + sc(40), right: w / 2 + sc(44), bottom: h / 2 + sc(72) };
        beach::plank(dc, r, s, 5.0 * s, false, 1);
        let f = font(19, 600, ui_face());
        let old = SelectObject(dc, f);
        text(dc, &format!("{hour}:{minute:02}"), r, CREAM, DT_CENTER);
        solid(bits, w, h, RECT { left: r.left + sc(6), top: r.top + sc(4), right: r.right - sc(6), bottom: r.bottom - sc(4) });
        SelectObject(dc, old);
        DeleteObject(f);
        return;
    }
    let Some((title, artist, playing, pos, len)) = now else { return };
    let r = RECT { left: 0, top: 0, right: w, bottom: h };
    beach::deep(dc, r);
    beach::band(dc, RECT { top: h - sc(38), ..r }, s);
    beach::put(dc, ART, shore::COVER, (sc(18) + sc(31)) as f32, (sc(18) + sc(31)) as f32, s, 0.0);
    let (big, small, sign) = (font(17, 600, ui_face()), font(13, 400, ui_face()), font(15, 400, winrust_common::style::icon_face()));
    let old = SelectObject(dc, big);
    text(dc, title, RECT { left: sc(94), top: sc(16), right: w - sc(14), bottom: sc(42) }, CREAM, DT_LEFT | DT_END_ELLIPSIS);
    SelectObject(dc, small);
    text(dc, artist, RECT { left: sc(94), top: sc(42), right: w - sc(14), bottom: sc(62) }, rgb(169, 207, 219), DT_LEFT | DT_END_ELLIPSIS);
    SelectObject(dc, sign);
    for (k, g) in keys().into_iter().zip(["\u{E892}", if *playing { "\u{E769}" } else { "\u{E768}" }, "\u{E893}"]) { text(dc, g, k, CREAM, DT_CENTER); }
    if *len > 0 {
        // its steps in the sand, and the turtle where the song is
        let (x0, x1, y) = (sc(20) as f32, (w - sc(34)) as f32, h - sc(29));
        let x = x0 + (x1 - x0) * (*pos as f32 / *len as f32).clamp(0.0, 1.0);
        let mut at = x0;
        let mut i = 0;
        while at < x - 24.0 * s {
            crate::mac::fill_round(dc, at, y as f32 + if i % 2 == 0 { 1.0 } else { 5.0 } * s, 5.0 * s, 3.0 * s, 1.5 * s, rgb(138, 92, 44), 0.85);
            (at, i) = (at + 11.0 * s, i + 1);
        }
        beach::turtle(dc, x as i32, y + sc(8), 0.8 * s);
        let clock = |ms: i64| format!("{}:{:02}", ms / 60_000, ms / 1000 % 60);
        SelectObject(dc, small);
        text(dc, &clock(*pos), RECT { left: sc(18), top: h - sc(20), right: sc(90), bottom: h - sc(3) }, INK, DT_LEFT);
        text(dc, &clock(*len), RECT { left: w - sc(90), top: h - sc(20), right: w - sc(18), bottom: h - sc(3) }, INK, DT_RIGHT);
    }
    SelectObject(dc, old);
    for f in [big, small, sign] { DeleteObject(f); }
    solid(bits, w, h, r);
    // round corners
    let px = std::slice::from_raw_parts_mut(bits, (w * h) as usize);
    let rad = 18.0 * s;
    for y in 0..h {
        for x in 0..w {
            let (qx, qy) = ((x as f32 + 0.5 - w as f32 / 2.0).abs() - w as f32 / 2.0 + rad, (y as f32 + 0.5 - h as f32 / 2.0).abs() - h as f32 / 2.0 + rad);
            if qx <= 0.0 || qy <= 0.0 { continue; }
            let k = (0.5 - (qx * qx + qy * qy).sqrt() + rad).clamp(0.0, 1.0);
            let p = &mut px[(y * w + x) as usize];
            *p = (0..4).fold(0, |v, i| v | (((*p >> (8 * i) & 255) as f32 * k) as u32) << (8 * i));
        }
    }
}

unsafe fn show(hwnd: HWND, n: usize, now: &Option<Song>, time: (u32, u32)) {
    let (w, h) = size(n);
    let (bmp, bits) = crate::mac::dib(null_mut(), w, h);
    let dc = CreateCompatibleDC(null_mut());
    if !bmp.is_null() && !bits.is_null() && !dc.is_null() {
        let old = SelectObject(dc, bmp);
        paint(dc, bits, n, now, time);
        GdiFlush();
        let (size, from) = (SIZE { cx: w, cy: h }, POINT { x: 0, y: 0 });
        let blend = BLENDFUNCTION { BlendOp: AC_SRC_OVER as u8, BlendFlags: 0, SourceConstantAlpha: 255, AlphaFormat: AC_SRC_ALPHA as u8 };
        UpdateLayeredWindow(hwnd, null_mut(), null(), &size, dc, &from, 0, &blend, ULW_ALPHA);
        SelectObject(dc, old);
    }
    if !bmp.is_null() { DeleteObject(bmp); }
    if !dc.is_null() { DeleteDC(dc); }
}

#[cfg(test)]
pub(crate) unsafe fn pictures() {
    let dc = CreateCompatibleDC(null_mut());
    let song: Option<Song> = Some(("Sparkle".into(), "RADWIMPS".into(), true, 161_000, 242_000));
    for n in 0..2 {
        let (w, h) = size(n);
        let (bmp, bits) = crate::mac::dib(null_mut(), w, h);
        let old = SelectObject(dc, bmp);
        paint(dc, bits, n, &song, (14, 20));
        GdiFlush();
        crate::fate::save("widget", n, bits, w, h);
        SelectObject(dc, old);
        DeleteObject(bmp);
    }
    DeleteDC(dc);
}