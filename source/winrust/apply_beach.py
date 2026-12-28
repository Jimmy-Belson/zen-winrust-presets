"""usage: apply_beach.py <WinRust source>  -  the beach (scene=3, folders=3), on top of apply_boards.py"""
import pathlib, shutil, sys
HERE = pathlib.Path(__file__).parent; R = pathlib.Path(sys.argv[1]); KEEP = HERE / "wr/keep7"; done = {}
T, C, E = R / "plugins/topbar/src", R / "common/src", R / "plugins/rust-explorer/src"
def ed(p, *pairs):
    k = KEEP / p.relative_to(R); b = done[p] if p in done else (k if k.exists() else p).read_bytes().decode("utf-8"); crlf = "\r\n" in b; b = b.replace("\r\n", "\n")
    for old, new, *n in pairs:
        want = n[0] if n else 1
        assert b.count(old) == want, f"{p.name}: {b.count(old)} times: {old[:110]!r}"; b = b.replace(old, new)
    done[p] = b.replace("\n", "\r\n") if crlf else b
new = {C / "scene_beach.rs": "scene_beach.rs", C / "beach.bin": "beach.bin", T / "shore.rs": "shore.rs", T / "shore.bin": "shore.bin", T / "desk_widgets.rs": "desk_widgets.rs"}
B = "winrust_common::scene::beach"
# ================================================================== common
ed(C / "scene.rs",
   ("pub mod tape;\n", "pub mod tape;\n#[path = \"scene_beach.rs\"]\npub mod beach;\n"),
   ("    if scene_cfg().cases {\n        return tape::case(n);\n    }\n", "    if scene_cfg().cases {\n        return tape::case(n);\n    }\n    if scene_cfg().chests {\n        return beach::chest(n);\n    }\n"),
   ("p.active, scene_cfg().cases as u32, 0, 0]", "p.active, scene_cfg().cases as u32 + 2 * scene_cfg().chests as u32, 0, 0]"))
ed(C / "scene_tape.rs",
   ("    static ON_PAPER: Cell<bool> = const { Cell::new(false) };", "    static ON_PAPER: Cell<u8> = const { Cell::new(0) }; // 1 the label, 2 sand, 3 wood (scene_beach.rs)"),
   ("pub struct Paper(bool);\npub fn paper() -> Paper {\n    Paper(ON_PAPER.replace(true))\n}\npub fn off() -> Paper {\n    Paper(ON_PAPER.replace(false))\n}", "pub struct Paper(u8);\npub fn paper() -> Paper {\n    sheet(1)\n}\npub fn off() -> Paper {\n    sheet(0)\n}\npub(super) fn sheet(n: u8) -> Paper {\n    Paper(ON_PAPER.replace(n))\n}"),
   ("pub fn on_paper() -> bool {\n    ON_PAPER.get()\n}", "pub fn on_paper() -> bool {\n    ON_PAPER.get() != 0\n}\n/// The palette of what is painted on now, and whether it is light.\npub fn page() -> Option<(&'static Pal, bool)> {\n    match ON_PAPER.get() {\n        1 => Some((&PAPER, true)),\n        2 => Some((&super::beach::SAND, true)),\n        3 => Some((&super::beach::WOOD, false)),\n        _ => None,\n    }\n}"))
ed(C / "style/palette.rs", ("    if crate::scene::tape::on_paper() { return &crate::scene::tape::PAPER; }\n", "    if let Some((p, _)) = crate::scene::tape::page() { return p; }\n"))
ed(C / "style/glass.rs", ("    if crate::scene::tape::on_paper() { return true; }\n", "    if let Some((_, light)) = crate::scene::tape::page() { return light; }\n"))
ed(C / "style/panel.rs",
   ("`scene=2` they are cassettes;", "`scene=2` they are cassettes, `scene=3` the beach;"), ("`folders=2` as cassettes in their box.", "`folders=2` as cassettes in their box, `folders=3` as chests."),
   ("    pub tape: bool,\n", "    pub tape: bool,\n    pub beach: bool,\n"), ("    pub cases: bool,\n}", "    pub cases: bool,\n    pub chests: bool,\n}"),
   ("SceneCfg { dusk: false, tape: false, folders: false, cases: false };", "SceneCfg { dusk: false, tape: false, beach: false, folders: false, cases: false, chests: false };"),
   ("    let cases = is(\"folders\", \"2\");\n", "    let (cases, chests) = (is(\"folders\", \"2\"), is(\"folders\", \"3\"));\n"),
   ("tape: is(\"scene\", \"2\"), folders: is(\"folders\", \"1\") || cases, cases }", "tape: is(\"scene\", \"2\"), beach: is(\"scene\", \"3\"), folders: is(\"folders\", \"1\") || cases || chests, cases, chests }"),
   ("nscene=0\\nfolders=3\"), SceneCfg::default());", "nscene=0\\nfolders=4\"), SceneCfg::default());"),
   ("SceneCfg { dusk: false, tape: true, folders: true, cases: true });", "SceneCfg { tape: true, folders: true, cases: true, ..SceneCfg::default() });\n        assert_eq!(parse_scene(\"scene=3\\nfolders=3\"), SceneCfg { beach: true, folders: true, chests: true, ..SceneCfg::default() });"))
# ================================================================== the bar's windows
ed(T / "main.rs", ("mod tape; //", "mod shore; // the bar's windows on the beach (scene=3)\nmod desk_widgets; // and what lies on the desktop with it\nmod tape; //"))
ed(T / "tape.rs", ("pub(crate) fn dressed() -> bool {\n    on() || crate::fate::on()\n}", "pub(crate) fn dressed() -> bool {\n    on() || crate::fate::on() || crate::shore::on()\n}\n/// Alt+Tab is a row of photographs that glides (thumbs/carousel.rs).\npub(crate) fn rows() -> bool {\n    on() || crate::shore::on()\n}"))
ed(T / "mac/anim.rs", ("    if cassette() { crate::tape::listen(hwnd); }\n", "    if cassette() { crate::tape::listen(hwnd); }\n    crate::desk_widgets::tick();\n"))
ed(T / "fly/draw.rs",
   ("        if crate::tape::on() { crate::tape::ground(dc, cr, glass_radius(k), on_paper(k)); }\n", "        if crate::tape::on() { crate::tape::ground(dc, cr, glass_radius(k), on_paper(k)); }\n        if crate::shore::on() { crate::shore::ground(dc, cr, k); }\n"),
   ("    let _paper = (glass && on_paper(k)).then(winrust_common::scene::tape::paper);\n", "    let _paper = (glass && on_paper(k)).then(winrust_common::scene::tape::paper).or_else(|| if glass { crate::shore::sheet(k) } else { None });\n"),
   ("    if crate::tape::on() {\n        crate::tape::slider(", "    if crate::shore::on() {\n        crate::shore::slider(dc, l as f32, rr as f32, l as f32 + (rr - l) as f32 * frac.clamp(0.0, 1.0), m as f32, crate::display_scale());\n        return;\n    }\n    if crate::tape::on() {\n        crate::tape::slider("),
   ("        _ if crate::tape::on() => sc(", "        _ if crate::shore::on() => sc(if k == Kind::Cal { 7 } else { 16 }),\n        _ if crate::tape::on() => sc("))
ed(T / "fly/tiles.rs", ("        Kind::Menu => (mw(), menu_rows().1),", "        Kind::Menu => (mw(), menu_rows().1 + if crate::shore::on() { crate::shore::MENU_SAND - 4 } else { 0 }), // sand lies under the last row"))
# ---- Start and menus
ed(T / "fly/draw/mac/start_tied.rs",
   ("    let white = rgb(255, 255, 255);\n    scene::dusk(dc, r(0, 0, w, FATE_HEAD), s);\n    let y = sc(FATE_HEAD);\n    fill(dc, RECT { left: 0, top: y, right: sc(w), bottom: y + sc(1).max(1) }, pal().accent, 0);\n", "    let white = rgb(255, 255, 255);\n    let sea = crate::shore::on();\n    if sea {\n        crate::shore::start_head(dc, w, !q.is_empty());\n    } else {\n        scene::dusk(dc, r(0, 0, w, FATE_HEAD), s);\n        let y = sc(FATE_HEAD);\n        fill(dc, RECT { left: 0, top: y, right: sc(w), bottom: y + sc(1).max(1) }, pal().accent, 0);\n    }\n"),
   ("    text(dc, fate::greeting(crate::display_now().wHour), r(20, 14, 194, 50), white, DT_LEFT);\n    let field = r(200, 15, w - 16, 49);\n", "    if !sea { text(dc, fate::greeting(crate::display_now().wHour), r(20, 14, 194, 50), white, DT_LEFT); }\n    let field = r(200, 15, w - 16, 49);\n    if !sea {\n"),
   ("    fill_outline_alpha(dc, field, 0, solid(pal().line), s.max(1.0), sc(20));\n    SelectObject(dc, glass);\n    text(dc, \"\\u{E721}\", r(208, 15, 234, 49), pal().dim, DT_CENTER);\n", "    fill_outline_alpha(dc, field, 0, solid(pal().line), s.max(1.0), sc(20));\n    }\n    SelectObject(dc, glass);\n    text(dc, \"\\u{E721}\", if sea { r(64, 14, 92, 52) } else { r(208, 15, 234, 49) }, pal().dim, DT_CENTER);\n"),
   ("    let line = r(240, 15, w - 56, 49);\n", "    let line = if sea { r(98, 14, w - 60, 52) } else { r(240, 15, w - 56, 49) };\n"),
   ("        if picked && i == sel && crate::tape::on() {", "        if picked && i == sel && crate::shore::on() {\n            crate::mac::fill_round(dc, cell.left as f32, cell.top as f32, (cell.right - cell.left) as f32, (cell.bottom - cell.top) as f32, sc(12) as f32, winrust_common::scene::beach::CREAM, 0.15);\n        } else if picked && i == sel && crate::tape::on() {"))
ed(T / "fly/draw/mac/start_tape.rs",
   ("                if over {\n                    crate::tape::play_mark(dc, row.left + sc(8), mid, RED);\n", "                if over && crate::shore::on() {\n                    winrust_common::scene::beach::turtle(dc, row.left + sc(10), mid + sc(6), 0.42 * crate::display_scale());\n                } else if over {\n                    crate::tape::play_mark(dc, row.left + sc(8), mid, RED);\n"))
ed(T / "fly/draw/mac/start.rs",
   ("        if crate::tape::on() { super::start_tape::side(", "        if crate::tape::rows() { super::start_tape::side("),
   ("        if chosen && tied {\n            crate::fate::row(", "        if chosen && crate::shore::on() {\n            winrust_common::scene::beach::wet(dc, rc, crate::display_scale());\n        } else if chosen && tied {\n            crate::fate::row("),
   ("    fill(dc, r(0, h - 64, w, h - 63), line, 0);\n    let update", "    let sea = crate::shore::on();\n    if !sea { fill(dc, r(0, h - 64, w, h - 63), line, 0); }\n    let _sand = sea.then(winrust_common::scene::beach::sand);\n    let update"),
   ("    // Hide the avatar while a power hint", "    if named && sea { crate::shore::start_sand(dc, h); }\n    // Hide the avatar while a power hint"),
   ("            if lit && tied {\n                crate::fate::row(dc, rc, sc(8),", "            if lit && crate::shore::on() {\n                winrust_common::scene::beach::wet(dc, rc, crate::display_scale());\n                if it.hint.is_empty() && !rs.iter().any(|(_, b)| *b == Act::MenuClose(i)) { winrust_common::scene::beach::turtle(dc, rc.right - sc(26), rc.bottom - sc(6), 0.62 * crate::display_scale()); }\n            } else if lit && tied {\n                crate::fate::row(dc, rc, sc(8),"))
# ---- quick settings
ed(T / "fly/draw/mac/quick.rs",
   ("    let deck = crate::tape::on();\n    let badge = |rc: RECT, on: bool, over: bool| {\n        if deck {", "    let (deck, sea) = (crate::tape::on(), crate::shore::on());\n    let badge = |rc: RECT, on: bool, over: bool| {\n        if deck || sea {"),
   ("        let ink = if deck && on {", "        let ink = if sea { crate::shore::pool_ink(on).0 } else if deck && on {"),
   ("let faint = mix(ink, if deck {", "let faint = mix(ink, if sea { if on { rgb(40, 170, 190) } else { pal().active } } else if deck {"),
   ("            let (name, state) = if deck && on {", "            if sea { crate::shore::pool(dc, full, on, over || up); }\n            let (name, state) = if sea { crate::shore::pool_ink(on) } else if deck && on {"),
   ("            if !deck { wash(dc, full,", "            if !deck && !sea { wash(dc, full,"),
   ("            badge(b, on, over);\n            icon(RECT { top: b.top + dy,", "            if sea { crate::shore::pool(dc, RECT { left: b.left - sc(9), right: b.right + sc(9), top: b.top - sc(1), bottom: b.bottom + sc(1) }, on, over); }\n            badge(b, on, over);\n            icon(RECT { top: b.top + dy,"),
   ("        if tied || deck {\n            let (x, mid)", "        if tied || deck || sea {\n            let (x, mid)"),
   ("            if deck {\n                let (a, b) = (x + kd", "            if sea {\n                let (a, b) = (x + kd / 2.0, c.right as f32 - kd / 2.0);\n                return crate::shore::slider(dc, a, b, a + (b - a) * frac.clamp(0.0, 1.0), mid, crate::display_scale());\n            }\n            if deck {\n                let (a, b) = (x + kd"))
# ---- the calendar
ed(T / "fly/draw/pages/cal.rs",
   ("        let taped = crate::tape::on();\n", "        let (taped, sea) = (crate::tape::on(), crate::shore::on());\n        if sea {\n            // a rope for every week\n            let (first, dim) = cal_grid(y, m);\n            for row in 0..=(first + dim - 1) / 7 {\n                let a = rm(8, cy + 88 + 40 * row, CAL_W - 8, 0);\n                winrust_common::scene::beach::rope(dc, a.left, a.right, a.top, sc(mz(5)) as f32, crate::display_scale() * 0.8);\n            }\n        }\n"),
   ("            if today && taped {\n                crate::tape::ringed(dc, cell);", "            let hung = if today { crate::shore::Day::Today } else if (y, m, d) < (n.0, n.1, n.2) { crate::shore::Day::Past } else { crate::shore::Day::Next };\n            if sea {\n                crate::shore::tag(dc, cell, hung, picked == (y, m, d), hot(Act::CalDay(d)), mz(100) as f32 / 100.0);\n            } else if today && taped {\n                crate::tape::ringed(dc, cell);"),
   ("            let ink = if today && !taped { pal().bg }", "            let ink = if sea { if off && !today { rgb(176, 40, 30) } else { crate::shore::tag_ink(hung) } } else if today && !taped { pal().bg }"),
   ("                if today && taped { SelectObject(dc, f_semi); }\n                text(dc, &d.to_string(), cell, ink, DT_CENTER);", "                if today && taped || sea { SelectObject(dc, f_semi); }\n                text(dc, &d.to_string(), if sea { RECT { top: cell.top + sc(mz(9)), ..cell } } else { cell }, ink, DT_CENTER);"),
   ("if today || off { ink } else { pal().dim }, DT_CENTER);", "if today || off || sea { ink } else { pal().dim }, DT_CENTER);"),
   ("        if cal_tied() && taped {", "        if cal_tied() && sea {\n            // the turtle walks through the year\n            let s = crate::display_scale();\n            let (a, b) = (sc(30) as f32, sc(w - 30) as f32);\n            let done = crate::tape::year_done((n.0, n.1, n.2)) as f32 / 100.0;\n            crate::shore::slider(dc, a, b, a + (b - a) * done, sc(cy + CAL_H + 6) as f32, s);\n            SelectObject(dc, f_txt);\n            text(dc, &crate::fate::new_year((n.0, n.1, n.2)), r(16, cy + CAL_H + 18, w - 16, cy + CAL_H + 40), pal().dim, DT_CENTER);\n        } else if cal_tied() && taped {"))
# ---- volume and notifications
ed(T / "popups/vol_osd.rs",
   ("pub(super) fn osd_w() -> i32 { if crate::tape::dressed()", "pub(super) fn osd_w() -> i32 { if crate::shore::on() { 320 } else if crate::tape::dressed()"),
   ("#[derive(Clone, Copy, PartialEq, Eq)]\npub(super) enum OsdKind {", "/// Its height: the wave needs room to rise.\npub(super) fn osd_h() -> i32 { if crate::shore::on() { 104 } else { OSD_H } }\n\n#[derive(Clone, Copy, PartialEq, Eq)]\npub(super) enum OsdKind {"),
   ("(sc(osd_w()), sc(OSD_H));", "(sc(osd_w()), sc(osd_h()));"),
   ("    let layout = vol_osd_layout(w, h, display_scale());\n    SetBkMode(dc, TRANSPARENT as i32);\n\n    let f_glyph", "    if crate::shore::on() { return crate::shore::volume(dc, w, h, level, muted, glyph); }\n    let layout = vol_osd_layout(w, h, display_scale());\n    SetBkMode(dc, TRANSPARENT as i32);\n\n    let f_glyph"))
ed(T / "popups/note_card.rs",
   ("    place_tip(tw, sc(W), h, cx, 28);", "    place_tip(tw, sc(W), h + if crate::shore::on() { sc(crate::shore::POST) } else { 0 }, cx, 28);"),
   ("    fate::tint(dc, r);\n    let halo = crate::tape::on();\n    if halo {", "    let (halo, sea) = (crate::tape::on(), crate::shore::on());\n    let _wood = sea.then(scene::beach::wood);\n    if !sea { fate::tint(dc, r); }\n    if sea {\n        crate::shore::signpost(dc, r);\n    } else if halo {"),
   ("    if !halo { fate::cord(", "    if !halo && !sea { fate::cord("),
   ("d as f32 / 2.0, pal().hover, 1.0);", "d as f32 / 2.0, if sea { scene::beach::SEA } else { pal().hover }, 1.0);"),
   ("bottom: y + sc(15) + d }, pal().accent, DT_CENTER);", "bottom: y + sc(15) + d }, if sea { rgb(255, 255, 255) } else { pal().accent }, DT_CENTER);"),
   ("right: r.right - sc(if y == 0 { 76 } else { 18 }),", "right: r.right - sc(if sea { 44 } else if y == 0 { 76 } else { 18 }),"),
   ("right: r.right - sc(18), bottom: y + h - sc(FOOT) + sc(2) }", "right: r.right - sc(if sea { 44 } else { 18 }), bottom: y + h - sc(FOOT) + sc(2) }"),
   ("sc(W - LEFT - 18), DT_WORDBREAK", "sc(W - LEFT - if crate::shore::on() { 44 } else { 18 }), DT_WORDBREAK"),
   ("            let h = heights(dc,", "            let h: i32 = heights(dc,"),
   ("            on(\"note\", 0, sc(W), h, &|r| paint(dc, r));", "            on(\"note\", 0, sc(W), h + if crate::shore::on() { sc(crate::shore::POST) } else { 0 }, &|r| paint(dc, r));"),
   ("sc(super::super::vol_osd::osd_w()), sc(52),", "sc(super::super::vol_osd::osd_w()), sc(super::super::vol_osd::osd_h()),"))
ed(T / "popups/tip_wnd.rs", ("            if crate::tape::on() { liquid::cut_corners(sc(crate::tape::CUT) as f32); }\n", "            if crate::tape::on() { liquid::cut_corners(sc(crate::tape::CUT) as f32); }\n            if crate::shore::on() { liquid::cut_corners(-(sc(crate::shore::POST) as f32)); }\n"),
   ("sc(if card { 14 } else { 9 })", "sc(if card && crate::shore::on() { 0 } else if card { 14 } else { 9 })"))
ed(T / "liquid/surface.rs", ("    let c = CUT.replace(0.0);\n    if c > 0.0 {", "    let c = CUT.replace(0.0);\n    if c < 0.0 {\n        // a signpost: a point at the right, a notch at the left, and under it only its post\n        let s = crate::display_scale();\n        let (low, deep) = (h as f32 + c, crate::shore::POINT_W as f32 * s);\n        for y in 0..h {\n            let fy = y as f32 + 0.5;\n            let off = ((fy - low / 2.0).abs() / (low / 2.0)).min(1.0);\n            let (a, b) = if fy < low { ((1.0 - off) * 11.0 * s, w as f32 - 1.0 - deep * off) } else { (34.0 * s, 52.0 * s) };\n            for x in 0..w {\n                let fx = x as f32 + 0.5;\n                let k = (fx - a + 0.5).min(b - fx + 0.5).clamp(0.0, 1.0);\n                if k >= 1.0 { continue; }\n                let p = &mut frame[(y * w + x) as usize];\n                *p = (0..4).fold(0, |v, i| v | (((*p >> (8 * i) & 255) as f32 * k) as u32) << (8 * i));\n            }\n        }\n    }\n    if c > 0.0 {"))
# ---- Alt+Tab
sw = T / "switcher.rs"; k = KEEP / sw.relative_to(R); b = (k if k.exists() else sw).read_bytes().decode("utf-8"); assert b.count("tape::on()") == 9, b.count("tape::on()"); done[sw] = b.replace("tape::on()", "tape::rows()")
ed(T / "thumbs/icons.rs", ("crate::tape::on()", "crate::tape::rows()"))
ed(T / "main_tests.rs", ("tape::on()", "tape::rows()", 2))
ed(T / "thumbs/carousel.rs",
   ("const LEAN: f32 = 0.158; // tan 9 deg\n", "const LEAN: f32 = 0.158; // tan 9 deg\n/// On the beach the cards hang upright from a rope.\nfn lean() -> f32 { if crate::shore::on() { 0.0 } else { LEAN } }\n"),
   ("(1.0 + LEAN * CARD.1 / CARD.0)", "(1.0 + lean() * CARD.1 / CARD.0)"),
   ("        let (cx, cy) = (self.w as f32 / 2.0 + x * self.card.0 as f32, self.mid());\n        RECT {", "        let (cx, cy) = (self.w as f32 / 2.0 + x * self.card.0 as f32, self.mid());\n        let cy = if crate::shore::on() { self.rope(cx) + 15.0 * self.s + h / 2.0 } else { cy };\n        RECT {"),
   ("    fn mid(&self) -> f32 {", "    /// How high the rope hangs at `x`.\n    fn rope(&self, x: f32) -> f32 { let k = (x / self.w as f32).clamp(0.0, 1.0); self.h as f32 * 0.1 + self.sag() * 4.0 * k * (1.0 - k) }\n    fn sag(&self) -> f32 { (self.h as f32 * 0.085).round() }\n    fn mid(&self) -> f32 {"),
   ("    let off = h as f32 * LEAN;\n    let cos = 1.0 / (1.0 + LEAN * LEAN).sqrt();", "    let off = h as f32 * lean();\n    let cos = 1.0 / (1.0 + lean() * lean()).sqrt();"),
   ("    let p = pal();\n    Look {", "    let p = pal();\n    if crate::shore::on() {\n        return Look { card: o.card, s: o.s.max(1.0) * 1.7, ground: rgb3(p.bg), rim: [214.0, 200.0, 172.0], lit: [253.0, 243.0, 223.0] };\n    }\n    Look {"),
   ("    let star = HALO.with_borrow_mut(|h| {", "    let sea = crate::shore::on();\n    if sea { winrust_common::scene::beach::rope(c.dc, -8, c.w + 8, (o.rope(0.0)) as i32, o.sag(), 1.25 * o.s); }\n    let star = if sea { None } else { HALO.with_borrow_mut(|h| {"),
   ("        h.as_ref().map(|h| h.1.clone())\n    });\n", "        h.as_ref().map(|h| h.1.clone())\n    }) };\n"),
   ("        let pic = vec![0xFF80_4020u32; 300 * 170];\n        let px = leaning(", "        if crate::shore::on() { return; } // there they hang upright\n        let pic = vec![0xFF80_4020u32; 300 * 170];\n        let px = leaning("),
   ("    // the names under them\n", "    if sea {\n        // two pegs hold each of them, the nearer ones over the others\n        for &(d, i) in &order {\n            let (r, (k, _, seen)) = (o.rect(d), place(d));\n            if seen < 0.45 || o.wins.get(i).is_none() { continue; }\n            for x in [r.left as f32 + (r.right - r.left) as f32 * 0.12, r.right as f32 - (r.right - r.left) as f32 * 0.12] {\n                winrust_common::scene::beach::put(c.dc, crate::shore::ART, crate::shore::PIN, x, r.top as f32 + 1.0 * o.s, (0.75 + 0.55 * k) * o.s, 0.0);\n            }\n        }\n    }\n    // the names under them\n"),
   ("        round_on(c, pill, sc(7) as f32, pal().bg, 1.0);\n", "        if sea && !on { SelectObject(c.dc, of); DeleteObject(f); continue; }\n        if sea { winrust_common::scene::beach::plank(c.dc, pill, display_scale(), sc(6) as f32, false, 2); } else { round_on(c, pill, sc(7) as f32, pal().bg, 1.0); }\n"),
   ("        round_on(c, x, sc(5) as f32, if close_hot { 0x001C_2BC4 } else { pal().bg }, 1.0);", "        round_on(c, x, sc(5) as f32, if close_hot { 0x001C_2BC4 } else if sea { rgb(70, 40, 22) } else { pal().bg }, 1.0);"))
# ================================================================== the explorer
ed(E / "ui/paint.rs",
   ("    let tape = winrust_common::scene::tape::on();\n", f"    let tape = winrust_common::scene::tape::on();\n    let (sea, k100) = ({B}::on(), sc(100) as f32 / 100.0);\n"),
   ("    if tape {\n        // the stripes", f"    if sea {{\n        {B}::deep(dc, cr);\n    }} else if tape {{\n        // the stripes"),
   ("        let ink = mix(pal().dim, pal().text, ta.max(th));\n", f"        let ink = if sea && on {{ {B}::INK }} else {{ mix(pal().dim, pal().text, ta.max(th)) }};\n"),
   ("        if tape {\n            let k = sc(5);", f"        if sea && on && !pulled && !picked {{\n            {B}::mound(dc, rc(t.left - sc(5), t.top, t.right + sc(5), t.bottom + sc(3)), k100);\n        }} else if tape {{\n            let k = sc(5);"),
   ("        if ta > 0.01 && !scene && !tape {", "        if ta > 0.01 && !scene && !tape && !sea {"),
   ("            glow(dc, CLOSE + i as i32, c, if tape {", f"            if sea && on {{ if hot == CLOSE + i as i32 {{ fill(dc, c, {B}::SAND.active, sc(6)); }} }} else {{ glow(dc, CLOSE + i as i32, c, if tape {{"),
   ("sc(6), hot == CLOSE + i as i32);\n", "sc(6), hot == CLOSE + i as i32); }\n"),
   ("text(dc, \"\\u{E711}\", c, if tape { ink }", "text(dc, \"\\u{E711}\", c, if tape || sea && on { ink }"))
ed(E / "ui/list_draw.rs",
   ("            } else if bg != base { fill(dc, pill, bg, sc(10)); }\n            if sel {", f"            }} else if sel && focus && {B}::on() {{\n                {B}::wet(dc, pill, sc(100) as f32 / 100.0);\n            }} else if bg != base {{ fill(dc, pill, bg, sc(10)); }}\n            if sel && !(focus && {B}::on()) {{"),
   ("                text(dc, &shown, rc(x[0] + icon_x() + iw + sc(12), pill.top, x[1] - sc(8), pill.bottom), pal().text, DT_LEFT);", f"                // the turtle comes to the row the keyboard is on\n                let here = sel && focus && {B}::on() && cw[0] > sc(240) && SendMessageW(list, LVM_GETITEMSTATE, i, LVIS_FOCUSED as isize) as u32 & LVIS_FOCUSED != 0;\n                if here {{ {B}::turtle(dc, x[1] - sc(30), pill.bottom - sc(7), 0.62 * sc(100) as f32 / 100.0); }}\n                text(dc, &shown, rc(x[0] + icon_x() + iw + sc(12), pill.top, x[1] - sc(if here {{ 58 }} else {{ 8 }}), pill.bottom), pal().text, DT_LEFT);"))
ed(E / "ui/status.rs",
   ("    let ink = if scene { pal().text } else { pal().dim };\n    fill(dc, rc(0, strip.top, cr.right, strip.top + 1), if scene { pal().accent } else { pal().line }, 0); // hairline above the status line\n", f"    let sea = {B}::on();\n    if sea {{\n        // a shore along the lower edge, the water before it\n        fill(dc, strip, winrust_common::style::rgb(8, 45, 67), 0);\n        {B}::band(dc, rc(0, strip.top - sc(3), cr.right, strip.bottom), sc(60) as f32 / 100.0);\n    }}\n    let ink = if sea {{ {B}::INK }} else if scene {{ pal().text }} else {{ pal().dim }};\n    if !sea {{ fill(dc, rc(0, strip.top, cr.right, strip.top + 1), if scene {{ pal().accent }} else {{ pal().line }}, 0); }} // hairline above the status line\n"))
ed(E / "menu/draw.rs",
   ("    if red {\n        fill(dc, r, pal().accent, 0);\n", f"    let sea = lit && {B}::on();\n    if sea {{\n        let row = RECT {{ left: r.left + sc(PAD), top: r.top + 1, right: r.right - sc(PAD), bottom: r.bottom - 1 }};\n        {B}::wet(dc, row, sc(100) as f32 / 100.0);\n        if !e.sub && parts(e).1.is_empty() {{ {B}::turtle(dc, row.right - sc(24), row.bottom - sc(6), 0.58 * sc(100) as f32 / 100.0); }}\n    }} else if red {{\n        fill(dc, r, pal().accent, 0);\n"),
   ("else if red { 0x00FF_FFFF } else if tied { pal().accent } else { pal().dim }, DT_CENTER); }", "else if red || sea { 0x00FF_FFFF } else if tied { pal().accent } else { pal().dim }, DT_CENTER); }"),
   ("draw_text(dc, shortcut, sr, if red { pal().bg }", "draw_text(dc, shortcut, sr, if sea { pal().text } else if red { pal().bg }"))
for p in done:
    k = KEEP / p.relative_to(R)
    if not k.exists(): k.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, k)
for p, b in done.items(): p.write_bytes(b.encode("utf-8"))
for p, n in new.items(): shutil.copyfile(HERE / "beachmod" / n, p)
print("ok", len(done), len(new))