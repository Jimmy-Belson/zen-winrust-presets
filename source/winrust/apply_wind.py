"""Dusk islands, knots that glow and a thread that moves in the wind. usage: apply_wind.py <scratch>"""
import pathlib, sys

S = pathlib.Path(sys.argv[1]); R = S / "wr/src/WinRust-0.9.0"; T = R / "plugins/topbar/src"; A = S / "app"


def edit(path, pairs, bom=False):
    t = path.read_text("utf-8-sig"); crlf = "\r\n" in t; t = t.replace("\r\n", "\n")
    for a, b in pairs:
        assert t.count(a) == 1, (path.name, t.count(a), a[:100]); t = t.replace(a, b)
    path.write_text(t, "utf-8-sig" if bom else "utf-8", newline="\r\n" if crlf or bom else "\n")


# ---- settings
edit(R / "common/src/style/panel.rs", [
    ("    pub knot2: u8,\n", "    pub knot2: u8,\n    /// How strongly the thread's loose ends move in the wind, 0 (still) .. 100.\n    pub wind: u8,\n"),
    ("knot1: 1, knot2: 4, border: 0,", "knot1: 1, knot2: 4, wind: 0, border: 0,"),
    ('                    "border" => c.border = to(8),\n', '                    "wind" => c.wind = to(100),\n                    "border" => c.border = to(8),\n'),
    ("7 wavy top, 8 a tab grown out of the screen's edge.", "7 wavy top, 8 a tab grown out of the screen's edge, 9 softly rounded whatever the roundness setting."),
    ("4 the red thread, 5 rain;", "4 the red thread, 5 rain, 6 dusk over the hills;"),
    ("pub const SHAPES: u8 = 9;\npub const MOTIFS: u8 = 6;", "pub const SHAPES: u8 = 10;\npub const MOTIFS: u8 = 7;"),
    ("knot2=99\\r\\n", "knot2=99\\r\\nwind=50\\r\\n"), ("knot1: 2, knot2: 6, border: 3,", "knot1: 2, knot2: 6, wind: 50, border: 3,"),
    ('parse_panel("shape=9").shape, parse_panel("motif=6").motif', 'parse_panel("shape=10").shape, parse_panel("motif=7").motif')])

# ---- drawing
sh = T / "liquid/shape.rs"; t = sh.read_text("utf-8")
a = t.index("/// The thread between the islands, tied in each gap, and its two loose ends"); b = t.index("/// How much of the pattern's colour lies at")
t = t[:a] + '''/// The wind at a moment: how far on each of its waves is (kept within one turn: a clock that ran for days stays exact)
/// and how hard it blows. It comes from the left and is never quite the same twice.
pub(super) struct Wind {
    slow: f32,
    fast: f32,
    ripple: f32,
    gusts: [f32; 3],
    k: f32,
}

impl Wind {
    pub(super) fn at(t: f64, strength: u8) -> Wind {
        let turn = |w: f64| (t * w % std::f64::consts::TAU) as f32;
        Wind { slow: turn(1.15), fast: turn(2.1), ripple: turn(6.3), gusts: [turn(0.41), turn(0.67), turn(0.173)], k: strength as f32 / 100.0 }
    }
    /// 0.25 .. 1 at `x` logical px downwind: a gust runs along the thread.
    fn gust(&self, x: f32) -> f32 {
        let [a, b, c] = self.gusts;
        let v = (a - x * 0.0021).sin() + 0.7 * (b - x * 0.0034 + 1.1).sin() + 0.6 * (c - x * 0.0009 + 2.3).sin();
        0.25 + 0.75 * (0.5 + v / 4.6).clamp(0.0, 1.0)
    }
    /// How far the thread is off its middle `out` logical px from the island it is tied to, in dock heights.
    /// `side`: 1 = the end that flies downwind (right), -1 = the one the wind comes along (left).
    fn off(&self, out: f32, side: f32) -> f32 {
        let e = (out / 90.0).clamp(0.0, 1.0);
        let hold = e * e * (3.0 - 2.0 * e);
        let rest = 0.24 * (out * 0.021).sin() + 0.13 * (out * 0.0473 + 1.3).sin();
        if self.k <= 0.0 {
            return hold * rest;
        }
        let g = self.gust(out * side);
        let wave = 0.16 * (out * 0.017 * side - self.slow).sin() + 0.075 * (out * 0.039 * side - self.fast + 1.7).sin();
        let flutter = 0.045 * ((g - 0.62) / 0.38).clamp(0.0, 1.0) * (out * 0.105 * side - self.ripple).sin();
        let v = rest * 0.6 + 2.0 * self.k * (g * wave + flutter);
        hold * v / (1.0 + (v / 0.44) * (v / 0.44)).sqrt() // never out of the window
    }
    /// How far a loose tail is turned, radians.
    fn swing(&self) -> f32 {
        if self.k <= 0.0 { 0.0 } else { self.k * (0.33 * self.gust(0.0) * self.fast.sin() + 0.12 * (self.slow + 0.8).sin()) }
    }
}

/// The two loose ends, from the first and the last island to the window's sides. What is drawn there is replaced.
pub(super) fn ends(px: &mut [u32], w: i32, h: i32, s: f32, rim: [f32; 3], (first, last): (i32, i32), wind: &Wind) {
    let hf = h as f32;
    let reach = 9.0 * s;
    for x in (0..first.min(w)).chain(last.max(0)..w) {
        let left = x < first;
        let out = if left { first as f32 - x as f32 - 0.5 } else { x as f32 + 0.5 - last as f32 } / s;
        let side = if left { -1.0 } else { 1.0 };
        let y_at = |o: f32| hf / 2.0 + wind.off(o.max(0.0), side) * hf;
        let yy = y_at(out);
        let bend = len(1.0, (y_at(out + 0.5) - y_at(out - 0.5)) / s);
        for y in 0..h {
            px[(y * w + x) as usize] = 0;
        }
        for y in ((yy - reach * bend) as i32).max(0)..((yy + reach * bend) as i32 + 1).min(h) {
            let d = (y as f32 + 0.5 - yy).abs() / bend;
            let fall = 1.0 - d / reach;
            let a = step(d - 1.05 * s).max(if fall > 0.0 { 0.36 * (-d / (3.4 * s)).exp() * fall.min(0.3) / 0.3 } else { 0.0 });
            if a > 0.004 {
                px[(y * w + x) as usize] = blend(0, rim, a, true);
            }
        }
    }
}

/// The columns `cols` of the gap `g` (a right and a left edge) with its knot, over what is there.
fn tie(px: &mut [u32], w: i32, h: i32, s: f32, rim: [f32; 3], g: (i32, i32), n: u8, cols: std::ops::Range<i32>, wind: &Wind) {
    let hf = h as f32;
    let light = mix(rim, [255.0; 3], 0.42);
    let dark = mix(rim, [16.0, 6.0, 20.0], 0.84);
    let k = s.min(hf / 34.0); // a low dock gets a smaller knot
    let (cx, cy) = ((g.0 + g.1) as f32 / 2.0, hf / 2.0);
    let knot = KNOTS[n.clamp(1, 6) as usize - 1];
    // the whipping's loose tail bends more the further it is from the coil
    let turned: Option<Vec<P>> = (n == 4 && wind.k > 0.0).then(|| {
        let tail = knot[knot.len() - 1].4;
        let (ax, ay) = tail[0];
        let m = (tail.len() - 1) as f32;
        tail.iter().enumerate().map(|(i, &(x, y))| {
            let (sin, cos) = (wind.swing() * i as f32 / m).sin_cos();
            (ax + (x - ax) * cos - (y - ay) * sin, ay + (x - ax) * sin + (y - ay) * cos)
        }).collect()
    });
    let lines = |i: usize| -> (&[P], &[P]) {
        match &turned {
            Some(v) if i == knot.len() - 1 => (v, v),
            _ => (knot[i].3, knot[i].4),
        }
    };
    for y in 0..h {
        for x in cols.start.max(0)..cols.end.min(w) {
            let i = (y * w + x) as usize;
            let (dx, dy) = ((x as f32 + 0.5 - cx) / k, (y as f32 + 0.5 - cy) / k);
            // the light around it, as the thread has it
            let string = if dx.abs() > 20.0 { dy.abs() - 1.05 } else { f32::MAX };
            let mut far = string;
            for stroke in knot {
                far = far.min(near(dx, dy, stroke.4, false) - stroke.1 / 2.0); // of the tail at rest: the light on the islands stays still
            }
            let halo = 0.42 * (-far.max(0.0) / 3.6).exp() * ((1.0 - far / 11.0) / 0.4).clamp(0.0, 1.0);
            if halo > 0.004 {
                px[i] = blend(px[i], rim, halo, false);
            }
            if dx.abs() > 20.5 {
                px[i] = blend(px[i], rim, step((dy.abs() - 1.1) * k), px[i] >> 24 == 255); // from the knot to the island
            }
            for (j, &(edge, cord, shine, _, _)) in knot.iter().enumerate() {
                let (under, over) = lines(j);
                let d = near(dx, dy, over, false);
                if edge > 0.0 && d < edge {
                    let e = step((near(dx, dy, under, true) - edge / 2.0) * k);
                    if e > 0.0 {
                        px[i] = blend(px[i], dark, e, false);
                    }
                }
                let a = step((d - cord / 2.0) * k);
                if a > 0.0 {
                    px[i] = blend(px[i], rim, a, false);
                    px[i] = blend(px[i], light, step((near(dx + 0.3, dy + 0.6, over, false) - shine / 2.0) * k).min(a) * 0.85, false);
                }
            }
        }
    }
}

fn knot_of(cfg: &PanelCfg, gap: usize) -> u8 {
    if gap == 0 { cfg.knot1 } else { cfg.knot2 }
}

/// The thread between the islands, tied in each gap, and its two loose ends that swing out to the window's sides. It is
/// fastened to the islands' ends and never runs behind them.
fn string(px: &mut [u32], w: i32, h: i32, s: f32, rim: [f32; 3], parts: &[(i32, i32)], cfg: &PanelCfg, wind: &Wind) {
    let (Some(&(first, _)), Some(&(_, last))) = (parts.first(), parts.last()) else { return };
    ends(px, w, h, s, rim, (first, last), wind);
    let lap = (2.0 * s) as i32;
    for (n, g) in parts.windows(2).enumerate() {
        let g = (g[0].1, g[1].0);
        tie(px, w, h, s, rim, g, knot_of(cfg, n), g.0 - lap..g.1 + lap, wind);
    }
}

/// What the wind moves, drawn anew in a frame that is otherwise ready. Returns the columns that changed.
pub(super) fn blow(px: &mut [u32], w: i32, h: i32, s: f32, cfg: &PanelCfg, parts: &[(i32, i32)], t: f64) -> Vec<(i32, i32)> {
    let (Some(&(first, _)), Some(&(_, last))) = (parts.first(), parts.last()) else { return Vec::new() };
    let (wind, rim) = (Wind::at(t, cfg.wind), rgb(cfg.rim()));
    ends(px, w, h, s, rim, (first, last), &wind);
    let mut out = vec![(0, first), (last, w)];
    let k = s.min(h as f32 / 34.0);
    for (n, g) in parts.windows(2).enumerate() {
        let g = (g[0].1, g[1].0);
        if knot_of(cfg, n) == 4 {
            let cx = (g.0 + g.1) as f32 / 2.0;
            let cols = ((cx + 3.0 * k) as i32).max(g.0)..g.1; // as far as the tail swings
            for y in 0..h {
                px[(y * w + cols.start) as usize..(y * w + cols.end) as usize].fill(0);
            }
            tie(px, w, h, s, rim, g, 4, cols.clone(), &wind);
            out.push((cols.start, cols.end));
        }
    }
    out.retain(|c| c.1 > c.0);
    out
}

/// Evening over the hills: night above, the last light low down, two ridges in front of it and stars.
fn dusk(x: f32, y: f32, h: f32, s: f32, c1: [f32; 3], c2: [f32; 3], rim: [f32; 3]) -> [f32; 3] {
    let v = y / h;
    let (blue, violet) = (mix(c1, c2, 0.8), mix(c2, rim, 0.42));
    let mut c = if v < 0.42 { mix(c1, blue, v / 0.42) } else if v < 0.7 { mix(blue, violet, (v - 0.42) / 0.28) } else { mix(violet, rim, (v - 0.7) / 0.2 * 0.85) };
    let (k, _) = motif(2, x, y, h, s);
    c = mix(c, [226.0, 236.0, 255.0], k * (1.0 - (v - 0.3) / 0.24).clamp(0.0, 1.0));
    let ridge = |salt: u32, wide: f32| {
        let u = x / (wide * s);
        let i = u.floor();
        let (a, b) = (noise(i as i32, salt), noise(i as i32 + 1, salt));
        (a + (b - a) * (u - i)) * 2.0 - 1.0
    };
    c = mix(c, mix(c1, violet, 0.42), step(h * (0.68 + 0.08 * ridge(41, 25.0)) - y) * 0.92);
    mix(c, mix(c1, [0.0; 3], 0.3), step(h * (0.83 + 0.06 * ridge(43, 19.0)) - y) * 0.97)
}

''' + t[b:]
for x, y in [("            _ => round_box(x, y, w, h, [r; 4]),\n", "            9 => round_box(x, y, w, h, [(h * 0.32).min(w / 2.0); 4]),\n            _ => round_box(x, y, w, h, [r; 4]),\n"),
             ("cfg: &PanelCfg, parts: &[(i32, i32)]) {\n    let (c1, c2) = cfg.colors();", "cfg: &PanelCfg, parts: &[(i32, i32)], t: f64) {\n    let (c1, c2) = cfg.colors();"),
             ("                if cfg.motif > 0 && cfg.motif_alpha > 0 {\n", "                if cfg.motif == 6 {\n                    c = mix(c, dusk(fx, fy, hf, s, c1, c2, rim), cfg.motif_alpha as f32 / 100.0);\n                } else if cfg.motif > 0 && cfg.motif_alpha > 0 {\n"),
             ("        string(px, w, h, s, rim, parts, cfg);\n", "        string(px, w, h, s, rim, parts, cfg, &Wind::at(t, cfg.wind));\n"),
             ("dress(&mut px, w, h, h / 2, 1.0, cfg, parts);", "dress(&mut px, w, h, h / 2, 1.0, cfg, parts, 0.0);"),
             ("dress(&mut px, w, h, h / 2, h as f32 / 47.0, &cfg, &parts);", "dress(&mut px, w, h, h / 2, h as f32 / 47.0, &cfg, &parts, 0.0);"),
             ("knot1, knot2, ..PANEL_DEFAULT }, &parts);", "knot1, knot2, ..PANEL_DEFAULT }, &parts, 0.0);"),
             ("        dress(&mut px, 1800, 47, 23, 1.0, &PanelCfg { fill: 2, color: 0x0A1530, color2: 0x1E3670, border: 2, border_color: 0xEE6F86, glow: 15, link: true, ..PANEL_DEFAULT }, &[(300, 470), (510, 1000), (1040, 1500)]);\n        super::super::surface::picture(&dir.join(\"link.bmp\"), &px, 1800, 47);\n",
              "        let evening = PanelCfg { fill: 2, color: 0x0A1530, color2: 0x1E3670, shape: 9, border: 2, border_color: 0xEE6F86, glow: 15, motif: 6, motif_alpha: 100, link: true, wind: 50, ..PANEL_DEFAULT };\n        for i in 0..8 {\n            dress(&mut px, 1800, 47, 23, 1.0, &evening, &[(300, 470), (510, 1000), (1040, 1500)], 100.0 + i as f64 * 0.4);\n            super::super::surface::picture(&dir.join(format!(\"wind{i}.bmp\")), &px, 1800, 47);\n        }\n"),
             ("    /// Every knot is there, no two look the same", '''    /// The wind moves the loose ends and nothing else, smoothly, and they stay inside the window; a moment drawn into a ready
    /// frame is the same as that moment drawn from the start.
    #[test]
    fn the_wind_moves_only_the_loose_ends() {
        let (w, h, parts) = (1600, 47, [(400, 560), (600, 900), (940, 1200)]);
        let cfg = PanelCfg { fill: 2, color: 0x0A1530, color2: 0x1E3670, border: 2, border_color: 0xEE6F86, motif: 6, motif_alpha: 100, link: true, knot1: 1, knot2: 4, wind: 100, ..PANEL_DEFAULT };
        let fresh = |t: f64| {
            let mut px = vec![0u32; (w * h) as usize];
            dress(&mut px, w, h, 23, 1.0, &cfg, &parts, t);
            px
        };
        let row = |px: &[u32], x: i32| {
            let (mut sum, mut at) = (0.0f32, 0.0f32);
            for y in 0..h {
                let a = (px[(y * w + x) as usize] >> 24) as f32;
                let a = if a > 128.0 { a } else { 0.0 };
                (sum, at) = (sum + a, at + a * y as f32);
            }
            at / sum
        };
        let mut px = fresh(5000.0);
        let mut moved = 0.0f32;
        for i in 1..=600 {
            let (t, before) = (5000.0 + i as f64 / 60.0, [40, 200, 330, 1300, 1450, 1580].map(|x| row(&px, x)));
            let was = px.clone();
            let cols = blow(&mut px, w, h, 1.0, &cfg, &parts, t);
            for (n, x) in [40, 200, 330, 1300, 1450, 1580].into_iter().enumerate() {
                let (a, b) = (before[n], row(&px, x));
                assert!((a - b).abs() < 1.2, "a jump of {} at {x}, {t}", a - b);
                assert!(b > 1.5 && b < h as f32 - 2.5, "out of the window at {x}: {b}");
                moved = moved.max((b - 23.0).abs());
            }
            for y in 0..h {
                for x in 0..w {
                    let j = (y * w + x) as usize;
                    assert!(px[j] == was[j] || cols.iter().any(|c| x >= c.0 && x < c.1), "changed at {x} without saying so");
                    assert!(px[j] == was[j] || !parts.iter().any(|p| x >= p.0 && x < p.1), "an island changed at {x}");
                }
            }
        }
        assert!(moved > 4.0, "it hardly moves: {moved}");
        assert!(px == fresh(5010.0));
    }

    /// Every knot is there, no two look the same'''),
             ]:
    assert t.count(x) == 1, (t.count(x), x[:100]); t = t.replace(x, y)
sh.write_text(t, "utf-8", newline="\n")

# ---- the clock of the wind and its frames
(T / "liquid/sway.rs").write_text('''//! The wind in the dock's thread: sixty times a second its loose ends are drawn anew into the frame that is on screen, and
//! only those columns are handed to Windows. Nothing runs while there is nothing to see: the dock is away, a full-screen app
//! is in front, Windows' animation effects are off or the battery saver is on.

use super::*;
use super::capture::CACHE;
use super::tilt_fill::{TILT, tilted};
use std::sync::{Condvar, Mutex, atomic::{AtomicBool, AtomicIsize, Ordering::Relaxed}};

pub(crate) const SWAY_TIMER: usize = 0x4C53;
const FRAME: Duration = Duration::from_micros(16_600);

static GOING: AtomicIsize = AtomicIsize::new(0); // the dock whose thread moves
static ASKED: AtomicBool = AtomicBool::new(false); // a frame is on its way to it: no second one before it is drawn
static LOCK: Mutex<()> = Mutex::new(());
static WAKE: Condvar = Condvar::new();

/// Seconds on the wind's clock.
pub(super) fn now() -> f64 {
    static T0: std::sync::OnceLock<std::time::Instant> = std::sync::OnceLock::new();
    T0.get_or_init(std::time::Instant::now).elapsed().as_secs_f64()
}

unsafe fn wanted(hwnd: HWND) -> bool {
    let c = winrust_common::style::panel_cfg();
    c.link && c.wind > 0 && crate::mac_dock() && winrust_common::motion::enabled() && IsWindowVisible(hwnd) != 0
        && !crate::FULLSCREEN.load(Relaxed) && !crate::SAVER.load(Relaxed) && crate::dim::amount(hwnd) == 0
}

/// Starts or stops the wind, as things stand. Asked after every full frame and once a second.
pub(crate) unsafe fn keep(hwnd: HWND) {
    if !wanted(hwnd) {
        GOING.store(0, Relaxed);
        return;
    }
    if GOING.swap(hwnd as isize, Relaxed) != 0 {
        return;
    }
    static STARTED: AtomicBool = AtomicBool::new(false);
    if !STARTED.swap(true, Relaxed) && std::thread::Builder::new().name("sway".into()).spawn(pace).is_err() {
        STARTED.store(false, Relaxed);
        GOING.store(0, Relaxed);
        return;
    }
    let _g = LOCK.lock().unwrap_or_else(|e| e.into_inner());
    WAKE.notify_one();
}

fn pace() {
    let mut due = std::time::Instant::now();
    loop {
        let g = LOCK.lock().unwrap_or_else(|e| e.into_inner());
        drop(WAKE.wait_while(g, |_| GOING.load(Relaxed) == 0));
        due = (due + FRAME).max(std::time::Instant::now());
        std::thread::sleep(due.saturating_duration_since(std::time::Instant::now()).max(FRAME / 2));
        let h = GOING.load(Relaxed);
        if h != 0 && !ASKED.swap(true, Relaxed) {
            unsafe { PostMessageW(h as HWND, WM_TIMER, SWAY_TIMER, 0) };
        }
    }
}

/// A frame of the wind is due: whether to draw it.
pub(crate) unsafe fn due(hwnd: HWND) -> bool {
    ASKED.store(false, Relaxed);
    let go = wanted(hwnd);
    if !go {
        GOING.store(0, Relaxed);
    }
    go
}

/// Draws the moment into the dock's frame `bits`, in what is kept of it as well (the next full frame goes on from here).
/// Returns the columns to show; none while the dock fades to another look, lies down or slides.
pub(crate) unsafe fn blow(hwnd: HWND, bits: *mut u32, w: i32, h: i32) -> Vec<(i32, i32)> {
    if bits.is_null() || PICTURE.get().is_some() || tilted(hwnd) || crate::bar_sliding() {
        return Vec::new();
    }
    CACHE.with_borrow_mut(|c| {
        let Some(e) = c.get_mut(&(hwnd as isize)) else { return Vec::new() };
        let len = (w * h) as usize;
        if e.tied.is_empty() || e.fade.is_some() || (e.key.w, e.key.h) != (w, h) || e.baked.len() != len || e.last.len() != len {
            return Vec::new();
        }
        let cols = super::shape::blow(&mut e.baked, w, h, crate::display_scale(), &winrust_common::style::panel_cfg(), &e.tied, now());
        GdiFlush();
        let frame = std::slice::from_raw_parts_mut(bits, len);
        TILT.with_borrow_mut(|m| {
            let mut t = m.get_mut(&(hwnd as isize)).filter(|t| t.frame.len() == len);
            for &(a, b) in &cols {
                for y in 0..h {
                    let r = (y * w + a) as usize..(y * w + b) as usize;
                    frame[r.clone()].copy_from_slice(&e.baked[r.clone()]);
                    e.last[r.clone()].copy_from_slice(&e.baked[r.clone()]);
                    if let Some(t) = &mut t {
                        t.frame[r.clone()].copy_from_slice(&e.baked[r]);
                    }
                }
            }
        });
        cols
    })
}
''', "utf-8", newline="\n")
edit(T / "liquid/mod.rs", [("mod strip;\n", "mod strip;\nmod sway;\n"), ("pub(crate) use strip::repaint_strip;\n", "pub(crate) use strip::repaint_strip;\npub(crate) use sway::{SWAY_TIMER, blow, due, keep};\n")])
edit(T / "liquid/fade.rs", [("    pub(super) holes: bool,\n", "    pub(super) holes: bool,\n    /// The islands a thread ties together (none without one): the wind moves its ends.\n    pub(super) tied: Vec<(i32, i32)>,\n")])
edit(T / "liquid/surface.rs", [("&own, p);\n", "&own, p, super::sway::now());\n"), ("            e.holes = parts.is_some();\n", "            e.holes = parts.is_some();\n            e.tied = if own.link { parts.clone().unwrap_or_default() } else { Vec::new() };\n")])
s = (T / "paint/surface.rs").read_text("utf-8")
edit(T / "paint/surface.rs", [("    bits: *mut u32,\n    w: i32,\n    h: i32,\n    dib: bool,\n}\n", "    pub(super) bits: *mut u32,\n    pub(super) w: i32,\n    pub(super) h: i32,\n    dib: bool,\n}\n")])
edit(T / "paint/strip.rs", [("pub(super) unsafe fn repaint(hwnd: HWND, wdc: HDC,", '''/// A frame of the wind in the thread: only the columns it moved are shown again.
pub(crate) unsafe fn sway(hwnd: HWND) {
    if !liquid::due(hwnd) { return; }
    let f = FRAME.get();
    let mut cr: RECT = zeroed();
    GetClientRect(hwnd, &mut cr);
    if f.dc.is_null() || (f.w, f.h) != (cr.right, cr.bottom) { return; }
    let (size, from) = (SIZE { cx: f.w, cy: f.h }, POINT { x: 0, y: 0 });
    let blend = BLENDFUNCTION { BlendOp: AC_SRC_OVER as u8, BlendFlags: 0, SourceConstantAlpha: 255, AlphaFormat: AC_SRC_ALPHA as u8 };
    for (left, right) in liquid::blow(hwnd, f.bits, f.w, f.h) {
        let strip = RECT { left, right, ..cr };
        let info = UPDATELAYEREDWINDOWINFO {
            cbSize: size_of::<UPDATELAYEREDWINDOWINFO>() as u32, psize: &size, hdcSrc: f.dc, pptSrc: &from,
            pblend: &blend, dwFlags: ULW_ALPHA, prcDirty: &strip, ..zeroed()
        };
        UpdateLayeredWindowIndirect(hwnd, &info);
    }
}

pub(super) unsafe fn repaint(hwnd: HWND, wdc: HDC,''')])
edit(T / "paint/bar.rs", [("    SelectObject(dc, of);\n    if BUSY.get() {\n", "    SelectObject(dc, of);\n    liquid::keep(hwnd);\n    if BUSY.get() {\n")])
edit(T / "bar_timer.rs", [("        _ if wp == 41 => mac::width_step(hwnd),\n", "        _ if wp == 41 => mac::width_step(hwnd),\n        _ if wp == liquid::SWAY_TIMER => paint::sway(hwnd),\n")])
edit(T / "mac/anim.rs", [("    seen_apps();\n", "    liquid::keep(hwnd); // the thread's wind comes back after a full-screen app\n    seen_apps();\n")])
edit(T / "mac/mod.rs", [("shape { 0 | 6 | 7 => 12,", "shape { 0 | 6 | 7 | 9 => 12,")])
print("panel ok"); print([l for l in (T / "paint/mod.rs").read_text("utf-8").split("\n") if "strip" in l])

# ---- the app
P = A / "PanelPage.cs"; t = P.read_text("utf-8-sig").replace("\r\n", "\n")
a = t.index("  // the thread outside the islands and a knot in each gap"); b = t.index("  public static BitmapSource Paint(")
t = t[:a] + '''  static double Rest(double o, double side, double wind) { double e = Math.Max(0, Math.Min(1, o / 90)), hold = e * e * (3 - 2 * e), r = .24 * Math.Sin(o * .021) + .13 * Math.Sin(o * .0473 + 1.3); if (wind <= 0) return hold * r; double v = r * .6 + 2 * wind * .7 * (.16 * Math.Sin(o * .017 * side) + .075 * Math.Sin(o * .039 * side + 1.7)); return hold * v / Math.Sqrt(1 + v / .44 * (v / .44)); }
  // the thread outside the islands and a knot in each gap, as liquid/shape.rs draws them (a still moment of the wind)
  static void Thread(byte[] px, int w, int h, double s, Color rim, int[][] parts, int knot1, int knot2, double wind) {
    var c0 = new double[] { rim.R, rim.G, rim.B }; var light = To(c0, new double[] { 255, 255, 255 }, .42); var dark = To(c0, new double[] { 16, 6, 20 }, .84); int first = parts[0][0], last = parts[parts.Length - 1][1];
    for (int x = 0; x < w; x++) { if (x >= first && x < last) continue; double o = (x < first ? first - x - .5 : x + .5 - last) / s, side = x < first ? -1 : 1; Func<double, double> at = q => h / 2.0 + Rest(Math.Max(0, q), side, wind) * h; double yy = at(o), sl = (at(o + .5) - at(o - .5)) / s; for (int y = 0; y < h; y++) { double d = Math.Abs(y + .5 - yy) / Len(1, sl), a = Math.Max(Step(d - 1.05 * s), .36 * Math.Exp(-d / (3.4 * s))); if (a > .01) Blend(px, (y * w + x) * 4, c0, a, true); } }
    double k = Math.Min(s, h / 34.0); for (int g = 0; g + 1 < parts.Length; g++) { double cx = (parts[g][1] + parts[g + 1][0]) / 2.0; var tie = Ties[Math.Max(1, Math.Min(6, g == 0 ? knot1 : knot2)) - 1];
      for (int y = 0; y < h; y++) for (int x = Math.Max(0, parts[g][1] - (int)(2 * s)); x < Math.Min(w, parts[g + 1][0] + (int)(2 * s)); x++) { int i = (y * w + x) * 4; double dx = (x + .5 - cx) / k, dy = (y + .5 - h / 2.0) / k, far = Math.Abs(dx) > 20 ? Math.Abs(dy) - 1.05 : 1e9; foreach (var l in tie) far = Math.Min(far, Near(dx, dy, l[2], false) - l[0][1] / 2);
          double halo = .42 * Math.Exp(-Math.Max(0, far) / 3.6) * Math.Max(0, Math.Min(1, (1 - far / 11) / .4)); if (halo > .004) Blend(px, i, c0, halo, false); if (Math.Abs(dx) > 20.5) Blend(px, i, c0, Step((Math.Abs(dy) - 1.1) * k), px[i + 3] == 255);
          foreach (var l in tie) { double d = Near(dx, dy, l[2], false); if (l[0][0] > 0 && d < l[0][0]) { double e = Step((Near(dx, dy, l[1], true) - l[0][0] / 2) * k); if (e > 0) Blend(px, i, dark, e, false); } double a = Step((d - l[0][1] / 2) * k); if (a > 0) { Blend(px, i, c0, a, false); Blend(px, i, light, Math.Min(a, Step((Near(dx + .3, dy + .6, l[2], false) - l[0][2] / 2) * k)) * .85, false); } } } }
  }
  static double Ridge(double x, uint salt) { int i = (int)Math.Floor(x); double a = Noise(i, salt), b = Noise(i + 1, salt); return (a + (b - a) * (x - i)) * 2 - 1; }
  static double[] Dusk(double x, double y, double h, double s, double[] c1, double[] c2, double[] rim) {
    double v = y / h, k, wh; var blue = To(c1, c2, .8); var violet = To(c2, rim, .42); var c = v < .42 ? To(c1, blue, v / .42) : v < .7 ? To(blue, violet, (v - .42) / .28) : To(violet, rim, Math.Min(1, (v - .7) / .2 * .85)); Motif(2, x, y, h, s, out k, out wh); c = To(c, new double[] { 226, 236, 255 }, k * Math.Max(0, Math.Min(1, 1 - (v - .3) / .24)));
    c = To(c, To(c1, violet, .42), Step(h * (.68 + .08 * Ridge(x / (25 * s), 41)) - y) * .92); return To(c, To(c1, new double[] { 0, 0, 0 }, .3), Step(h * (.83 + .06 * Ridge(x / (19 * s), 43)) - y) * .97);
  }
''' + t[b:]
for x, y in [('c.N("knot1"), c.N("knot2"));', 'c.N("knot1"), c.N("knot2"), c.N("wind") / 100.0);'),
             ("    return (x, y) => RoundBox(x, y, w, h, r, r, r, r);\n", "    if (shape == 9) r = Math.Min(h * .32, w / 2);\n    return (x, y) => RoundBox(x, y, w, h, r, r, r, r);\n"),
             ("          if (motif > 0 && ma > 0) {", "          if (motif == 6) { var q = Dusk(fx, fy, h, s, new double[] { c1.R, c1.G, c1.B }, new double[] { c2.R, c2.G, c2.B }, new double[] { rim.R, rim.G, rim.B }); R += (q[0] - R) * ma; G += (q[1] - G) * ma; B += (q[2] - B) * ma; }\n          else if (motif > 0 && ma > 0) {"),
             ('"Волна", "Язычок" }', '"Волна", "Язычок", "Мягкие углы" }'), ('"Нить", "Дождь" };', '"Нить", "Дождь", "Сумерки" };'),
             ('Tie("Второй узел", "knot2");', 'Tie("Второй узел", "knot2"); Key(left, "Ветер", "wind", 100, n => n == 0 ? "нет" : n + " %");'),
             ("sh == 0 || sh == 6 || sh == 7 ? 12", "sh == 0 || sh == 6 || sh == 7 || sh == 9 ? 12"),
             ('"knot1", "knot2", "gap", "wide" }', '"knot1", "knot2", "wind", "gap", "wide" }')]:
    assert t.count(x) == 1, (t.count(x), x[:90]); t = t.replace(x, y)
P.write_text(t, "utf-8-sig", newline="\r\n")
edit(A / "Win.cs", [('"knot1", "knot2", "border",', '"knot1", "knot2", "wind", "border",')], True)
print("app ok")
