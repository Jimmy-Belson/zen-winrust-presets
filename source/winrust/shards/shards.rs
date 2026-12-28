//! The dock as splinters of the halo (`shape=11`): every app stands on a shard of its own, the one in front rises with the
//! rays behind it, the status group lies on a leaning plate. They float: the finished frame is shown with a slow wave in
//! its columns, so nothing is painted again for it.

use super::capture::CACHE;
use super::fade::Key;
use super::shape::{P, blend, step};
use super::*;

/// One shard: its middle and size in px, how far its tips lean, its colours (r, g, b) and how much of the halo is lit.
#[derive(Clone, Copy)]
pub(crate) struct Shard {
    pub(crate) x: f32,
    pub(crate) y: f32,
    pub(crate) w: f32,
    pub(crate) h: f32,
    pub(crate) lean: f32,
    pub(crate) fill: u32,
    pub(crate) rim: u32,
    pub(crate) halo: f32,
}

fn rgb(c: u32) -> [f32; 3] { [(c & 255) as f32, (c >> 8 & 255) as f32, (c >> 16 & 255) as f32] }

/// How far (x, y) is outside a convex shape, whichever way round its corners go; negative inside.
fn convex(x: f32, y: f32, v: &[P]) -> f32 {
    let n = v.len();
    let area: f32 = (0..n).map(|i| { let (a, b) = (v[i], v[(i + 1) % n]); a.0 * b.1 - b.0 * a.1 }).sum();
    (0..n).map(|i| {
        let ((ax, ay), (bx, by)) = (v[i], v[(i + 1) % n]);
        let (ex, ey) = (bx - ax, by - ay);
        (ey * (x - ax) - ex * (y - ay)) / (ex * ex + ey * ey).sqrt().max(1e-3) * area.signum()
    }).fold(f32::MIN, f32::max)
}

fn lay(px: &mut [u32], w: i32, h: i32, v: &[P], out: f32, c: [f32; 3], a: f32) {
    let (x0, x1) = v.iter().fold((f32::MAX, f32::MIN), |m, p| (m.0.min(p.0), m.1.max(p.0)));
    let (y0, y1) = v.iter().fold((f32::MAX, f32::MIN), |m, p| (m.0.min(p.1), m.1.max(p.1)));
    for y in ((y0 - out - 1.0).floor() as i32).max(0)..((y1 + out + 2.0).ceil() as i32).min(h) {
        for x in ((x0 - out - 1.0).floor() as i32).max(0)..((x1 + out + 2.0).ceil() as i32).min(w) {
            let k = step(convex(x as f32 + 0.5, y as f32 + 0.5, v) - out) * a;
            if k > 0.0 { let i = (y * w + x) as usize; px[i] = blend(px[i], c, k, false); }
        }
    }
}

/// The surface of the dock: the shards, those behind first, and the plate from `plate.0` to `plate.1`.
pub(crate) fn body(w: i32, h: i32, s: f32, shards: &[Shard], plate: [f32; 4], look: [u32; 3]) -> Vec<u32> {
    let mut px = vec![0u32; (w * h) as usize];
    let [fill, rim, light] = look.map(rgb);
    let [x0, y0, x1, y1] = plate;
    let k = (y1 - y0) * 0.2;
    let v = [(x0 + k, y0), (x1 + k, y0), (x1 - k, y1), (x0 - k, y1)];
    lay(&mut px, w, h, &v, 0.0, rim, 1.0);
    lay(&mut px, w, h, &v, -1.4 * s, fill, 1.0);
    let mut order: Vec<&Shard> = shards.iter().collect();
    order.sort_by(|a, b| a.halo.total_cmp(&b.halo));
    for d in order {
        if d.halo > 0.01 {
            let (cy, r) = (d.y - 9.0 * s, 54.0 * s * (0.6 + 0.4 * d.halo));
            for ray in crate::tape::rays(r, 1.0).into_iter().skip(1) {
                let ray: Vec<P> = ray.into_iter().map(|(x, y)| (d.x + x, cy + y)).collect();
                lay(&mut px, w, h, &ray, 1.0 * s, fill, 0.35 * d.halo); // an edge of dark: it is seen on a bright wallpaper too
                lay(&mut px, w, h, &ray, 0.0, light, d.halo);
            }
        }
        let v = [(d.x + d.lean, d.y - d.h), (d.x + d.w / 2.0, d.y - d.h * 0.3), (d.x - d.lean, d.y + d.h * 0.62), (d.x - d.w / 2.0, d.y - d.h * 0.12)];
        lay(&mut px, w, h, &v, 0.0, rgb(d.rim), 1.0);
        lay(&mut px, w, h, &v, -1.5 * s, rgb(d.fill), 1.0);
    }
    px
}

/// Puts `made` under the next frame of the dock; its shards end at column `end`.
pub(crate) unsafe fn stand(hwnd: HWND, bits: *mut u32, w: i32, h: i32, made: Vec<u32>, end: i32) {
    if bits.is_null() || made.len() != (w * h) as usize { return; }
    std::slice::from_raw_parts_mut(bits, made.len()).copy_from_slice(&made);
    CACHE.with_borrow_mut(|c| {
        let e = c.entry(hwnd as isize).or_default();
        (e.live, e.holes, e.key) = (true, true, Key { w, h, ..Key::default() });
        e.was.clear();
        e.fade = None;
        e.spans = vec![(0, w); h as usize];
        e.tied = vec![(0, end)];
        e.baked = made;
    });
}

/// `from` with the columns before `end` raised and lowered by the wave of the moment `t`.
pub(super) fn wave(from: &[u32], to: &mut [u32], w: i32, h: i32, end: i32, s: f32, t: f64) {
    let end = end.clamp(0, w) as usize;
    let (wu, turn) = (w as usize, (t * 1.35).rem_euclid(std::f64::consts::TAU) as f32);
    let cols: Vec<(i32, u32)> = (0..end).map(|x| {
        let calm = ((end - x) as f32 / (50.0 * s)).min(1.0);
        let d = 2.2 * s * calm * (x as f32 / s * 0.021 - turn).sin();
        (d.floor() as i32, ((d - d.floor()) * 256.0) as u32)
    }).collect();
    for y in 0..h {
        let row = &mut to[y as usize * wu..y as usize * wu + end];
        for (x, (p, &(d, k))) in row.iter_mut().zip(&cols).enumerate() {
            let at = |y: i32| if (0..h).contains(&y) { from[y as usize * wu + x] } else { 0 };
            let (a, b) = (at(y - d), at(y - d - 1));
            *p = if a == b { a } else {
                let ch = |m: u32, sh: u32| (((a >> sh & m) * (256 - k) + (b >> sh & m) * k) >> 8 & m) << sh;
                ch(0x00FF_00FF, 0) | ch(0x00FF_00FF, 8)
            };
        }
    }
}

/// Whether `hwnd` floats, and to which column.
fn afloat(hwnd: HWND) -> Option<i32> {
    if winrust_common::style::panel_cfg().shape != 11 || !winrust_common::motion::enabled() || PICTURE.get().is_some() { return None; }
    CACHE.with_borrow(|c| c.get(&(hwnd as isize)).and_then(|e| e.tied.first().map(|t| t.1)))
}

/// The frame about to be shown, as the wave has it now.
pub(super) fn float(hwnd: HWND, frame: &mut [u32], w: i32, h: i32) {
    if hwnd as isize != crate::BAR.load(Relaxed) { return; }
    let Some(end) = afloat(hwnd) else { return };
    let from = frame.to_vec();
    wave(&from, frame, w, h, end, crate::display_scale(), super::sway::now());
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn shards_stay_in_the_window_and_the_wave_keeps_them_whole() {
        let (w, h) = (400, 112);
        let d = |x: f32, halo: f32| Shard { x, y: 76.0 - 14.0 * halo, w: 64.0, h: 48.0, lean: 8.0, fill: 0x40_1020, rim: 0xD060_E0, halo };
        let px = body(w, h, 1.0, &[d(60.0, 0.0), d(122.0, 1.0)], [220.0, 44.0, 380.0, 90.0], [0x40_1020, 0x8040_60, 0xFFC0_F0]);
        assert_eq!(px[(70 * w + 60) as usize] >> 24, 255);
        assert_eq!(px[(66 * w + 300) as usize] >> 24, 255);
        assert_eq!(px[(4 * w + 200) as usize], 0);
        for p in &px { assert!([p >> 16 & 255, p >> 8 & 255, p & 255].iter().all(|&c| c <= p >> 24)); }
        let mut to = px.clone();
        wave(&px, &mut to, w, h, 200, 1.0, 0.7);
        assert!(to != px);
        for y in 0..h as usize { assert_eq!(to[y * 400 + 200..(y + 1) * 400], px[y * 400 + 200..(y + 1) * 400], "the plate lies still"); }
        for p in &to { assert!([p >> 16 & 255, p >> 8 & 255, p & 255].iter().all(|&c| c <= (p >> 24) + 1)); }
        assert_eq!(to[(70 * w + 60) as usize] >> 24, 255);
    }

    /// The dock to look at: FATE_SHOTS=<folder> and WINRUST_DATA=<settings>, `-- --ignored shards_picture`.
    #[test]
    #[ignore]
    fn shards_picture() {
        use windows_sys::Win32::Graphics::GdiPlus::*;
        use windows_sys::Win32::UI::Shell::ExtractIconExW;
        unsafe {
            let (mut tok, mut inp): (usize, GdiplusStartupInput) = (0, std::mem::zeroed());
            inp.GdiplusVersion = 1;
            GdiplusStartup(&mut tok, &inp, null_mut());
            crate::SCALE.set(1.0);
            let win = std::env::var("WINDIR").unwrap();
            let files = ["explorer.exe", "notepad.exe", "regedit.exe", "System32\\mspaint.exe", "System32\\cmd.exe", "System32\\taskmgr.exe", "System32\\mstsc.exe", "System32\\charmap.exe", "System32\\control.exe", "HelpPane.exe"];
            let fg = GetForegroundWindow();
            for (n, front) in [(0, 3usize), (1, 6)] {
                let mut v = vec![crate::Btn { pin: None, wins: Vec::new(), icon: null_mut(), mon: 0, title: String::new() }];
                for (i, f) in files.iter().enumerate() {
                    let path: Vec<u16> = format!("{win}\\{f}\0").encode_utf16().collect();
                    let mut big = null_mut();
                    ExtractIconExW(path.as_ptr(), 0, &mut big, null_mut(), 1);
                    let wins = if i + 1 == front { vec![fg] } else if i % 3 != 2 { vec![(0x10 + i) as HWND] } else { Vec::new() };
                    v.push(crate::Btn { pin: None, wins, icon: big, mon: 0, title: String::new() });
                }
                crate::PRIMARY_N.set(v.len());
                crate::BTNS.set(v);
                crate::HOT.set(2);
                let (w, h) = (crate::mac::width(), crate::mac::bar_height());
                let (bmp, bits) = crate::mac::dib(null_mut(), w, h);
                let dc = CreateCompatibleDC(null_mut());
                let old = SelectObject(dc, bmp);
                for _ in 0..12 { // until every shard has risen
                    std::slice::from_raw_parts_mut(bits, (w * h) as usize).fill(0);
                    crate::mac::shards_stand(null_mut(), bits, w, h);
                    std::thread::sleep(Duration::from_millis(30));
                }
                SetBkMode(dc, TRANSPARENT as i32);
                let t = std::time::Instant::now();
                std::slice::from_raw_parts_mut(bits, (w * h) as usize).fill(0);
                crate::mac::shards_stand(null_mut(), bits, w, h);
                let stood = t.elapsed();
                crate::mac::paint(dc, RECT { left: 0, top: 0, right: w, bottom: h }, crate::bar_fonts());
                finish(null_mut(), bits, w, h);
                eprintln!("{w} x {h}, shards {stood:?}, all {:?}", t.elapsed());
                crate::fate::save("shards", n, bits, w, h);
                SelectObject(dc, old);
                DeleteObject(bmp);
                DeleteDC(dc);
            }
        }
    }
}