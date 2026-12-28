"""usage: apply_tape.py <WinRust source>  -  the cassette (scene=2, folders=2, shape=10), on top of apply_fate.py"""
import pathlib, shutil, sys

HERE = pathlib.Path(__file__).parent
R = pathlib.Path(sys.argv[1])
T, C, E = R / "plugins/topbar/src", R / "common/src", R / "plugins/rust-explorer/src"
KEEP, M = HERE / "wr/keep4", HERE / "tapemod"
done = {}


def ed(p, *pairs):
    k = KEEP / p.relative_to(R)
    b = done[p] if p in done else (k if k.exists() else p).read_bytes().decode("utf-8")
    crlf = "\r\n" in b; b = b.replace("\r\n", "\n")
    for old, new, *n in pairs:
        want = n[0] if n else 1
        assert b.count(old) == want, f"{p.name}: {b.count(old)} times: {old[:100]!r}"
        b = b.replace(old, new)
    done[p] = b.replace("\n", "\r\n") if crlf else b


new = {C / "scene_tape.rs": "scene_tape.rs", T / "liquid/cassette.rs": "cassette.rs", T / "tape.rs": "tape.rs", T / "thumbs/carousel.rs": "carousel.rs", T / "fly/draw/mac/start_tape.rs": "start_tape.rs"}

# ================================================================== common
ed(C / "scene.rs",
   ("use knots::KNOTS;\n", "use knots::KNOTS;\n#[path = \"scene_tape.rs\"]\npub mod tape;\n"),
   ("    static PICS: RefCell<Vec<Pic>> = const { RefCell::new(Vec::new()) }; // the last used one last\n", "    static PICS: RefCell<Vec<Pic>> = const { RefCell::new(Vec::new()) }; // the last used one last\n    static REELS: RefCell<Vec<Pic>> = const { RefCell::new(Vec::new()) }; // a reel is kept at every turn it shows\n"),
   ("unsafe fn with(key: [u32; 8], make: impl FnOnce() -> (i32, i32, Vec<u32>), f: impl FnOnce(HDC, i32, i32)) {\n    PICS.with_borrow_mut(|v| {", "unsafe fn with(key: [u32; 8], make: impl FnOnce() -> (i32, i32, Vec<u32>), f: impl FnOnce(HDC, i32, i32)) {\n    unsafe { with_in(&PICS, 12, key, make, f) }\n}\n\n/// The same among the pictures of `at`, of which it keeps `most`.\nunsafe fn with_in(at: &'static std::thread::LocalKey<RefCell<Vec<Pic>>>, most: usize, key: [u32; 8], make: impl FnOnce() -> (i32, i32, Vec<u32>), f: impl FnOnce(HDC, i32, i32)) {\n    at.with_borrow_mut(|v| {"),
   ("            if v.len() > 12 {", "            if v.len() > most {"),
   ("    let p = pal();\n    folder_px(n, col(p.dim), col(p.accent))\n", "    if scene_cfg().cases {\n        return tape::case(n);\n    }\n    let p = pal();\n    folder_px(n, col(p.dim), col(p.accent))\n"),
   ("with([3, n as u32, p.dim, p.accent, 0, 0, 0, 0]", "with([3, n as u32, p.dim, p.accent, p.active, scene_cfg().cases as u32, 0, 0]"))
ed(C / "style/panel.rs",
   ("7 wavy top, 8 a tab grown out of the screen's edge, 9 softly rounded whatever the roundness setting.", "7 wavy top, 8 a tab grown out of the screen's edge, 9 softly rounded whatever the roundness setting, 10 a cassette as\n    /// wide as the screen."),
   ("pub const SHAPES: u8 = 10;", "pub const SHAPES: u8 = 11;"),
   ("/// What the other windows take from the same file: `scene=1` evening in headers and footers, `folders=1` folders in outline.", "/// What the other windows take from the same file: `scene=1` evening in headers and footers, `scene=2` they are cassettes;\n/// `folders=1` folders in outline, `folders=2` as cassettes in their box."),
   ("    pub dusk: bool,\n    pub folders: bool,\n}", "    pub dusk: bool,\n    pub tape: bool,\n    /// Folders are drawn here, not by Windows; as cassettes with `cases`.\n    pub folders: bool,\n    pub cases: bool,\n}"),
   ("SceneCfg { dusk: false, folders: false };", "SceneCfg { dusk: false, tape: false, folders: false, cases: false };"),
   ("    let on = |key: &str| text.lines().any(|l| l.split_once('=').is_some_and(|(k, v)| k.trim() == key && v.trim() == \"1\"));\n    SceneCfg { dusk: on(\"scene\"), folders: on(\"folders\") }", "    let is = |key: &str, want: &str| text.lines().any(|l| l.split_once('=').is_some_and(|(k, v)| k.trim() == key && v.trim() == want));\n    let cases = is(\"folders\", \"2\");\n    SceneCfg { dusk: is(\"scene\", \"1\"), tape: is(\"scene\", \"2\"), folders: is(\"folders\", \"1\") || cases, cases }"),
   ("nscene=0\\nfolders=2\"), SceneCfg::default());", "nscene=0\\nfolders=3\"), SceneCfg::default());"),
   ("parse_panel(\"shape=10\").shape", "parse_panel(\"shape=11\").shape"),
   ("SceneCfg { dusk: true, folders: true });", "SceneCfg { dusk: true, folders: true, ..SceneCfg::default() });\n        assert_eq!(parse_scene(\"scene=2\\nfolders=2\"), SceneCfg { dusk: false, tape: true, folders: true, cases: true });"))
ed(C / "style/palette.rs", ("pub fn pal() -> &'static Pal {\n", "pub fn pal() -> &'static Pal {\n    if crate::scene::tape::on_paper() { return &crate::scene::tape::PAPER; }\n"))
ed(C / "style/glass.rs", ("pub fn mac_light() -> bool {\n", "pub fn mac_light() -> bool {\n    if crate::scene::tape::on_paper() { return true; }\n"))

p = next(p for p in (C / "style").glob("*.rs") if "pub fn data_dir()" in p.read_text("utf-8"))
ed(p, ("pub fn data_dir() -> Option<PathBuf> {\n", "pub fn data_dir() -> Option<PathBuf> {\n    if let Some(d) = std::env::var_os(\"WINRUST_DATA\") { return Some(PathBuf::from(d)); } // to look at settings that are not in use\n"))

# ================================================================== the dock
ed(T / "main.rs", ("mod fate; //", "mod tape; // the bar's windows as cassettes (scene=2), and the halo\nmod fate; //"))
ed(T / "liquid/mod.rs", ("mod capture;\n", "mod capture;\nmod cassette;\n"), ("pub(crate) use capture::{", "pub(crate) use cassette::{BANDS, LOW, REEL_X, TOP, play};\npub(crate) use capture::{"))
ed(T / "liquid/shape.rs",
   ("type P = (f32, f32);", "pub(super) type P = (f32, f32);"), ("\nfn round_box(", "\npub(super) fn round_box("), ("\nfn polygon(", "\npub(super) fn polygon("), ("\nfn step(d: f32)", "\npub(super) fn step(d: f32)"), ("\nfn blend(p: u32", "\npub(super) fn blend(p: u32"),
   ("    let (c1, c2) = cfg.colors();\n    let (c1, c2, rim) = (rgb(c1), rgb(c2), rgb(cfg.rim()));\n    let (hf, wf)", "    if cfg.shape == 10 {\n        return super::cassette::body(px, w, h, s, parts, t, 0..w);\n    }\n    let (c1, c2) = cfg.colors();\n    let (c1, c2, rim) = (rgb(c1), rgb(c2), rgb(cfg.rim()));\n    let (hf, wf)"),
   ("            for shape in 0..SHAPES {\n                for motif", "            for shape in 0..SHAPES - 1 { // the cassette has tests of its own\n                for motif"),
   ("        for shape in 0..SHAPES {\n            assert!(solid(shape, 0, 0)", "        for shape in 0..SHAPES - 1 {\n            assert!(solid(shape, 0, 0)"))
ed(T / "liquid/sway.rs",
   ("    c.link && c.wind > 0 && crate::mac_dock()", "    (c.link && c.wind > 0 || c.shape == 10 && super::cassette::playing()) && crate::mac_dock()"),
   ("        let cols = super::shape::blow(&mut e.baked, w, h, crate::display_scale(), &winrust_common::style::panel_cfg(), &e.tied, now());\n", "        let (cfg, s) = (winrust_common::style::panel_cfg(), crate::display_scale());\n        let cols = if cfg.shape == 10 { super::cassette::spin(&mut e.baked, w, h, s, &e.tied, now()) } else { super::shape::blow(&mut e.baked, w, h, s, &cfg, &e.tied, now()) };\n"))
ed(T / "liquid/surface.rs", ("e.tied = if own.link {", "e.tied = if own.link || own.shape == 10 {"))
ed(T / "mac/mod.rs",
   ("    i18n::style::dock_sizes(g.icon, g.dock, (22 + size_step()) as f32 + 16.0 * i18n::style::icon_size() as f32 / 100.0)\n", "    let (icon, dock) = i18n::style::dock_sizes(g.icon, g.dock, (22 + size_step()) as f32 + 16.0 * i18n::style::icon_size() as f32 / 100.0);\n    if cassette() { (icon.min(32.0), 62.0) } else { (icon, dock) } // the label needs its height\n"),
   ("pub(crate) fn side() -> (f32, f32) {\n    i18n::style::dock_side(sizes().1)\n", "pub(crate) fn side() -> (f32, f32) {\n    i18n::style::dock_side(if cassette() { 50.0 } else { sizes().1 })\n"),
   ("/// The size of the side text and of the side symbols", "/// The dock is one cassette, as wide as the screen.\npub(crate) fn cassette() -> bool { i18n::style::panel_cfg().shape == 10 }\n\n/// The cassette's window, where the reels are and what plays: in the middle, or as near to it as the apps let it.\npub(crate) unsafe fn tape_window(w: i32) -> Option<(i32, i32)> {\n    if !cassette() || !crate::mac_dock() { return None; }\n    let (l, n) = (layout(w), primary_n() as i32);\n    let left = if n > 1 { apps_x0() + (n - 1) * l.bw } else { apps_x0() } + sc(20);\n    let right = l.apps.0 - sc(20);\n    let want = sc(340).min(right - left);\n    if want < sc(180) { return None; }\n    let x = ((w - want) / 2).clamp(left, right - want);\n    Some((x, x + want))\n}\n\n/// The size of the side text and of the side symbols"),
   ("{ 0 | 6 | 7 | 9 => 12, 8 => 22, _ => 18 }", "{ 0 | 6 | 7 | 9 => 12, 8 => 22, 10 => 33, _ => 18 }"),
   ("    if !i18n::style::panel_cfg().islands() || !crate::mac_dock() {\n        return vec![(0, w)];\n", "    if cassette() {\n        return [(0, w)].into_iter().chain(tape_window(w)).collect(); // the second one is no island but its window\n    }\n    if !i18n::style::panel_cfg().islands() || !crate::mac_dock() {\n        return vec![(0, w)];\n"),
   ("    if i18n::style::panel_cfg().wide { return room", "    if cassette() { return room; }\n    if i18n::style::panel_cfg().wide { return room"))
ed(T / "mac/anim.rs", ("    liquid::keep(hwnd); // the thread's wind", "    if cassette() { crate::tape::listen(hwnd); }\n    liquid::keep(hwnd); // the thread's wind"))
ed(T / "mac/shapes.rs", ("|| crate::fate::on() { pal().line }", "|| crate::tape::dressed() { pal().line }"))
ed(T / "mac/draw.rs",
   ("    let h = cr.bottom;\n    winrust_common::dwrite::begin_text_frame(dc, cr.right, h);", "    let h = cr.bottom;\n    let taped = cassette();\n    let _paper = taped.then(winrust_common::scene::tape::paper); // everything stands on the label\n    winrust_common::dwrite::begin_text_frame(dc, cr.right, h);"),
   ("        RECT { left: x + m, top: sc(3), right: x + w - m, bottom: h - sc(3) }\n", "        if taped { return RECT { left: x + m, top: sc(14), right: x + w - m, bottom: h - sc(11) }; }\n        RECT { left: x + m, top: sc(3), right: x + w - m, bottom: h - sc(3) }\n"),
   ("    if start_w > 0 {\n        wash(", "    if start_w > 0 && taped {\n        // a key of the deck, pressed while Start is open\n        let r = RECT { left: l.start_x, top: sc(15), right: l.start_x + start_w - sc(6), bottom: h - sc(12) };\n        let _night = winrust_common::scene::tape::off();\n        let down = fly::is_open(fly::Kind::Start);\n        let dy = crate::tape::key(dc, r, down, hot == 0);\n        start_mark(dc, (r.left + r.right) as f32 / 2.0, ((r.top + r.bottom) / 2 + dy) as f32, sc(15) as f32, if down { winrust_common::scene::tape::INK } else { pal().text }, 0.95);\n    } else if start_w > 0 {\n        wash("),
   ("                let (c, a) = if att { (pal().accent, 1.0) }", "                if taped {\n                    let w = if act { sc(20) } else if min { sc(6) } else { sc(12) } as f32;\n                    fill_round(dc, cx - w / 2.0, (h - sc(14)) as f32, w, sc(3) as f32 * 0.9, 1.0, pal().accent, if act || att { 1.0 } else { 0.55 });\n                    continue;\n                }\n                let (c, a) = if att { (pal().accent, 1.0) }"),
   ("    drop(_a);\n    let _r = liquid::Span::new(\"    right\");", "    drop(_a);\n    if let Some((a, b)) = tape_window(cr.right) { crate::tape::paint_song(dc, a, b, h, f_small, hv(TAPE, hot == TAPE)); }\n    let _r = liquid::Span::new(\"    right\");"),
   ("    let (top, bot) = (sc(6), h - sc(6));", "    let (top, bot) = if taped { (sc(13), h - sc(10)) } else { (sc(6), h - sc(6)) };\n    let mid = if taped { (top + bot) / 2 } else { mid };"))
ed(T / "bar_state.rs", ("pub(crate) const BELL: i32 = -30;", "pub(crate) const TAPE: i32 = -32; // the window of the dock that is a cassette: a click plays or pauses\npub(crate) const BELL: i32 = -30;"))
ed(T / "buttons/layout.rs", ("        if x < l.apps.0 {\n            return NONE; // a divider's air", "        if unsafe { mac::tape_window(r.right) }.is_some_and(|(a, b)| x >= a && x < b) {\n            return TAPE;\n        }\n        if x < l.apps.0 {\n            return NONE; // a divider's air"))
ed(T / "bar_click.rs", ("        CLOCK | BELL if left =>", "        TAPE if left => {\n            quick::media(1);\n            InvalidateRect(BAR.load(Relaxed) as HWND, null(), 0);\n        }\n        TAPE => {}\n        CLOCK | BELL if left =>"))
ed(T / "layout_state.rs", ("        BELL => mac::bell_x(l) + mac::bell_w() / 2,\n", "        BELL => mac::bell_x(l) + mac::bell_w() / 2,\n        TAPE => mac::tape_window(bar_x_w().1).map_or(0, |(a, b)| (a + b) / 2),\n"))
ed(T / "status/mod.rs", ("POW_H, BELL, DEV_I,", "POW_H, BELL, TAPE, DEV_I,"))

# ================================================================== the windows over it
ed(T / "fly/draw.rs",
   ("        if crate::fate::on() { crate::fate::tint(dc, cr); }\n", "        if crate::fate::on() { crate::fate::tint(dc, cr); }\n        if crate::tape::on() { crate::tape::ground(dc, cr, glass_radius(k), on_paper(k)); }\n"),
   ("    let _pc = crate::liquid::Span::new(\"  p-content\");\n", "    let _pc = crate::liquid::Span::new(\"  p-content\");\n    let _paper = (glass && on_paper(k)).then(winrust_common::scene::tape::paper);\n"),
   ("/// Corner radius of a panel of glass: menus are tighter, like a Mac's.\nfn glass_radius(k: Kind) -> i32 {\n    match k {\n", "/// With the cassette, menus and the calendar are written on paper.\nfn on_paper(k: Kind) -> bool { crate::tape::on() && matches!(k, Kind::Menu | Kind::Cal) }\n\n/// Corner radius of a panel of glass: menus are tighter, like a Mac's.\nfn glass_radius(k: Kind) -> i32 {\n    match k {\n        _ if crate::tape::on() => sc(if k == Kind::Menu { 7 } else { 12 }),\n"),
   ("    if crate::fate::on() {\n        crate::fate::slider(", "    if crate::tape::on() {\n        crate::tape::slider(dc, l as f32, rr as f32, l as f32 + (rr - l) as f32 * frac.clamp(0.0, 1.0), m as f32, crate::display_scale());\n        return;\n    }\n    if crate::fate::on() {\n        crate::fate::slider("))
# ---- Start
ed(T / "fly/start/layout.rs",
   ("crate::start_mac() && crate::fate::on() }", "crate::start_mac() && crate::tape::dressed() }"),
   ("crate::mac() && !crate::fate::on() { 500 }", "crate::mac() && !crate::tape::dressed() { 500 }"))
ed(T / "fly/draw/mac/mod.rs", ("mod start_tied; //", "mod start_tape; // the same as a cassette\nmod start_tied; //"))
ed(T / "fly/draw/mac/start.rs",
   ("        super::start_tied::head(dc, w, &q, key, f_gs);\n", "        if crate::tape::on() { super::start_tape::head(dc, w, &q, key, f_gs) } else { super::start_tied::head(dc, w, &q, key, f_gs) }\n"),
   ("        super::start_tied::side(dc, w, h, &rs, hot, [f_txt, f_small]);\n", "        if crate::tape::on() { super::start_tape::side(dc, w, h, &rs, hot, [f_txt, f_small, f_semi]) } else { super::start_tied::side(dc, w, h, &rs, hot, [f_txt, f_small]) }\n"),
   # menus on paper
   ("    let tied = crate::fate::on();\n    MITEMS.with_borrow(|items| {\n        let checks", "    let (tied, paper) = (crate::fate::on(), crate::tape::on());\n    MITEMS.with_borrow(|items| {\n        let checks"),
   ("            } else if lit {\n                fill(dc, rc, if it.danger { BAD } else { pal().accent }, sc(10));\n", "            } else if lit && paper {\n                // the red stripe of the label, with the sign to play\n                let r = RECT { left: sc(1), right: sc(mw() - 1), top: rc.top - sc(1), bottom: rc.bottom + sc(1) };\n                fill(dc, r, pal().accent, 0);\n                if !it.on { crate::tape::play_mark(dc, sc(6), (rc.top + rc.bottom) / 2, winrust_common::scene::tape::CREAM); }\n            } else if lit {\n                fill(dc, rc, if it.danger { BAD } else { pal().accent }, sc(10));\n"),
   ("            let lit = hot(*a) || hot(Act::MenuClose(i));\n            if lit && tied {", "            if paper && !it.sep && i > 0 {\n                fill(dc, RECT { left: rc.left + sc(2), top: rc.top - sc(1), right: rc.right - sc(2), bottom: rc.top - sc(1) + sc(1).max(1) }, pal().line, 0);\n            }\n            let lit = hot(*a) || hot(Act::MenuClose(i));\n            if lit && tied {"))
ed(T / "fly/draw/mac/start_tied.rs",
   ("        if picked && i == sel {\n            fate::frame(", "        if picked && i == sel && crate::tape::on() {\n            crate::mac::fill_round(dc, cell.left as f32, cell.top as f32, (cell.right - cell.left) as f32, (cell.bottom - cell.top) as f32, sc(6) as f32, winrust_common::scene::tape::CREAM, 0.16);\n            fill(dc, RECT { top: cell.bottom - sc(3), ..cell }, winrust_common::scene::tape::RED, 0);\n        } else if picked && i == sel {\n            fate::frame("),
   ("unsafe fn app_icon(", "pub(super) unsafe fn app_icon("))
# ---- quick settings
q = T / "fly/draw/mac/quick.rs"
ed(q,
   ("    let badge = |rc: RECT, on: bool, over: bool| {\n        if tied {", "    let deck = crate::tape::on();\n    let badge = |rc: RECT, on: bool, over: bool| {\n        if deck {\n            return; // the whole key is painted under it\n        }\n        if tied {"),
   ("        let ink = if on && !tied {", "        let ink = if deck && on { winrust_common::scene::tape::INK } else if on && !tied {"),
   ("let faint = mix(ink, if tied {", "let faint = mix(ink, if deck { if on { winrust_common::scene::tape::CREAM } else { pal().active } } else if tied {"),
   ("            let full = r(tl, tt, tl + tw, tt + th);\n            wash(", "            let full = r(tl, tt, tl + tw, tt + th);\n            let dy = if deck { crate::tape::key(dc, full, on, over || up) } else { 0 };\n            let (name, state) = if deck && on { (winrust_common::scene::tape::INK, winrust_common::scene::tape::PAPER.dim) } else { (pal().text, pal().dim) };\n            let r = |l: i32, t: i32, rr: i32, b: i32| { let q = r(l, t, rr, b); RECT { top: q.top + dy, bottom: q.bottom + dy, ..q } };\n            if !deck { wash("),
   ("else if tied { 0.0 } else { 0.09 }, sc(20));\n", "else if tied { 0.0 } else { 0.09 }, sc(20)); }\n"),
   ("text(dc, label.as_str(), r(tl + 54, tt, right, tt + th), pal().text, DT_LEFT);", "text(dc, label.as_str(), r(tl + 54, tt, right, tt + th), name, DT_LEFT);"),
   ("text(dc, label.as_str(), r(tl + 54, tt + 12, right, tt + 30), pal().text, DT_LEFT);", "text(dc, label.as_str(), r(tl + 54, tt + 12, right, tt + 30), name, DT_LEFT);"),
   ("text(dc, sub, r(tl + 54, tt + 30, right, tt + 47), pal().dim, DT_LEFT);", "text(dc, sub, r(tl + 54, tt + 30, right, tt + 47), state, DT_LEFT);"),
   ("\"\\u{E76C}\", mr, if hot(ma) { pal().text } else { pal().dim }, DT_CENTER);", "\"\\u{E76C}\", RECT { top: mr.top + dy, bottom: mr.bottom + dy, ..mr }, if hot(ma) { name } else { state }, DT_CENTER);"),
   ("            badge(b, on, over);\n            icon(b);\n", "            let dy = if deck { crate::tape::key(dc, RECT { left: b.left - sc(8), right: b.right + sc(8), ..b }, on, over) } else { 0 };\n            badge(b, on, over);\n            icon(RECT { top: b.top + dy, bottom: b.bottom + dy, ..b });\n"),
   ("            let (x, mid) = (c.left as f32, ((c.top + c.bottom) / 2) as f32);\n            crate::fate::slider(", "            let (x, mid) = (c.left as f32, ((c.top + c.bottom) / 2) as f32);\n            if deck {\n                let (a, b) = (x + kd / 2.0, c.right as f32 - kd / 2.0);\n                return crate::tape::slider(dc, a, b, a + (b - a) * frac.clamp(0.0, 1.0), mid, crate::display_scale());\n            }\n            crate::fate::slider("),
   ("        if tied {\n            let (x, mid)", "        if tied || deck {\n            let (x, mid)"))
# ---- the calendar
ed(T / "fly/cal_clock.rs", ("crate::fate::on() && !CAL_MINI.get() }", "crate::tape::dressed() && !CAL_MINI.get() }"))
ed(T / "fly/draw/pages/cal.rs",
   ("        if let Some(label) = day_distance((n.0, n.1, n.2), picked) {", "        if let Some(label) = day_distance((n.0, n.1, n.2), picked).filter(|_| !taped) {"),
   ("        let n = crate::rem::now();\n        let picked = pick_day();\n", "        let n = crate::rem::now();\n        let picked = pick_day();\n        let taped = crate::tape::on();\n        if taped {\n            // the stripes of the label under the month, and a line under each week\n            winrust_common::scene::tape::stripes(dc, RECT { left: sc(1), right: sc(w - 1), ..rm(0, cy + 45, 0, cy + 52) });\n            let (first, dim) = cal_grid(y, m);\n            for row in 0..(first + dim - 1) / 7 {\n                fill(dc, rm(20, cy + 121 + 40 * row, CAL_W - 20, cy + 122 + 40 * row), pal().line, 0);\n            }\n        }\n"),
   ("            if today {\n                fill(dc, cell, pal().accent, round);", "            if today && taped {\n                crate::tape::ringed(dc, cell);\n            } else if today {\n                fill(dc, cell, pal().accent, round);"),
   ("let ink = if today { pal().bg }", "let ink = if today && !taped { pal().bg }"),
   ("            } else {\n                text(dc, &d.to_string(), cell, ink, DT_CENTER);\n            }\n", "            } else {\n                if today && taped { SelectObject(dc, f_semi); }\n                text(dc, &d.to_string(), cell, ink, DT_CENTER);\n                SelectObject(dc, f_txt);\n            }\n"),
   ("if today { pal().bg } else { pal().accent }, 2 * dot);", "if today && !taped { pal().bg } else { pal().accent }, 2 * dot);"),
   ("        if cal_tied() {\n            let (y, s) = (cy + CAL_H, crate::display_scale());\n", "        if cal_tied() && taped {\n            // the shell under the paper: how much of the year is on tape, or how far the picked day is\n            let _night = winrust_common::scene::tape::off();\n            let band = RECT { left: sc(1), right: sc(w - 1), ..r(0, cy + CAL_H - 8, w, cy + CAL_H + CAL_TIE - 4) };\n            fill(dc, band, pal().bg, 0);\n            let done = crate::tape::year_done((n.0, n.1, n.2));\n            winrust_common::scene::tape::reels(dc, RECT { left: sc(16), right: sc(w - 16), ..band }, sc(7) as f32, sc(8) as f32, done as f32 / 100.0, crate::display_scale());\n            SelectObject(dc, f_semi);\n            let said = if (picked.0, picked.1) == (y, m) { day_distance((n.0, n.1, n.2), picked) } else { None };\n            text(dc, &said.unwrap_or_else(|| crate::tape::year_text(done)), RECT { left: sc(54), right: sc(w - 54), top: band.top - sc(4), bottom: band.bottom - sc(8) }, pal().text, DT_CENTER);\n        } else if cal_tied() {\n            let (y, s) = (cy + CAL_H, crate::display_scale());\n"))
# ---- volume
v = T / "popups/vol_osd.rs"
ed(v,
   ("    if !crate::fate::on() {\n        paint_wave(", "    if !crate::tape::dressed() {\n        paint_wave("),
   ("if crate::fate::on() { 300 } else { OSD_W } }", "if crate::tape::dressed() { 300 } else { OSD_W } }"),
   ("    let tied = crate::fate::on();\n    if tied {", "    let (tied, deck) = (crate::fate::on(), crate::tape::on());\n    if deck {\n        let t = layout.track;\n        crate::tape::meter(dc, RECT { left: t.left - sc(4), right: t.right + sc(4), top: sc(2), bottom: h - sc(2) }, if muted { 0 } else { level });\n    } else if tied {"),
   ("    if fw > 0 && !tied {", "    if fw > 0 && !tied && !deck {"),
   ("if crate::fate::on() { r.bottom / 2 } else { sc(16) }", "if crate::fate::on() { r.bottom / 2 } else if crate::tape::on() { sc(10) } else { sc(16) }"),
   ("        if crate::fate::on() { crate::fate::tint(dc, r); }\n", "        if crate::fate::on() { crate::fate::tint(dc, r); }\n        if crate::tape::on() { crate::tape::ground(dc, r, sc(10), true); }\n        let _paper = crate::tape::on().then(winrust_common::scene::tape::paper);\n"))
# ---- notifications
ed(T / "bar_proc.rs", ("let shown = if fate::on() {", "let shown = if tape::dressed() {"))
ed(T / "popups/note_card.rs",
   ("    fate::tint(dc, r);\n    fate::frame(dc, r, sc(14) as f32, s, true);\n", "    fate::tint(dc, r);\n    let halo = crate::tape::on();\n    if halo {\n        crate::tape::cut_card(dc, r);\n        crate::tape::halo(dc, (r.right - sc(25)) as f32, sc(21) as f32, sc(17) as f32, mix(pal().accent, rgb(255, 255, 255), 0.4));\n    } else {\n        fate::frame(dc, r, sc(14) as f32, s, true);\n    }\n"),
   ("    fate::cord(dc, &[((kx", "    if !halo { fate::cord(dc, &[((kx"),
   ("    scene::knot(dc, kx, ky, 4, s);\n", "    scene::knot(dc, kx, ky, 4, s); }\n"))
ed(T / "popups/tip_wnd.rs", ("            note_card::paint(dc, r);\n", "            note_card::paint(dc, r);\n            if crate::tape::on() { liquid::cut_corners(sc(crate::tape::CUT) as f32); }\n"))
ed(T / "liquid/surface.rs",
   ("        e.shown = true;\n    });\n}\n\n/// Shows the frame painted", "        e.shown = true;\n    });\n    let c = CUT.replace(0.0);\n    if c > 0.0 {\n        // two corners cut off, the upper left and the lower right one\n        for y in 0..h {\n            for x in 0..w {\n                let near = (x + y).min(w - 1 - x + h - 1 - y) as f32 + 1.0;\n                if near >= c + 1.0 { continue; }\n                let k = ((near - c) * 0.707 + 0.5).clamp(0.0, 1.0);\n                let p = &mut frame[(y * w + x) as usize];\n                *p = (0..4).fold(0, |v, i| v | (((*p >> (8 * i) & 255) as f32 * k) as u32) << (8 * i));\n            }\n        }\n    }\n}\nthread_local! {\n    static CUT: std::cell::Cell<f32> = const { std::cell::Cell::new(0.0) };\n}\n/// The next frame shown loses its upper left and lower right corner, `c` px along each side.\npub(crate) fn cut_corners(c: f32) { CUT.set(c); }\n\n/// Shows the frame painted"))
ed(T / "liquid/mod.rs", ("pub(crate) use surface::{base, finish, present};", "pub(crate) use surface::{base, cut_corners, finish, present};"))

# ================================================================== Alt+Tab
ed(T / "thumbs/mod.rs", ("pub(crate) mod hung;", "pub(crate) mod carousel; // Alt+Tab with the halo\npub(crate) mod hung;"))
ed(T / "thumbs/icons.rs", ("unsafe fn register_card(host: HWND, w: HWND, r: &RECT) -> Option<Thumbnail> {\n", "unsafe fn register_card(host: HWND, w: HWND, r: &RECT) -> Option<Thumbnail> {\n    if host == SWWND.get() && crate::tape::on() { return None; } // photographs instead (carousel.rs)\n"))
ed(T / "switcher.rs",
   ("if fate::on() { swing(sw, false); }", "if tape::dressed() { swing(sw, false); }"),
   ("    if fate::on() {\n        let (w, h, cards) = thumbs::hung::lay(", "    if tape::on() {\n        SW_CARDS.with_borrow_mut(|(_, ids)| thumbs::unregister(sw, ids));\n        SetWindowRgn(sw, null_mut(), 1);\n        let (w, h, cards) = thumbs::carousel::open(sw, &wins, SW.with_borrow(|(_, i)| *i), scr, sch);\n        SetWindowPos(sw, HWND_TOPMOST, mon.left, mon.top + (sch - h) / 2, w, h, SWP_NOACTIVATE | SWP_SHOWWINDOW);\n        SW_CARDS.set((cards, wins.iter().map(|_| None).collect()));\n        switcher_hover::reset(sw, None);\n        load::start(sw);\n        return;\n    }\n    if fate::on() {\n        let (w, h, cards) = thumbs::hung::lay("),
   ("pub(super) unsafe fn swing(sw: HWND, by_pointer: bool) {\n", "pub(super) unsafe fn swing(sw: HWND, by_pointer: bool) {\n    if tape::on() {\n        let cards = thumbs::carousel::go(SW.with_borrow(|(_, i)| *i));\n        SW_CARDS.with_borrow_mut(|(r, _)| *r = cards);\n        SW_HOVER.set(None);\n        SW_PT.set(Some(cursor()));\n        switcher_hover::reset(sw, None);\n        InvalidateRect(sw, null(), 0);\n        UpdateWindow(sw);\n        return;\n    }\n"),
   ("    let at = || SW_CARDS.with_borrow(|(r, _)| thumbs::card_at(r, x, y));\n    let close_at", "    let at = || SW_CARDS.with_borrow(|(r, _)| {\n        if !tape::on() { return thumbs::card_at(r, x, y); }\n        // the × of the chosen one stands under it, beside its name\n        let sel = SW.with_borrow(|(_, i)| *i);\n        let on_x = r.get(sel).map(thumbs::carousel::close_rect).is_some_and(|c| x >= c.left && x < c.right && y >= c.top && y < c.bottom);\n        if on_x { Some(sel) } else { thumbs::carousel::card_at(r, x, y) }\n    });\n    let close_at"),
   ("        let c = if fate::on() { thumbs::hung::close_rect(&r[k]) }", "        let c = if tape::on() { thumbs::carousel::close_rect(&r[k]) } else if fate::on() { thumbs::hung::close_rect(&r[k]) }"),
   ("    let close_shown = |k| SW_HOVER.get() == Some(k) ||", "    let close_shown = |k| SW_HOVER.get() == Some(k) && !tape::on() ||"),
   ("        WM_PAINT if fate::on() =>", "        WM_PAINT if tape::on() => SW.with_borrow(|(v, _)| thumbs::carousel::paint(hwnd, v)),\n        thumbs::carousel::PHOTO => thumbs::carousel::take(hwnd, lp),\n        WM_TIMER if wp == thumbs::carousel::STEP_TIMER => { InvalidateRect(hwnd, null(), 0); }\n        WM_PAINT if fate::on() =>"),
   ("switcher_hover::moved(hwnd, hit, opt(Opt::NoAltHover) == 0);", "switcher_hover::moved(hwnd, hit, opt(Opt::NoAltHover) == 0 && !tape::on()); // the row would run away from the pointer"),
   ("            if old_hover != hit {\n                SW_ON_X.set(on_x);\n", "            if tape::on() {\n                if SW_ON_X.replace(on_x) != on_x { InvalidateRect(hwnd, null(), 0); }\n            } else if old_hover != hit {\n                SW_ON_X.set(on_x);\n"),
   ("            let Some(k) = at() else { return 0 };\n", "            let Some(k) = at() else {\n                if tape::on() {\n                    // beside the cards is the desktop, as far as the user can see: a click there closes the switcher\n                    SWITCHING.store(false, Relaxed);\n                    alt_done(true);\n                }\n                return 0;\n            };\n"),
   ("    load::stop();\n", "    load::stop();\n    thumbs::carousel::close();\n"))
ed(T / "main_tests.rs", ("        unsafe {\n            let original = GetThreadDesktop(GetCurrentThreadId());\n            let desk_name = wide(&format!(\"WinRustCloseTest-{}\"", "        if tape::on() { return; } // there the pointer never picks a card, and only the chosen one has a close box\n        unsafe {\n            let original = GetThreadDesktop(GetCurrentThreadId());\n            let desk_name = wide(&format!(\"WinRustCloseTest-{}\""), ("if fate::on() { thumbs::hung::close_rect(&cards[0]) }", "if tape::on() { thumbs::carousel::close_rect(&cards[0]) } else if fate::on() { thumbs::hung::close_rect(&cards[0]) }"))

# ================================================================== the explorer
P = "winrust_common::scene::tape"
ed(E / "ui/paint.rs",
   ("    BUSY.set(false);\n    fill_rect_solid(dc, &cr, pal().bg);\n    let scene = winrust_common::scene::on();\n    if scene {", f"    BUSY.set(false);\n    let tape = {P}::on();\n    let _paper = tape.then({P}::paper); // the header is the cassette's label\n    fill_rect_solid(dc, &cr, pal().bg);\n    let scene = winrust_common::scene::on();\n    if tape {{\n        {P}::stripes(dc, rc(0, cr.bottom - sc(7), cr.right, cr.bottom));\n    }} else if scene {{"),
   ("        let base = mix(mix(mix(pal().bg, pal().hover, th), pal().active, ta), pal().accent, 0.35 * p);\n        let (picked", f"        let base = mix(mix(mix(pal().bg, pal().hover, th), pal().active, ta), pal().accent, 0.35 * p);\n        // on the label the open tab is dark, the others wait on darker paper\n        let base = if tape {{ mix(mix(pal().active, pal().hover, th), {P}::night().bg, ta) }} else {{ base }};\n        let ink = if tape {{ mix(pal().text, {P}::CREAM, ta) }} else {{ mix(pal().dim, pal().text, ta.max(th)) }};\n        let (picked"),
   ("30 } else { 10 }), t.bottom), mix(pal().dim, pal().text, ta.max(th)), DT_LEFT);", "30 } else { 10 }), t.bottom), ink, DT_LEFT);"),
   ("text(dc, \"\\u{E711}\", c, mix(pal().dim, pal().text, if hot == CLOSE + i as i32 { 1.0 } else { 0.4 }), DT_CENTER);", "text(dc, \"\\u{E711}\", c, if tape { ink } else { mix(pal().dim, pal().text, if hot == CLOSE + i as i32 { 1.0 } else { 0.4 }) }, DT_CENTER);"),
   ("            glow(dc, CLOSE + i as i32, c, mix(pal().bg, pal().active, ta), pal().hover,", "            glow(dc, CLOSE + i as i32, c, if tape { base } else { mix(pal().bg, pal().active, ta) }, if tape { mix(base, pal().accent, 0.5) } else { pal().hover },"),
   ("    fill(dc, rc(0, cr.bottom - 1, cr.right, cr.bottom), if scene { pal().accent } else { pal().line }, 0); // hairline", "    if !tape { fill(dc, rc(0, cr.bottom - 1, cr.right, cr.bottom), if scene { pal().accent } else { pal().line }, 0); } // hairline"))
ed(E / "ui/status.rs",
   ("    let ink = if scene { pal().text } else { pal().dim };\n", f"    let ink = if scene {{ pal().text }} else {{ pal().dim }};\n    if {P}::on() && cr.right > sc(620) {{\n        // two reels between the counts and the order: how full the disk is\n        let dir = ST.with(|c| c.try_borrow().ok().map(|s| s.dir.clone())).unwrap_or_default();\n        if let Some((name, full)) = disk_full(&dir) {{\n            let f = font(12, 400, ui_face()) as HFONT;\n            let old = SelectObject(dc, f);\n            SetBkMode(dc, TRANSPARENT as i32);\n            let at = rc(cr.right - sc(250), strip.top, cr.right - sc(150), strip.bottom);\n            {P}::reels(dc, at, sc(4) as f32, sc(4) as f32, 1.0 - full, sc(100) as f32 / 100.0);\n            text(dc, &if matches!(winrust_common::lang!(), winrust_common::Lang::Ru) {{ format!(\"Занято на {{name}}\") }} else {{ format!(\"{{name}} used\") }}, rc(at.left - sc(160), strip.top, at.left - sc(6), strip.bottom), pal().dim, DT_RIGHT);\n            SelectObject(dc, old);\n            DeleteObject(f);\n        }}\n    }}\n"),
   ("/// Item / selection counts and the sort order, along the bottom edge.\n", "/// The fixed disk `dir` is on, by its letter, and how much of it is taken (0..1). Asked for once every few seconds.\nfn disk_full(dir: &Path) -> Option<(String, f32)> {\n    use windows_sys::Win32::Storage::FileSystem::{GetDiskFreeSpaceExW, GetDriveTypeW};\n    thread_local! { static LAST: std::cell::RefCell<Option<(String, std::time::Instant, f32)>> = const { std::cell::RefCell::new(None) }; }\n    let s = dir.to_string_lossy();\n    let b = s.as_bytes();\n    if b.len() < 2 || b[1] != b':' || !b[0].is_ascii_alphabetic() { return None; }\n    let name = (b[0] as char).to_ascii_uppercase().to_string();\n    if let Some(k) = LAST.with_borrow(|l| l.as_ref().filter(|l| l.0 == name && l.1.elapsed().as_secs() < 5).map(|l| l.2)) { return Some((name, k)); }\n    let root = w(&format!(\"{name}:\\\\\"));\n    let (mut free, mut total) = (0u64, 0u64);\n    let ok = unsafe { GetDriveTypeW(root.as_ptr()) == 3 && GetDiskFreeSpaceExW(root.as_ptr(), &mut free, &mut total, ptr::null_mut()) != 0 };\n    if !ok || total == 0 { return None; }\n    let k = 1.0 - free as f32 / total as f32;\n    LAST.set(Some((name.clone(), std::time::Instant::now(), k)));\n    Some((name, k))\n}\n\n/// Item / selection counts and the sort order, along the bottom edge.\n"))
ed(E / "ui/nav_paint.rs",
   ("            if ta > 0.01 { fill(dc, rc(r.left, y + sc(10), r.left + sc(3), y + hgt - sc(10)), mix(pal().active, pal().accent, ta), sc(3)); }\n", f"            if ta > 0.01 {{ fill(dc, rc(r.left, y + sc(10), r.left + sc(3), y + hgt - sc(10)), if {P}::on() {{ mix(pal().active, {P}::RED, ta) }} else {{ mix(pal().active, pal().accent, ta) }}, sc(3)); }}\n"))
ed(E / "menu/mod.rs",
   ("    chrome::prepare(m);\n    let bg = CreateSolidBrush(pal().bg);\n", f"    chrome::prepare(m);\n    let _paper = {P}::on().then({P}::paper);\n    let bg = CreateSolidBrush(pal().bg);\n"),
   ("    pub unsafe fn apply_shell_theme(&mut self) {\n        let bg = CreateSolidBrush(pal().bg);\n", f"    pub unsafe fn apply_shell_theme(&mut self) {{\n        let _paper = {P}::on().then({P}::paper);\n        let bg = CreateSolidBrush(pal().bg);\n"))
ed(E / "menu/draw.rs",
   ("    let (dc, r) = (di.hDC, di.rcItem);\n    let saved = SaveDC(dc);\n", f"    let (dc, r) = (di.hDC, di.rcItem);\n    let taped = {P}::on();\n    let _paper = taped.then({P}::paper); // the menu is written on the label\n    let saved = SaveDC(dc);\n"),
   ("    let tied = lit && winrust_common::scene::on();\n    if tied {", "    let tied = lit && winrust_common::scene::on();\n    let red = lit && taped;\n    if taped && !lit { fill(dc, RECT { left: r.left + sc(PAD) + sc(4), top: r.bottom - 1, right: r.right - sc(PAD) - sc(4), bottom: r.bottom }, pal().line, 0); }\n    if red {\n        fill(dc, r, pal().accent, 0);\n    } else if tied {"),
   ("if e.off { ink } else if tied { pal().accent } else { pal().dim }, DT_CENTER); }", "if e.off { ink } else if red { 0x00FF_FFFF } else if tied { pal().accent } else { pal().dim }, DT_CENTER); }"),
   ("if e.sub { text(dc, \"\\u{E76C}\", right, pal().dim, DT_CENTER); }", "if e.sub { text(dc, \"\\u{E76C}\", right, if red { 0x00FF_FFFF } else { pal().dim }, DT_CENTER); }"),
   ("draw_text(dc, shortcut, sr, pal().dim, DT_RIGHT", "draw_text(dc, shortcut, sr, if red { pal().bg } else { pal().dim }, DT_RIGHT"),
   ("else if disabled { pal().dim } else if tied {", "else if disabled { pal().dim } else if red { 0x00FF_FFFF } else if tied {"))

for p in done:
    k = KEEP / p.relative_to(R)
    if not k.exists():
        k.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, k)
for p, b in done.items():
    p.write_bytes(b.encode("utf-8"))
for p, n in new.items():
    shutil.copyfile(M / n, p)
print("ok", len(done), "changed,", len(new), "new")
