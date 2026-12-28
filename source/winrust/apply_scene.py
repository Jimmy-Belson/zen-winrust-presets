"""The explorer in the evening, tabs tied with knots, folders in outline. usage: apply_scene.py <scratch>"""
import pathlib, sys

S = pathlib.Path(sys.argv[1]); R = S / "wr/src/WinRust-0.9.0"; C = R / "common/src"; E = R / "plugins/rust-explorer/src"


def edit(path, pairs):
    t = path.read_text("utf-8-sig"); crlf = "\r\n" in t; t = t.replace("\r\n", "\n")
    for a, b, *n in pairs:
        want = n[0] if n else 1
        assert t.count(a) == want, (path.name, t.count(a), a[:110]); t = t.replace(a, b)
    path.write_text(t, "utf-8", newline="\r\n" if crlf else "\n")


(C / "scene.rs").write_bytes((S / "panelmod/scene.rs").read_bytes())
k = (R / "plugins/topbar/src/liquid/knots.rs").read_text("utf-8").replace("pub(super)", "pub")
(C / "scene_knots.rs").write_text(k, "utf-8", newline="\n")
edit(C / "lib.rs", [("pub mod scrollbar;\n", "pub mod scene;\npub mod scrollbar;\n")])
edit(C / "style/panel.rs", [
    ("static PANEL: Cached<PanelCfg>", '''/// What the other windows take from the same file: `scene=1` evening in headers and footers, `folders=1` folders in outline.
#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug, Default)]
pub struct SceneCfg {
    pub dusk: bool,
    pub folders: bool,
}
const NO_SCENE: SceneCfg = SceneCfg { dusk: false, folders: false };

pub fn parse_scene(text: &str) -> SceneCfg {
    let on = |key: &str| text.lines().any(|l| l.split_once('=').is_some_and(|(k, v)| k.trim() == key && v.trim() == "1"));
    SceneCfg { dusk: on("scene"), folders: on("folders") }
}
static SCENE: Cached<SceneCfg> = Cached::new("panel.txt", NO_SCENE);

pub fn scene_cfg() -> SceneCfg {
    SCENE.get(|t| t.map_or(NO_SCENE, |t| parse_scene(t)))
}

static PANEL: Cached<PanelCfg>'''),
    ("    PANEL.invalidate();\n", "    PANEL.invalidate();\n    SCENE.invalidate();\n"),
    ("    #[test]\n    fn values_are_read_and_kept_in_range", '''    #[test]
    fn the_scene_is_off_until_asked_for() {
        assert_eq!(parse_scene(""), SceneCfg::default());
        assert_eq!(parse_scene("fill=2\\nscene=0\\nfolders=2"), SceneCfg::default());
        assert_eq!(parse_scene("scene=1\\r\\nfolders=1\\r\\n"), SceneCfg { dusk: true, folders: true });
    }

    #[test]
    fn values_are_read_and_kept_in_range''')])
edit(C / "style/mod.rs", [("PanelCfg, SHAPES, panel_cfg, panel_menu_color, parse_panel}", "PanelCfg, SHAPES, SceneCfg, panel_cfg, panel_menu_color, parse_panel, parse_scene, scene_cfg}")])

# ---- the header
edit(E / "ui/paint.rs", [
    ("/// A rounded highlight that eases in on hover", '''/// `fill` with a see-through colour, for what lies on a picture.
unsafe fn veil(dc: HDC, r: RECT, c: u32, a: f32, rad: i32) {
    use windows_sys::Win32::Graphics::GdiPlus::*;
    let (x, y, wd, ht) = (r.left as f32, r.top as f32, (r.right - r.left) as f32, (r.bottom - r.top) as f32);
    let mut g: *mut GpGraphics = ptr::null_mut();
    if a <= 0.004 || wd <= 0.0 || ht <= 0.0 || GdipCreateFromHDC(dc, &mut g) != 0 || g.is_null() { return; }
    GdipSetSmoothingMode(g, SmoothingModeAntiAlias);
    GdipSetPixelOffsetMode(g, PixelOffsetModeHalf);
    let d = (rad.max(1) as f32).min(wd).min(ht);
    let (mut path, mut br): (*mut GpPath, *mut GpSolidFill) = (ptr::null_mut(), ptr::null_mut());
    GdipCreatePath(FillModeAlternate, &mut path);
    for (ax, ay, from) in [(x, y, 180.0), (x + wd - d, y, 270.0), (x + wd - d, y + ht - d, 0.0), (x, y + ht - d, 90.0)] { GdipAddPathArc(path, ax, ay, d, d, from, 90.0); }
    GdipClosePathFigure(path);
    GdipCreateSolidFill(((a.clamp(0.0, 1.0) * 255.0) as u32) << 24 | (c & 255) << 16 | (c & 0xFF00) | (c >> 16 & 255), &mut br);
    if !br.is_null() { GdipFillPath(g, br as *mut GpBrush, path); GdipDeleteBrush(br as *mut GpBrush); }
    GdipDeletePath(path);
    GdipDeleteGraphics(g);
}

thread_local! { static ON_SCENE: Cell<bool> = const { Cell::new(false) }; } // the header is being painted over the evening

/// A rounded highlight that eases in on hover'''),
    ("    let (t, p) = (hv(key, on), press_t(key));\n    if t > 0.01", "    let (t, p) = (hv(key, on), press_t(key));\n    if ON_SCENE.get() { return veil(dc, r, mix(pal().text, pal().accent, p), 0.16 * t + 0.4 * p, rad); }\n    if t > 0.01"),
    ("    winrust_common::style::backdrop(dc, cr, sc(100) as f32 / 100.0);\n", "    let scene = winrust_common::scene::on();\n    if scene { winrust_common::scene::dusk(dc, cr, sc(100) as f32 / 100.0); } else { winrust_common::style::backdrop(dc, cr, sc(100) as f32 / 100.0); }\n    ON_SCENE.set(scene);\n"),
    ("    // tabs\n    let drag = TABDRAG.get().filter(|d| d.moved);\n", '''    // the thread that ties the tabs, and the last one to the plus
    if scene {
        for (i, (a, b)) in l.tabs.iter().zip(l.tabs.iter().skip(1).chain([&l.plus])).enumerate() {
            if b.left - a.right >= sc(winrust_common::scene::KNOT_W) - 1 {
                winrust_common::scene::knot(dc, (a.right + b.left) / 2, (a.top + a.bottom) / 2, if i % 2 == 0 { 1 } else { 4 }, sc(100) as f32 / 100.0);
            }
        }
    }

    // tabs
    let drag = TABDRAG.get().filter(|d| d.moved);
'''),
    ("        fill(dc, *t, if pulled { mix(base, pal().accent, 0.45) }", "        if scene { fill(dc, rc(t.left - 1, t.top - 1, t.right + 1, t.bottom + 1), mix(pal().line, pal().accent, ta), sc(8) + 2); }\n        fill(dc, *t, if pulled { mix(base, pal().accent, 0.45) }"),
    ("        if ta > 0.01 { fill(dc, rc(t.left + (t.right - t.left) / 2 - sc(12)", "        if ta > 0.01 && !scene { fill(dc, rc(t.left + (t.right - t.left) / 2 - sc(12)"),
    ("        } else {\n            l.tabs[slot].left - sc(2)\n        };\n", "        } else {\n            (l.tabs[slot - 1].right + l.tabs[slot].left) / 2\n        };\n"),
    ("    glow(dc, PLUS, l.plus, pal().bg, pal().hover, sc(6), hot == PLUS);\n    SelectObject(dc, f_small);\n    text(dc, \"\\u{E710}\", l.plus, pal().dim, DT_CENTER);\n", "    if scene { fill(dc, rc(l.plus.left - 1, l.plus.top - 1, l.plus.right + 1, l.plus.bottom + 1), pal().line, sc(6) + 2); fill(dc, l.plus, pal().bg, sc(6)); }\n    glow(dc, PLUS, l.plus, pal().bg, pal().hover, sc(6), hot == PLUS);\n    SelectObject(dc, f_small);\n    text(dc, \"\\u{E710}\", l.plus, if scene { pal().text } else { pal().dim }, DT_CENTER);\n"),
    ("    CRUMBS.set(crumbs);\n\n    fill(dc, rc(0, cr.bottom - 1, cr.right, cr.bottom), pal().line, 0);", "    CRUMBS.set(crumbs);\n    ON_SCENE.set(false);\n\n    fill(dc, rc(0, cr.bottom - 1, cr.right, cr.bottom), if scene { pal().accent } else { pal().line }, 0);")])
edit(E / "ui/layout.rs", [
    ("    let tw = ((cw - sc(12) * 2 - sc(36)) / n.max(1) as i32 - sc(4)).clamp(sc(44), sc(220));\n", '''    // with the evening on the tabs are tied together: room for a knot after each, as long as the names keep enough of theirs
    let width = |gap: i32| ((cw - sc(12) * 2 - sc(36)) / n.max(1) as i32 - gap).clamp(sc(44), sc(220));
    let knot = sc(winrust_common::scene::KNOT_W);
    let apart = if winrust_common::scene::on() && width(knot) >= sc(110) { knot } else { sc(4) };
    let tw = width(apart);
'''),
    ("let l = sc(12) + i * (tw + sc(4));", "let l = sc(12) + i * (tw + apart);"),
    ("map_or(sc(12), |t| t.right + sc(4));\n    let plus", "map_or(sc(12), |t| t.right + apart);\n    let plus")])

# ---- the footer
edit(E / "ui/status.rs", [
    ("    winrust_common::style::backdrop(dc, strip, sc(100) as f32 / 100.0);\n    fill(dc, rc(0, strip.top, cr.right, strip.top + 1), pal().line, 0);", "    let scene = winrust_common::scene::on();\n    if scene { winrust_common::scene::dusk(dc, strip, sc(100) as f32 / 100.0); } else { winrust_common::style::backdrop(dc, strip, sc(100) as f32 / 100.0); }\n    let ink = if scene { pal().text } else { pal().dim };\n    fill(dc, rc(0, strip.top, cr.right, strip.top + 1), if scene { pal().accent } else { pal().line }, 0);"),
    ("strip.right / 2, strip.bottom), pal().dim, DT_LEFT);", "strip.right / 2, strip.bottom), ink, DT_LEFT);"),
    ("strip.right - sc(14), strip.bottom), pal().dim, DT_RIGHT);", "strip.right - sc(14), strip.bottom), ink, DT_RIGHT);")])

# ---- folders
edit(E / "desk_icons.rs", [
    ("unsafe fn build_scaled(idx: i32, px: i32) -> Option<(Box<[u32]>, *mut GpBitmap)> {\n    let px = px.max(1);\n", '''/// Whether `idx` is Windows' plain folder and folders are drawn in outline instead of it.
pub(crate) fn outlined(idx: i32) -> bool {
    if idx < 0 || !winrust_common::scene::folders() { return false; }
    thread_local! { static PLAIN: Cell<i32> = const { Cell::new(-1) }; }
    if PLAIN.get() < 0 { PLAIN.set(crate::general_icon("x", true)); }
    idx == PLAIN.get()
}

/// `ImageList_Draw`, but the plain folder in outline when that is on.
pub(crate) unsafe fn draw_listed(himl: isize, idx: i32, dc: HDC, x: i32, y: i32) {
    if outlined(idx) {
        let (mut iw, mut ih) = (0, 0);
        if ImageList_GetIconSize(himl as _, &mut iw, &mut ih) != 0 { return winrust_common::scene::draw_folder(dc, x, y + (ih - iw) / 2, iw, 255); }
    }
    ImageList_Draw(himl as _, idx, dc, x, y, ILD_TRANSPARENT);
}

unsafe fn build_scaled(idx: i32, px: i32) -> Option<(Box<[u32]>, *mut GpBitmap)> {
    let px = px.max(1);
    if outlined(idx) {
        let mut out = winrust_common::scene::folder(px).into_boxed_slice();
        let mut gp = ptr::null_mut();
        return (GdipCreateBitmapFromScan0(px, px, px * 4, PX_PARGB, out.as_mut_ptr() as *mut u8, &mut gp) == 0 && !gp.is_null()).then_some((out, gp));
    }
'''),
    ("pub unsafe fn clear_cache(new_px: i32) {", '''/// The folders' look or colours changed since the last call: what is kept of them is out of date.
pub(crate) fn folders_changed() -> bool {
    thread_local! { static SEEN: Cell<Option<(bool, u32, u32)>> = const { Cell::new(None) }; }
    let p = winrust_common::style::pal();
    let now = (winrust_common::scene::folders(), p.accent, p.dim);
    SEEN.replace(Some(now)).is_some_and(|was| was != now && (was.0 || now.0))
}

pub unsafe fn clear_cache(new_px: i32) {''')])
draw = "ImageList_Draw(himl as _, icon, dc,"
edit(E / "ui/list_draw.rs", [("else if icon_seen { ImageList_Draw(himl as _, icon, dc, x[0] + icon_x(), (pill.top + pill.bottom - ih) / 2, ILD_TRANSPARENT); }", "else if icon_seen { crate::desk_icons::draw_listed(himl, icon, dc, x[0] + icon_x(), (pill.top + pill.bottom - ih) / 2); }")])
edit(E / "ui/groups.rs", [("    ImageList_Draw(himl as _, icon, mdc, 0, 0, ILD_TRANSPARENT);\n", "    crate::desk_icons::draw_listed(himl, icon, mdc, 0, 0);\n")])
edit(E / "ui/nav_paint.rs", [("ImageList_Draw(himl as _, icon, dc, line.left + sc(25) - iw / 2, (line.top + line.bottom - ih) / 2, ILD_TRANSPARENT);", "crate::desk_icons::draw_listed(himl, icon, dc, line.left + sc(25) - iw / 2, (line.top + line.bottom - ih) / 2);")])
edit(E / "sh/clip.rs", [("unsafe fn picture(path: &std::path::Path, t: i32, make: Option<(isize, u32)>) -> Option<windows::Win32::Graphics::Gdi::HBITMAP> {\n    unsafe {\n", "unsafe fn picture(path: &std::path::Path, t: i32, make: Option<(isize, u32)>) -> Option<windows::Win32::Graphics::Gdi::HBITMAP> {\n    if winrust_common::scene::folders() && path.is_dir() { return None; } // it keeps its outline\n    unsafe {\n")])
edit(E / "desk_thumbs.rs", [("    if crate::icons_only::on() || hdr || raw_name == crate::BIN { return None; }\n", "    if crate::icons_only::on() || hdr || raw_name == crate::BIN || is_dir && winrust_common::scene::folders() { return None; }\n")])
edit(E / "ui/frame.rs", [("    NEW_W.set(0); // the New button", '''    if crate::desk_icons::folders_changed() {
        crate::desk_icons::clear_cache(1);
        crate::redo_thumbs();
    }
    NEW_W.set(0); // the New button''')])
edit(E / "navigate/view.rs", [("pub(crate) fn toggle_view(h: HWND) {", '''/// The folders look different now: the pictures of the icon views are made again.
pub(crate) fn redo_thumbs() {
    if desk() || !ST.with_borrow(|st| st.thumbs) || search_live() { return; }
    reset_thumbs();
    apply_folder_view(view_size(), true);
}

pub(crate) fn toggle_view(h: HWND) {''')])
print("ok")
