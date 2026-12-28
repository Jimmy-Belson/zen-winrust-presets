//! Alt+Tab with the halo (`scene=2`): the chosen window always stands in the middle, leaning, with the star's rays behind it;
//! the others wait at its sides, smaller and darker. A step glides the row by one, however many windows there are.
//!
//! DWM shows its live thumbnails only as upright rectangles, so these are photographs: taken by a worker when the switcher
//! opens, the ones from the last time are shown until then. A window that gives no picture (a minimized one) shows its icon.

use super::icons::card_icon;
use super::*;
use crate::tape;
use std::rc::Rc;
use std::sync::atomic::AtomicIsize;
use windows_sys::Win32::Graphics::{
    Dwm::{DWM_BB_ENABLE, DWM_BLURBEHIND, DWMWA_EXTENDED_FRAME_BOUNDS, DwmEnableBlurBehindWindow, DwmGetWindowAttribute},
    GdiPlus::{GdipCreateBitmapFromScan0, GdipDisposeImage, GdipGetImageGraphicsContext, GpBitmap, GpImage},
};

pub(crate) const STEP_TIMER: usize = 12; // the switcher's: the next frame of a glide
pub(crate) const PHOTO: u32 = WM_APP + 55; // a photograph is there: lp = Box<Photo>
const GLIDE_MS: f32 = 190.0;

/// The chosen card, logical px on a monitor 1500 logical px wide; wider ones get larger cards, up to `MOST` times.
const CARD: (f32, f32) = (430.0, 252.0);
const MOST: f32 = 1.65;
const LEAN: f32 = 0.158; // tan 9 deg
/// By how many places from the middle: size, distance from the middle (in card widths), how much of it is seen.
const PLACES: [(f32, f32, f32); 5] = [(1.0, 0.0, 1.0), (0.6, 0.77, 0.96), (0.47, 1.25, 0.82), (0.38, 1.61, 0.5), (0.3, 1.86, 0.0)];
const LEVELS: usize = 4;

struct Pic {
    dc: HDC,
    bmp: HBITMAP,
    bits: *mut u32,
    w: i32,
    h: i32,
}
impl Pic {
    unsafe fn new(w: i32, h: i32) -> Option<Pic> {
        let (bmp, bits) = crate::mac::dib(null_mut(), w, h);
        let dc = CreateCompatibleDC(null_mut());
        if bmp.is_null() || bits.is_null() || dc.is_null() {
            if !bmp.is_null() { DeleteObject(bmp); }
            if !dc.is_null() { DeleteDC(dc); }
            return None;
        }
        SelectObject(dc, bmp);
        Some(Pic { dc, bmp, bits, w, h })
    }
    unsafe fn of(w: i32, h: i32, px: &[u32]) -> Option<Pic> {
        let p = Pic::new(w, h)?;
        if px.len() != (w * h) as usize { return None; }
        std::ptr::copy_nonoverlapping(px.as_ptr(), p.bits, px.len());
        Some(p)
    }
    #[allow(clippy::mut_from_ref)]
    unsafe fn px(&self) -> &mut [u32] { std::slice::from_raw_parts_mut(self.bits, (self.w * self.h) as usize) }
    /// GDI+ on the pixels themselves: unlike one on the DC it keeps their alpha right.
    unsafe fn draw(&self, f: impl FnOnce(*mut GpGraphics)) {
        GdiFlush();
        let (mut b, mut g): (*mut GpBitmap, *mut GpGraphics) = (null_mut(), null_mut());
        if GdipCreateBitmapFromScan0(self.w, self.h, self.w * 4, 0x000E_200B /* 32bppPARGB */, self.bits as *const u8, &mut b) != 0 || b.is_null() { return; }
        if GdipGetImageGraphicsContext(b as *mut GpImage, &mut g) == 0 && !g.is_null() {
            GdipSetSmoothingMode(g, SmoothingModeAntiAlias);
            GdipSetPixelOffsetMode(g, PixelOffsetModeHalf);
            f(g);
            GdipDeleteGraphics(g);
        }
        GdipDisposeImage(b as *mut GpImage);
    }
}
impl Drop for Pic {
    fn drop(&mut self) {
        unsafe {
            DeleteDC(self.dc);
            DeleteObject(self.bmp);
        }
    }
}

/// What the worker made of one window: the card at each of the four sizes, premultiplied.
pub(crate) struct Photo {
    era: isize,
    hwnd: isize,
    cards: Vec<(i32, i32, Vec<u32>)>,
}
struct Shot {
    cards: Vec<Rc<Pic>>,
    size: (i32, i32),
    real: bool, // a photograph, not the empty card with the icon
}

struct Open {
    wins: Vec<isize>,
    w: i32,
    h: i32,
    card: (i32, i32),
    s: f32, // px in a logical px of the row: larger than the display's on a wide monitor
    from: f32,
    to: usize,
    at: u64,
}

thread_local! {
    static OPEN: RefCell<Option<Open>> = const { RefCell::new(None) };
    static SHOTS: RefCell<HashMap<isize, Shot>> = RefCell::new(HashMap::new());
    static HALO: RefCell<Option<(u32, Rc<Pic>)>> = const { RefCell::new(None) };
    static CANVAS: RefCell<Option<Pic>> = const { RefCell::new(None) };
}
static ERA: AtomicIsize = AtomicIsize::new(0);

/// `d` places from the middle (it may be between two): size, x from the middle, how much is seen.
fn place(d: f32) -> (f32, f32, f32) {
    let a = d.abs().min((PLACES.len() - 1) as f32);
    let i = (a.floor() as usize).min(PLACES.len() - 2);
    let (k, p, q) = (a - i as f32, PLACES[i], PLACES[i + 1]);
    let mid = |x: f32, y: f32| x + (y - x) * k;
    (mid(p.0, q.0), mid(p.1, q.1) * d.signum(), mid(p.2, q.2))
}

/// How many places card `i` is from `pos` in a ring of `n`, the shorter way round.
fn away(i: usize, pos: f32, n: usize) -> f32 {
    let n = n as f32;
    let d = (i as f32 - pos).rem_euclid(n);
    if d > n / 2.0 { d - n } else { d }
}

fn ease(k: f32) -> f32 { 1.0 - (1.0 - k.clamp(0.0, 1.0)).powi(3) }

impl Open {
    fn pos(&self) -> f32 {
        let k = if winrust_common::motion::enabled() { unsafe { now_ms() }.saturating_sub(self.at) as f32 / GLIDE_MS } else { 1.0 };
        let way = away(self.to, self.from, self.wins.len().max(1));
        if k >= 1.0 { self.to as f32 } else { self.from + way * ease(k) }
    }
    fn still(&self) -> bool { !winrust_common::motion::enabled() || unsafe { now_ms() }.saturating_sub(self.at) as f32 >= GLIDE_MS }
    /// The box of a card `d` places from the middle, its leaning ends included.
    fn rect(&self, d: f32) -> RECT {
        let (k, x, _) = place(d);
        let (w, h) = (self.card.0 as f32 * k, self.card.1 as f32 * k);
        let (cx, cy) = (self.w as f32 / 2.0 + x * self.card.0 as f32, self.mid());
        RECT { left: (cx - w / 2.0).round() as i32, top: (cy - h / 2.0).round() as i32, right: (cx + w / 2.0).round() as i32, bottom: (cy + h / 2.0).round() as i32 }
    }
    fn mid(&self) -> f32 { self.h as f32 * 0.47 }
    /// Where the cards rest: those out of sight have no place.
    fn cards(&self) -> Vec<RECT> {
        (0..self.wins.len()).map(|i| { let d = away(i, self.to as f32, self.wins.len()); if d.abs() < LEVELS as f32 { self.rect(d) } else { zeroed_rect() } }).collect()
    }
}
const fn zeroed_rect() -> RECT { RECT { left: 0, top: 0, right: 0, bottom: 0 } }

/// Lays the row out for `wins` on a monitor of `scr` x `sch` px: the window's size and the cards.
pub(crate) unsafe fn open(sw: HWND, wins: &[HWND], sel: usize, scr: i32, sch: i32) -> (i32, i32, Vec<RECT>) {
    let s = display_scale();
    let k = (scr as f32 / (1500.0 * s)).clamp(0.7, MOST) * if opt(Opt::BigAltTab) != 0 { 1.12 } else { 1.0 } * s;
    let k = k.min(sch as f32 * 0.8 / 560.0);
    let card = ((CARD.0 * k * (1.0 + LEAN * CARD.1 / CARD.0)) as i32, (CARD.1 * k) as i32);
    let o = Open { wins: wins.iter().map(|&w| w as isize).collect(), w: scr, h: (560.0 * k) as i32, card, s: k, from: sel as f32, to: sel, at: 0 };
    SHOTS.with_borrow_mut(|m| m.retain(|w, shot| o.wins.contains(w) && shot.size == card));
    let r = (o.w, o.h, o.cards());
    photograph(sw, &o);
    OPEN.set(Some(o));
    r
}

/// Another card is chosen: the row starts to glide. Where the cards will rest.
pub(crate) unsafe fn go(sel: usize) -> Vec<RECT> {
    OPEN.with_borrow_mut(|o| {
        let Some(o) = o else { return vec![] };
        o.from = o.pos().rem_euclid(o.wins.len().max(1) as f32);
        (o.to, o.at) = (sel, now_ms());
        o.cards()
    })
}

/// The switcher closed; the photographs stay for the next time.
pub(crate) fn close() {
    ERA.fetch_add(1, Relaxed);
    OPEN.set(None);
    CANVAS.set(None);
}

/// The card under the pointer: of two that overlap the nearer one.
pub(crate) fn card_at(cards: &[RECT], x: i32, y: i32) -> Option<usize> {
    cards.iter().enumerate().filter(|(_, r)| x >= r.left && x < r.right && y >= r.top && y < r.bottom).max_by_key(|(_, r)| r.right - r.left).map(|(i, _)| i)
}

/// The × of the chosen card, at the end of its name.
pub(crate) fn close_rect(c: &RECT) -> RECT {
    let n = sc(22);
    let top = c.bottom + sc(14);
    RECT { left: c.right - sc(30) - n, top, right: c.right - sc(30), bottom: top + n }
}

// ---- the photographs

/// `src` (`w` x `h`) cut to the shape of `to` and averaged down to it.
fn shrink(src: &[u32], (w, h): (i32, i32), to: (i32, i32)) -> Vec<u32> {
    let k = (w as f32 / to.0 as f32).min(h as f32 / to.1 as f32);
    let (cw, ch) = (to.0 as f32 * k, to.1 as f32 * k);
    let (x0, y0) = ((w as f32 - cw) / 2.0, 0.0f32.max((h as f32 - ch) * 0.2)); // a window says most at its top
    let mut out = Vec::with_capacity((to.0 * to.1) as usize);
    let cols: Vec<(i32, i32)> = (0..to.0).map(|x| { let a = (x0 + x as f32 * k) as i32; (a.min(w - 1), ((x0 + (x + 1) as f32 * k) as i32).clamp(a + 1, w.max(a + 1))) }).collect();
    for y in 0..to.1 {
        let a = ((y0 + y as f32 * k) as i32).min(h - 1);
        let b = ((y0 + (y + 1) as f32 * k) as i32).clamp(a + 1, h.max(a + 1));
        for &(xa, xb) in &cols {
            let (mut r, mut g, mut bl, mut n) = (0u32, 0u32, 0u32, 0u32);
            for yy in a..b.min(h) {
                for &p in &src[(yy * w + xa) as usize..(yy * w + xb.min(w)) as usize] {
                    (r, g, bl, n) = (r + (p >> 16 & 255), g + (p >> 8 & 255), bl + (p & 255), n + 1);
                }
            }
            let n = n.max(1);
            out.push(0xFF00_0000 | (r / n) << 16 | (g / n) << 8 | bl / n);
        }
    }
    out
}

/// A leaning card `w` x `h`: `pic` (that size) seen through it, `lit` of its brightness, with a rim. Premultiplied.
fn leaning(pic: Option<&[u32]>, w: i32, h: i32, lit: f32, ground: [f32; 3], rim: [f32; 3], edge: f32) -> Vec<u32> {
    let off = h as f32 * LEAN;
    let cos = 1.0 / (1.0 + LEAN * LEAN).sqrt();
    let mut out = Vec::with_capacity((w * h) as usize);
    for y in 0..h {
        let fy = y as f32 + 0.5;
        let left = off * (1.0 - fy / h as f32); // the upper end leans to the right
        for x in 0..w {
            let fx = x as f32 + 0.5;
            // inside: how far from the nearest side, px
            let d = ((fx - left) * cos).min((left + w as f32 - off - fx) * cos).min(fy).min(h as f32 - fy);
            let cover = (d + 0.5).clamp(0.0, 1.0);
            if cover <= 0.0 {
                out.push(0);
                continue;
            }
            let c = match pic {
                Some(p) => { let v = p[(y * w + x) as usize]; [(v >> 16 & 255) as f32, (v >> 8 & 255) as f32, (v & 255) as f32] }
                None => ground,
            };
            let r = (edge + 0.5 - d).clamp(0.0, 1.0);
            let ch = |i: usize| (((ground[i] + (c[i] - ground[i]) * lit) * (1.0 - r) + rim[i] * r) * cover).round() as u32;
            out.push(((cover * 255.0).round() as u32) << 24 | ch(0) << 16 | ch(1) << 8 | ch(2));
        }
    }
    out
}

fn rgb3(c: u32) -> [f32; 3] { [(c & 255) as f32, (c >> 8 & 255) as f32, (c >> 16 & 255) as f32] }

#[derive(Clone, Copy)]
struct Look {
    card: (i32, i32),
    s: f32,
    ground: [f32; 3],
    rim: [f32; 3],
    lit: [f32; 3],
}

/// The card at each of its sizes: the first one chosen, the others in the dark.
fn cards_of(pic: Option<(&[u32], (i32, i32))>, look: &Look) -> Vec<(i32, i32, Vec<u32>)> {
    (0..LEVELS)
        .map(|i| {
            let k = PLACES[i].0;
            let (w, h) = (((look.card.0 as f32 * k).round() as i32).max(4), ((look.card.1 as f32 * k).round() as i32).max(4));
            let small = pic.map(|(p, size)| shrink(p, size, (w, h)));
            (w, h, leaning(small.as_deref(), w, h, if i == 0 { 1.0 } else { 0.6 }, look.ground, if i == 0 { look.lit } else { look.rim }, if i == 0 { 3.0 * look.s } else { 1.6 * look.s }))
        })
        .collect()
}

/// What `w` shows now, without the invisible frame around it; None for one that shows nothing.
unsafe fn photo(w: HWND) -> Option<(Vec<u32>, (i32, i32))> {
    #[link(name = "user32")]
    unsafe extern "system" {
        fn PrintWindow(hwnd: HWND, hdc: HDC, flags: u32) -> i32;
        fn IsHungAppWindow(hwnd: HWND) -> i32;
    }
    if IsIconic(w) != 0 || IsWindowVisible(w) == 0 || IsHungAppWindow(w) != 0 { return None; }
    let mut affinity = 0;
    if windows_sys::Win32::UI::WindowsAndMessaging::GetWindowDisplayAffinity(w, &mut affinity) != 0 && affinity != 0 { return None; } // it asks not to be captured
    let (mut wr, mut fr) = (zeroed_rect(), zeroed_rect());
    GetWindowRect(w, &mut wr);
    let (cx, cy) = (wr.right - wr.left, wr.bottom - wr.top);
    if cx < 8 || cy < 8 || cx > 16_000 || cy > 16_000 { return None; }
    if DwmGetWindowAttribute(w, DWMWA_EXTENDED_FRAME_BOUNDS as u32, &mut fr as *mut _ as *mut _, size_of::<RECT>() as u32) != 0 || fr.right <= fr.left || fr.bottom <= fr.top { fr = wr; }
    let p = Pic::new(cx, cy)?;
    if PrintWindow(w, p.dc, 2 /* PW_RENDERFULLCONTENT */) == 0 { return None; }
    GdiFlush();
    let (x0, y0) = ((fr.left - wr.left).clamp(0, cx - 4), (fr.top - wr.top).clamp(0, cy - 4));
    let (x1, y1) = ((fr.right - wr.left).clamp(x0 + 4, cx), (fr.bottom - wr.top).clamp(y0 + 4, cy));
    let px = p.px();
    let mut out = Vec::with_capacity(((x1 - x0) * (y1 - y0)) as usize);
    for y in y0..y1 { out.extend_from_slice(&px[(y * cx + x0) as usize..(y * cx + x1) as usize]); }
    let blank = out.iter().step_by(97).all(|p| p & 0x00FF_FFFF == 0);
    (!blank).then_some((out, (x1 - x0, y1 - y0)))
}

unsafe fn photograph(sw: HWND, o: &Open) {
    let era = ERA.fetch_add(1, Relaxed) + 1;
    let look = look(o);
    // the nearest first
    let mut order: Vec<usize> = (0..o.wins.len()).collect();
    order.sort_by_key(|&i| (away(i, o.to as f32, o.wins.len()).abs() * 4.0) as i32);
    let wins: Vec<isize> = order.into_iter().map(|i| o.wins[i]).collect();
    // until its photograph is there, a card shows the one from the last time or the window's icon
    let empty: Vec<Rc<Pic>> = cards_of(None, &look).into_iter().filter_map(|(w, h, px)| Pic::of(w, h, &px).map(Rc::new)).collect();
    SHOTS.with_borrow_mut(|m| for w in &wins { m.entry(*w).or_insert_with(|| Shot { cards: empty.clone(), size: o.card, real: false }); });
    let to = sw as isize;
    crate::shared::spawn(move || unsafe {
        for w in wins {
            if ERA.load(Relaxed) != era { return; }
            let Some((px, size)) = photo(w as HWND) else { continue };
            if ERA.load(Relaxed) != era { return; }
            let made = Box::new(Photo { era, hwnd: w, cards: cards_of(Some((&px, size)), &look) });
            let p = Box::into_raw(made);
            if PostMessageW(to as HWND, PHOTO, 0, p as LPARAM) == 0 { drop(Box::from_raw(p)); }
        }
    });
}

fn look(o: &Open) -> Look {
    let p = pal();
    Look { card: o.card, s: o.s.max(1.0) * 0.8, ground: rgb3(p.bg), rim: rgb3(p.line), lit: rgb3(p.accent) }
}

/// A photograph came in (the message PHOTO).
pub(crate) unsafe fn take(sw: HWND, lp: LPARAM) {
    if lp == 0 { return; }
    let p = Box::from_raw(lp as *mut Photo);
    if p.era != ERA.load(Relaxed) { return; }
    let Some(size) = OPEN.with_borrow(|o| o.as_ref().map(|o| o.card)) else { return };
    let cards: Vec<Rc<Pic>> = p.cards.iter().filter_map(|(w, h, px)| Pic::of(*w, *h, px).map(Rc::new)).collect();
    if cards.len() == LEVELS {
        SHOTS.with_borrow_mut(|m| m.insert(p.hwnd, Shot { cards, size, real: true }));
        InvalidateRect(sw, null(), 0);
    }
}

// ---- painting

unsafe fn lay(to: HDC, p: &Pic, r: RECT, a: f32) {
    let f = BLENDFUNCTION { BlendOp: AC_SRC_OVER as u8, BlendFlags: 0, SourceConstantAlpha: (a.clamp(0.0, 1.0) * 255.0).round() as u8, AlphaFormat: AC_SRC_ALPHA as u8 };
    AlphaBlend(to, r.left, r.top, r.right - r.left, r.bottom - r.top, p.dc, 0, 0, p.w, p.h, f);
}

/// GDI leaves alpha at 0 where it wrote: inside `r`, which was solid before, it is put right.
unsafe fn solid(c: &Pic, r: RECT) {
    GdiFlush();
    let px = c.px();
    for y in r.top.max(0)..r.bottom.min(c.h) {
        for p in &mut px[(y * c.w + r.left.clamp(0, c.w)) as usize..(y * c.w + r.right.clamp(0, c.w)) as usize] { *p |= 0xFF00_0000; }
    }
}

unsafe fn round_on(c: &Pic, r: RECT, rad: f32, color: u32, a: f32) {
    c.draw(|g| {
        let path = crate::mac::round_path(r.left as f32, r.top as f32, (r.right - r.left) as f32, (r.bottom - r.top) as f32, rad);
        let mut br: *mut GpSolidFill = null_mut();
        GdipCreateSolidFill(((a * 255.0) as u32) << 24 | (color & 255) << 16 | (color & 0xFF00) | (color >> 16 & 255), &mut br);
        GdipFillPath(g, br as *mut GpBrush, path);
        GdipDeleteBrush(br as *mut GpBrush);
        GdipDeletePath(path);
    });
}

/// The frame at this moment on `c`; `icon`: the picture of card `i`.
#[allow(clippy::too_many_arguments)]
unsafe fn frame(c: &Pic, o: &Open, pos: f32, flash: f32, titles: &[String], icon: &dyn Fn(usize) -> HICON, close_hot: bool) {
    let (px, n) = (c.px(), o.wins.len());
    // the desktop goes dark behind the row, softly at its upper and lower end
    let bg = rgb3(pal().bg);
    for y in 0..c.h {
        let edge = (y.min(c.h - 1 - y) as f32 / (c.h as f32 * 0.2)).clamp(0.0, 1.0);
        let a = 0.68 * edge * edge * (3.0 - 2.0 * edge);
        let ch = |v: f32| (v * a) as u32;
        px[(y * c.w) as usize..((y + 1) * c.w) as usize].fill(((a * 255.0) as u32) << 24 | ch(bg[0]) << 16 | ch(bg[1]) << 8 | ch(bg[2]));
    }
    // the halo flares up behind the middle with every step
    let (cx, cy) = (c.w as f32 / 2.0, o.mid());
    let star = HALO.with_borrow_mut(|h| {
        let key = pal().accent ^ (o.card.0 as u32) << 8;
        if h.as_ref().is_none_or(|h| h.0 != key) {
            let (hw, hh) = ((o.card.0 as f32 * 1.98) as i32, (o.card.0 as f32 * 1.98 * 0.62) as i32);
            *h = Pic::new(hw, hh).map(|p| {
                p.px().fill(0);
                let light = mix(pal().accent, rgb(255, 255, 255), 0.5);
                p.draw(|g| {
                    for (grow, a) in [(1.0f32, 0.16f32), (0.985, 0.22), (0.96, 1.0)] { tape::halo_on(g, hw as f32 / 2.0, hh as f32 / 2.0, hw as f32 / 2.0 * grow, 0.62, if a < 1.0 { pal().accent } else { light }, a); }
                });
                (key, Rc::new(p))
            });
        }
        h.as_ref().map(|h| h.1.clone())
    });
    if let Some(star) = star {
        let k = 0.74 + 0.26 * flash;
        let (w, h) = (star.w as f32 * k, star.h as f32 * k);
        lay(c.dc, &star, RECT { left: (cx - w / 2.0) as i32, top: (cy - h / 2.0) as i32, right: (cx + w / 2.0) as i32, bottom: (cy + h / 2.0) as i32 }, 0.2 + 0.8 * flash);
    }
    // the cards, the farthest first
    let mut order: Vec<(f32, usize)> = (0..n).map(|i| (away(i, pos, n), i)).filter(|(d, _)| d.abs() < LEVELS as f32).collect();
    order.sort_by(|a, b| b.0.abs().total_cmp(&a.0.abs()));
    for &(d, i) in &order {
        let (r, (_, _, seen)) = (o.rect(d), place(d));
        SHOTS.with_borrow(|m| {
            let Some(shot) = m.get(&o.wins[i]) else { return };
            // between two places the chosen look goes over into the dark one
            let (low, k) = (d.abs().floor() as usize, d.abs().fract());
            let far = &shot.cards[(low + 1).min(LEVELS - 1)];
            let near = &shot.cards[low.min(LEVELS - 1)];
            if low == 0 && k > 0.01 {
                lay(c.dc, far, r, seen);
                lay(c.dc, near, r, seen * (1.0 - k));
            } else {
                lay(c.dc, if k < 0.5 { near } else { far }, r, seen);
            }
            if !shot.real {
                let ic = icon(i);
                let s = ((r.bottom - r.top) as f32 * 0.34) as i32;
                if !ic.is_null() && s > 8 && seen > 0.45 {
                    let at = RECT { left: (r.left + r.right - s) / 2, top: (r.top + r.bottom - s) / 2, right: (r.left + r.right + s) / 2, bottom: (r.top + r.bottom + s) / 2 };
                    DrawIconEx(c.dc, at.left, at.top, ic, s, s, 0, null_mut(), DI_NORMAL);
                    solid(c, at);
                }
            }
        });
    }
    // the names under them
    SetBkMode(c.dc, TRANSPARENT as i32);
    for &(d, i) in &order {
        if d.abs() > 2.6 { continue; }
        let (r, on) = (o.rect(d), d.abs() < 0.5);
        let size = if on { 15 } else { 13 };
        let f = CreateFontW(-sc(size), 0, 0, 0, if on { 600 } else { 400 }, 0, 0, 0, 1, 0, 0, 5, 0, wide(ui_face()).as_ptr());
        let of = SelectObject(c.dc, f);
        let title = titles.get(i).map_or("", |t| t);
        let (pad, ic_w, x_w) = (sc(12), sc(24), if on { sc(26) } else { 0 });
        let most = (r.right - r.left - 2 * pad - ic_w - x_w - sc(if on { 60 } else { 10 })).max(sc(30));
        let tw = (winrust_common::dwrite::measure_text(c.dc, title, 4000, DT_SINGLELINE | DT_NOPREFIX).0 + sc(2)).min(most);
        let (w, h) = (tw + 2 * pad + ic_w + x_w, sc(if on { 34 } else { 28 }));
        let x = if on { let cr = close_rect(&r); if tw >= most { cr.right + sc(6) - w } else { (r.left + r.right - w) / 2 } } else { (r.left + r.right - w) / 2 };
        let pill = RECT { left: x, top: r.bottom + sc(8), right: x + w, bottom: r.bottom + sc(8) + h };
        round_on(c, pill, sc(7) as f32, pal().bg, 1.0);
        let inner = RECT { left: pill.left + sc(6), right: pill.right - sc(6), ..pill };
        let ic = icon(i);
        if !ic.is_null() { DrawIconEx(c.dc, pill.left + pad - sc(2), pill.top + (h - sc(18)) / 2, ic, sc(18), sc(18), 0, null_mut(), DI_NORMAL); }
        text(c.dc, title, RECT { left: pill.left + pad + ic_w, right: pill.left + pad + ic_w + tw, ..pill }, if on { pal().text } else { pal().dim }, DT_LEFT);
        solid(c, inner);
        SelectObject(c.dc, of);
        DeleteObject(f);
    }
    // the × of the chosen one, once the row rests
    if let Some(r) = (flash >= 1.0).then(|| o.rect(0.0)) {
        let x = close_rect(&r);
        round_on(c, x, sc(5) as f32, if close_hot { 0x001C_2BC4 } else { pal().bg }, 1.0);
        let full = RECT { left: 0, top: 0, right: c.w, bottom: c.h };
        close_glyph(c.dc, x, full, if close_hot { rgb(255, 255, 255) } else { pal().text });
        solid(c, RECT { left: x.left + sc(4), right: x.right - sc(4), ..x });
    }
}

pub(crate) unsafe fn paint(host: HWND, wins: &[HWND]) {
    // DWM shows the window's alpha from now on (as preview_material does, which keeps the same note)
    if GetWindowLongPtrW(host, GWLP_USERDATA) == 0 {
        let effect = DWM_BLURBEHIND { dwFlags: DWM_BB_ENABLE, fEnable: 1, hRgnBlur: null_mut(), fTransitionOnMaximized: 0 };
        if DwmEnableBlurBehindWindow(host, &effect) >= 0 { SetWindowLongPtrW(host, GWLP_USERDATA, 1); }
    }
    let mut ps: PAINTSTRUCT = zeroed();
    let dc = BeginPaint(host, &mut ps);
    OPEN.with_borrow(|o| {
        let Some(o) = o else { return };
        CANVAS.with_borrow_mut(|c| {
            if c.as_ref().is_none_or(|c| (c.w, c.h) != (o.w, o.h)) { *c = Pic::new(o.w, o.h); }
            let Some(c) = c else { return };
            let titles: Vec<String> = wins.iter().map(|&w| win_title(w)).collect();
            let icon = |i: usize| { let ic = card_icon(host, i); if ic.is_null() { LoadIconW(null_mut(), IDI_APPLICATION) } else { ic } };
            let still = o.still();
            let flash = if still { 1.0 } else { ease(now_ms().saturating_sub(o.at) as f32 / GLIDE_MS) };
            let mut pt = POINT { x: 0, y: 0 };
            GetCursorPos(&mut pt);
            windows_sys::Win32::Graphics::Gdi::ScreenToClient(host, &mut pt);
            let x = close_rect(&o.rect(0.0));
            frame(c, o, o.pos(), flash, &titles, &icon, pt.x >= x.left && pt.x < x.right && pt.y >= x.top && pt.y < x.bottom);
            BitBlt(dc, 0, 0, o.w, o.h, c.dc, 0, 0, SRCCOPY);
            if !still { winrust_common::frames::next(host, STEP_TIMER); }
        });
    });
    EndPaint(host, &ps);
}

#[cfg(test)]
mod tests {
    use super::*;

    fn row(n: usize, to: usize) -> Open { Open { wins: (1..=n as isize).collect(), w: 2560, h: 900, card: (760, 415), s: 1.65, from: to as f32, to, at: 0 } }

    #[test]
    fn the_chosen_card_is_always_in_the_middle_and_neighbours_at_its_sides() {
        for n in 1..14 {
            for sel in 0..n {
                let o = row(n, sel);
                let c = o.cards();
                let mid = |r: &RECT| (r.left + r.right) / 2;
                assert!((mid(&c[sel]) - 1280).abs() <= 1, "{n}/{sel}");
                assert!(c.iter().all(|r| r.right - r.left <= c[sel].right - c[sel].left));
                if n > 2 {
                    assert!(mid(&c[(sel + 1) % n]) > 1280, "{n}/{sel}: the next one waits at the right");
                    assert!(mid(&c[(sel + n - 1) % n]) < 1280);
                }
                assert_eq!(card_at(&c, 1280, o.mid() as i32), Some(sel));
            }
        }
    }

    #[test]
    fn a_step_goes_the_short_way_round() {
        assert_eq!(away(0, 6.0, 7), 1.0);
        assert_eq!(away(6, 0.0, 7), -1.0);
        assert_eq!(away(1, 0.0, 2), 1.0);
        let (a, b) = (place(0.5), place(-0.5));
        assert!(a.0 < 1.0 && a.0 > 0.6 && a.1 == -b.1);
        assert_eq!(place(9.0).2, 0.0);
    }

    #[test]
    fn a_leaning_card_is_clear_at_two_corners_and_premultiplied() {
        let pic = vec![0xFF80_4020u32; 300 * 170];
        let px = leaning(Some(&pic), 300, 170, 1.0, [0.0; 3], [255.0, 0.0, 200.0], 3.0);
        assert_eq!((px[0] >> 24, px[299] >> 24 > 100, px[300 * 169] >> 24 > 100, px[300 * 170 - 1] >> 24), (0, true, true, 0));
        assert_eq!(px[300 * 85 + 150], 0xFF80_4020);
        assert!(px.iter().all(|p| [p >> 16 & 255, p >> 8 & 255, p & 255].iter().all(|&c| c <= p >> 24)));
        assert_eq!(shrink(&pic, (300, 170), (30, 17)), vec![0xFF80_4020u32; 510]);
    }

    /// Pictures to look at: FATE_SHOTS=<folder>, `-- --ignored carousel_picture`.
    #[test]
    #[ignore]
    fn carousel_picture() {
        unsafe {
            let (mut tok, mut inp): (usize, GdiplusStartupInput) = (0, zeroed());
            inp.GdiplusVersion = 1;
            GdiplusStartup(&mut tok, &inp, null_mut());
            let o = row(7, 1);
            let look = look(&o);
            for (i, w) in o.wins.iter().enumerate() {
                let (w0, h0) = (1600, 900);
                let src: Vec<u32> = (0..w0 * h0).map(|p| { let (x, y) = (p % w0, p / w0); if y < 60 { 0xFF30_3040 } else if (x / 80 + y / 80 + i as i32) % 2 == 0 { 0xFFD0_9060 + i as u32 * 0x0A_12 } else { 0xFFF0_E8E0 } }).collect();
                let pic = (i != 2).then_some((&src[..], (w0, h0)));
                let cards = cards_of(pic, &look).into_iter().filter_map(|(w, h, px)| Pic::of(w, h, &px).map(Rc::new)).collect();
                SHOTS.with_borrow_mut(|m| m.insert(*w, Shot { cards, size: o.card, real: i != 2 }));
            }
            let c = Pic::new(o.w, o.h).unwrap();
            let titles: Vec<String> = ["Zen", "Discord", "Проводник", "Path of Exile 2", "Spotify", "Блокнот", "Steam"].iter().map(|t| t.to_string()).collect();
            let icon = |_: usize| LoadIconW(null_mut(), IDI_APPLICATION);
            for (n, pos, flash) in [(0, 1.0, 1.0), (1, 0.45, 0.5)] {
                let t = std::time::Instant::now();
                frame(&c, &o, pos, flash, &titles, &icon, false);
                eprintln!("frame {n}: {:?}", t.elapsed());
                GdiFlush();
                crate::fate::save("carousel", n, c.bits, c.w, c.h);
            }
        }
    }
}
