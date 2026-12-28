"""usage: apply_shards.py <WinRust source>  -  the dock as shards (shape=11) and the explorer with stripes, on top of apply_tape.py"""
import pathlib, shutil, sys
HERE = pathlib.Path(__file__).parent; R = pathlib.Path(sys.argv[1]); KEEP = HERE / "wr/keep5"; done = {}
T, C, E = R / "plugins/topbar/src", R / "common/src", R / "plugins/rust-explorer/src"
def ed(p, *pairs):
    k = KEEP / p.relative_to(R); b = done[p] if p in done else (k if k.exists() else p).read_bytes().decode("utf-8"); crlf = "\r\n" in b; b = b.replace("\r\n", "\n")
    for old, new in pairs:
        assert b.count(old) == 1, f"{p.name}: {b.count(old)} times: {old[:100]!r}"; b = b.replace(old, new)
    done[p] = b.replace("\n", "\r\n") if crlf else b
ed(C / "style/panel.rs", ("10 a cassette as\n    /// wide as the screen.", "10 a cassette as\n    /// wide as the screen, 11 a shard of the halo for every app."), ("pub const SHAPES: u8 = 11;", "pub const SHAPES: u8 = 12;"), ('parse_panel("shape=11").shape', 'parse_panel("shape=12").shape'))
ed(T / "liquid/mod.rs", ("mod shape;\n", "mod shape;\nmod shards;\n"), ("pub(crate) use surface::{", "pub(crate) use shards::{Shard, body as shard_body, stand};\npub(crate) use surface::{"))
ed(T / "liquid/shape.rs", ("            for shape in 0..SHAPES - 1 { // the cassette has tests of its own", "            for shape in 0..SHAPES - 2 { // the cassette and the shards have tests of their own"), ("        for shape in 0..SHAPES - 1 {\n            assert!(solid", "        for shape in 0..SHAPES - 2 {\n            assert!(solid"))
ed(T / "liquid/sway.rs",
   ("|| c.shape == 10 && super::cassette::playing())", "|| c.shape == 10 && super::cassette::playing() || c.shape == 11)"),
   ("        std::thread::sleep(due.saturating_duration_since(std::time::Instant::now()).max(FRAME / 2));\n", "        std::thread::sleep(due.saturating_duration_since(std::time::Instant::now()).max(FRAME / 2));\n        if winrust_common::style::panel_cfg().shape == 11 { std::thread::sleep(FRAME); } // slow enough for half the frames\n"),
   ("        let (cfg, s) = (winrust_common::style::panel_cfg(), crate::display_scale());\n", "        let (cfg, s) = (winrust_common::style::panel_cfg(), crate::display_scale());\n        if cfg.shape == 11 {\n            GdiFlush();\n            let end = e.tied[0].1;\n            super::shards::wave(&e.last, std::slice::from_raw_parts_mut(bits, len), w, h, end, s, now());\n            return vec![(0, end)];\n        }\n"))
ed(T / "liquid/surface.rs", ("    if lean > 0.0 {\n        show_tilted(hwnd);", "    if lean <= 0.0 { super::shards::float(hwnd, frame, w, h); }\n    if lean > 0.0 {\n        show_tilted(hwnd);"))
base = "liquid::base(hwnd, bits, cr.right, h, mac::radius(h), liquid::Mat::Bar, true);"
ed(T / "paint/bar.rs", (base, "if mac::shards() { mac::shards_stand(hwnd, bits, cr.right, h) } else { " + base[:-1] + " }"))
base = "liquid::base(hwnd, bits, w, h, mac::radius(h), liquid::Mat::Bar, true);"
ed(T / "second/dock.rs", (base, "if mac::shards() { mac::shards_stand(hwnd, bits, w, h) } else { " + base[:-1] + " }"))
ed(T / "mac/mod.rs",
   ("    if cassette() { (icon.min(32.0), 62.0) } else { (icon, dock) }", "    if shards() { return (icon.min(30.0), 112.0); } // room for the raised one and its rays\n    if cassette() { (icon.min(32.0), 62.0) } else { (icon, dock) }"),
   ("dock_side(if cassette() { 50.0 }", "dock_side(if shards() { 47.0 } else if cassette() { 50.0 }"),
   ("/// The cassette's window, where", '''/// Every app stands on a shard of its own.
pub(crate) fn shards() -> bool { i18n::style::panel_cfg().shape == 11 }
/// What of the dock's height windows keep clear of: the shards' upper part is mostly air.
pub(crate) fn strip_height() -> i32 { if shards() { sc(56) } else { bar_height() } }
/// And what its panels stand on: above the plate and Start, not above the rays.
pub(crate) fn pop_height() -> i32 { if shards() { sc(84) } else { bar_height() } }

thread_local! {
    static SHARDS: RefCell<Vec<(i32, f32, f32)>> = const { RefCell::new(Vec::new()) }; // of the frame being painted: key, middle of its icon
}
/// Where the icon of `key` stands in this frame.
fn shard_at(key: i32) -> (f32, f32) { SHARDS.with_borrow(|v| v.iter().find(|d| d.0 == key).map_or((-1000.0, 0.0), |d| (d.1, d.2))) }
/// The middle of the plate with the status group and the clock, and half its height.
fn plate() -> (i32, i32) { (sc(68), sc(22)) }

/// The dock's surface for this frame: which shards are open, in front or pointed at.
pub(crate) unsafe fn shards_stand(hwnd: HWND, bits: *mut u32, w: i32, h: i32) {
    let s = crate::display_scale();
    let (l, fg, hot, p) = (layout(w), GetForegroundWindow(), HOT.get(), pal());
    let mut v = Vec::new();
    let mut at = Vec::new();
    let mut add = |key: i32, x: f32, size: (f32, f32), open: bool, front: bool, strong: bool| {
        let up = ease(hv(20_000 + key, front));
        let over = hv(key, hot == key);
        let zig = if key >= 1 && key % 2 == 0 { 4.0 } else { 0.0 };
        let y = (75.0 + zig - 13.0 * up - 3.0 * over) * s;
        let ground = mix(if strong { p.active } else { p.bg }, p.active, up);
        v.push(liquid::Shard { x, y, w: (size.0 + 8.0 * up) * s, h: (size.1 + 8.0 * up) * s, lean: if key % 2 == 0 { -8.0 } else { 8.0 } * s, fill: mix(ground, p.text, 0.08 * over), rim: if open || strong { p.accent } else { mix(p.line, p.accent, over) }, halo: up });
        at.push((key, x, y - 9.0 * s));
    };
    if l.btn_width(0) > 0 { add(0, l.start_x as f32 + l.btn_width(0) as f32 / 2.0, (60.0, 46.0), true, fly::is_open(fly::Kind::Start), true); }
    let ((sx, sw, _), (tx, tw)) = (search(), taskview());
    if sw > 0 { add(SEARCH, sx as f32 + sw as f32 / 2.0, (46.0, 36.0), false, false, false); }
    if tw > 0 { add(TASKVIEW, tx as f32 + tw as f32 / 2.0, (46.0, 36.0), false, false, false); }
    let limit = l.apps.0 - divider_room();
    BTNS.with_borrow(|b| for (i, b) in b.iter().take(PRIMARY_N.get()).enumerate().skip(1) {
        let x = l.btn_pos(i as i32);
        if x + l.bw / 2 >= limit { break; }
        let k = (l.bw as f32 / cell().max(1) as f32).min(1.0);
        add(i as i32, x as f32 + l.bw as f32 / 2.0, (64.0 * k, 48.0 * k.max(0.7)), !b.wins.is_empty(), b.wins.contains(&fg), false);
    });
    SHARDS.set(at);
    let (mid, half) = plate();
    let x0 = l.apps.0 - sc(16);
    let light = mix(p.accent, rgb(255, 255, 255), 0.12);
    let made = liquid::shard_body(w, h, s, &v, [x0 as f32, (mid - half) as f32, (w - sc(12)) as f32, (mid + half) as f32], [p.bg, p.line, light]);
    liquid::stand(hwnd, bits, w, h, made, x0 - sc(10));
}

/// The cassette's window, where'''),
   ("10 => 33, _ => 18 }", "10 => 33, 11 => 34, _ => 18 }"),
   ("    icon_rest().round() as i32 + sc(18)\n", "    icon_rest().round() as i32 + sc(if shards() { 30 } else { 18 })\n"),
   ("    sc(if i18n::style::panel_cfg().link { 61 } else { 29 })", "    sc(if i18n::style::panel_cfg().link { 61 } else if shards() { 26 } else { 29 })"),
   ("    if cr.right != target_w() {\n", "    if cr.right != target_w() || !crate::vert() && cr.bottom != bar_h() { // a new shape may be of another height too\n"))
ed(T / "mac/anim.rs", ("    seen_apps();\n    // what lies", "    seen_apps();\n    follow_width(hwnd); // also while the dock is away and is not painted\n    // what lies"))
ed(T / "mac/corner.rs", ("sh - bar_h() - dock_gap() } + frame", "sh - super::strip_height() - dock_gap() } + frame"), ("let top = mt + mh - bar_h() - dock_gap();", "let top = mt + mh - super::strip_height() - dock_gap();"))
ed(T / "placement/mod.rs", ("workarea::strip(bar_h(), dock_gap(),", "workarea::strip(if mac_dock() { mac::strip_height() } else { bar_h() }, dock_gap(),"))
ed(T / "fly/open.rs", ("            let bh = bar_h();\n", "            let bh = if mac_dock() { mac::pop_height() } else { bar_h() };\n"))
ed(T / "geometry.rs", ("else { bar_top() - sc(8) - h }\n}", "else { bar_top() + bar_h() - if mac_dock() { mac::pop_height() } else { bar_h() } - sc(8) - h }\n}"))
ed(T / "fullscreen/dock.rs", ("let wrong_width = !vert() && r.right - r.left != bar_x_w().1;", "let wrong_width = !vert() && (r.right - r.left != bar_x_w().1 || r.bottom - r.top != bar_h());"))
ed(T / "mac/shapes.rs", ("pub(super) unsafe fn divider(dc: HDC, x: i32, h: i32) {\n", "pub(super) unsafe fn divider(dc: HDC, x: i32, h: i32) {\n    if shards() { return; }\n"))
ed(T / "mac/draw.rs",
   ("    let taped = cassette();\n", "    let (taped, split_up) = (cassette(), shards());\n"),
   ("        if taped { return RECT { left: x + m, top: sc(14)", "        if split_up { return RECT { left: 0, top: 0, right: 0, bottom: 0 }; } // the shard itself lights up\n        if taped { return RECT { left: x + m, top: sc(14)"),
   ("        start_mark(dc, l.start_x as f32 + start_w as f32 / 2.0, mid as f32, (rest * 0.68).round()", "        start_mark(dc, l.start_x as f32 + start_w as f32 / 2.0, if split_up { shard_at(0).1 } else { mid as f32 }, if split_up { sc(17) as f32 } else { (rest * 0.68).round() }"),
   ("magnifier(dc, (sx + sw / 2) as f32, mid as f32, (rest * 0.6).round()", "magnifier(dc, (sx + sw / 2) as f32, if split_up { shard_at(SEARCH).1 } else { mid as f32 }, if split_up { sc(15) as f32 } else { (rest * 0.6).round() }"),
   ("windows_mark(dc, (tx + tw / 2) as f32, mid as f32, (rest * 0.62).round()", "windows_mark(dc, (tx + tw / 2) as f32, if split_up { shard_at(TASKVIEW).1 } else { mid as f32 }, if split_up { sc(15) as f32 } else { (rest * 0.62).round() }"),
   ("            if !ic.is_null() {\n                draw_icon(dc, ic, (cx - s / 2.0).round(), ((h as f32 - s) / 2.0", "            if split_up {\n                let (cx, cy) = shard_at(k);\n                if !ic.is_null() && cx > 0.0 {\n                    let (x, y) = ((cx - s / 2.0).round(), (cy - s / 2.0 - lift).round());\n                    draw_icon(dc, ic, x, y, s, tp);\n                    progress::paint(dc, x as i32, y as i32, s as i32, &b.wins, true);\n                }\n                continue;\n            }\n            if !ic.is_null() {\n                draw_icon(dc, ic, (cx - s / 2.0).round(), ((h as f32 - s) / 2.0"),
   ("    let (top, bot) = if taped {", "    let (top, bot) = if split_up { let (m, half) = plate(); (m - half + sc(5), m + half - sc(5)) } else if taped {"),
   ("    let mid = if taped { (top + bot) / 2 }", "    let mid = if taped || split_up { (top + bot) / 2 }"))
# ---- the explorer: dark, leaning tabs, three stripes across the header
P = "winrust_common::scene::tape"
ed(E / "ui/paint.rs",
   (f"    let _paper = tape.then({P}::paper); // the header is the cassette's label\n    fill_rect_solid(dc, &cr, pal().bg);\n", "    fill_rect_solid(dc, &cr, if tape { mix(pal().bg, 0, 0.24) } else { pal().bg });\n"),
   (f"        {P}::stripes(dc, rc(0, cr.bottom - sc(7), cr.right, cr.bottom));\n", f"        // the stripes of the cassette's label, across the end of the tabs' row\n        for (i, c) in [{P}::RED, {P}::ORANGE, {P}::SUN].into_iter().enumerate() {{\n            let (x, h, k) = (cr.right - sc(96) + sc(15) * i as i32, sc(42), sc(16));\n            slab(dc, [(x + k, 0), (x + k + sc(9), 0), (x + sc(9), h), (x, h)], c);\n        }}\n"),
   ("        let base = if tape { mix(mix(pal().active, pal().hover, th), " + P + "::night().bg, ta) } else { base };\n", ""),
   ("        // on the label the open tab is dark, the others wait on darker paper\n", ""),
   ("        let ink = if tape { mix(pal().text, " + P + "::CREAM, ta) } else { mix(pal().dim, pal().text, ta.max(th)) };\n", "        let ink = mix(pal().dim, pal().text, ta.max(th));\n"),
   ("        fill(dc, *t, if pulled { mix(base, pal().accent, 0.45) } else if picked { mix(base, pal().bg, 0.55) } else { base }, sc(8));\n        if ta > 0.01 && !scene {", f"        let ground = if pulled {{ mix(base, pal().accent, 0.45) }} else if picked {{ mix(base, pal().bg, 0.55) }} else {{ base }};\n        if tape {{\n            let k = sc(5);\n            let at = |d: i32| [(t.left + k + d, t.top + d), (t.right - d, t.top + d), (t.right - k - d, t.bottom - d), (t.left + d, t.bottom - d)];\n            slab(dc, at(0), mix(pal().line, {P}::SUN, ta));\n            slab(dc, at(sc(1).max(1)), ground);\n        }} else {{\n            fill(dc, *t, ground, sc(8));\n        }}\n        if ta > 0.01 && !scene && !tape {{"),
   ("    if !tape { fill(dc, rc(0, cr.bottom - 1,", "    { fill(dc, rc(0, cr.bottom - 1,"),
   ("thread_local! { static ON_SCENE", '''/// Four corners filled in one colour, smooth edges.
unsafe fn slab(dc: HDC, v: [(i32, i32); 4], c: u32) {
    use windows_sys::Win32::Graphics::GdiPlus::*;
    let mut g: *mut GpGraphics = ptr::null_mut();
    if GdipCreateFromHDC(dc, &mut g) != 0 || g.is_null() { return; }
    GdipSetSmoothingMode(g, SmoothingModeAntiAlias);
    GdipSetPixelOffsetMode(g, PixelOffsetModeHalf);
    let v = v.map(|(x, y)| PointF { X: x as f32, Y: y as f32 });
    let mut br: *mut GpSolidFill = ptr::null_mut();
    GdipCreateSolidFill(0xFF00_0000 | (c & 255) << 16 | (c & 0xFF00) | (c >> 16 & 255), &mut br);
    if !br.is_null() { GdipFillPolygon(g, br as *mut GpBrush, v.as_ptr(), 4, FillModeAlternate); GdipDeleteBrush(br as *mut GpBrush); }
    GdipDeleteGraphics(g);
}

thread_local! { static ON_SCENE'''))
ed(E / "ui/status.rs", (f"    if {P}::on() && cr.right > sc(620) {{", "    if false && cr.right > sc(620) {"))
ed(E / "ui/nav_paint.rs", (f"{P}::RED, ta)", f"{P}::SUN, ta)"))
ed(E / "ui/list_draw.rs", ("if focus { pal().accent } else { pal().dim }, sc(3)); }", f"if focus {{ if {P}::on() {{ {P}::SUN }} else {{ pal().accent }} }} else {{ pal().dim }}, sc(3)); }}"))
# no dead code: the reels of the footer go
s = done[E / "ui/status.rs"]; a = s.index("    if false && cr.right"); b = s.index("    fill(dc, rc(0, strip.top, cr.right, strip.top + 1)", a); s = s[:a] + s[b:]; a = s.index("/// The fixed disk `dir` is on"); b = s.index("/// Item / selection counts and the sort order", a); done[E / "ui/status.rs"] = s[:a] + s[b:]
for p in done:
    k = KEEP / p.relative_to(R)
    if not k.exists(): k.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, k)
for p, b in done.items(): p.write_bytes(b.encode("utf-8"))
shutil.copyfile(HERE / "shardmod/shards.rs", T / "liquid/shards.rs"); print("ok", len(done))