"""usage: apply_fate.py <WinRust source>  -  the bar's own windows on the thread of fate (scene=1)"""
import pathlib, shutil, sys

HERE = pathlib.Path(__file__).parent
R = pathlib.Path(sys.argv[1])
T = R / "plugins/topbar/src"
done = {}


def ed(path, *pairs):
    p = path if isinstance(path, pathlib.Path) else T / path
    k = HERE / "wr/keep3" / p.relative_to(R)  # as it was before this script; a second run starts from there again
    b = done[p] if p in done else (k if k.exists() else p).read_bytes().decode("utf-8")
    crlf = "\r\n" in b
    b = b.replace("\r\n", "\n")
    for old, new in pairs:
        n = b.count(old)
        assert n == 1, f"{p.name}: {n} times: {old[:90]!r}"
        b = b.replace(old, new)
    done[p] = b.replace("\n", "\r\n") if crlf else b


M = HERE / "fatemod"
new = {T / "fate.rs": "fate.rs", T / "fly/draw/mac/start_tied.rs": "start_tied.rs", T / "thumbs/hung.rs": "hung.rs", T / "popups/note_card.rs": "note_card.rs"}

# ---- names
ed("main.rs", ("mod liquid; // its Liquid Glass, drawn by rust-glass\n", "mod liquid; // its Liquid Glass, drawn by rust-glass\nmod fate; // the thread of fate its windows are tied with (scene=1)\n"))
ed("mac/mod.rs", ("pub(crate) use shapes::{field, fill_round, hair, wash};", "pub(crate) use shapes::{field, fill_round, hair, round_path, wash};"),
   ("use shapes::{argb, divider, magnifier, round_path, start_mark, windows_mark};", "use shapes::{argb, divider, magnifier, start_mark, windows_mark};"))
ed("mac/shapes.rs", ("pub(super) unsafe fn round_path(", "pub(crate) unsafe fn round_path("), ("if i18n::style::panel_cfg().no_glass() { pal().line }", "if i18n::style::panel_cfg().no_glass() || crate::fate::on() { pal().line }"))

# ---- Start: where things are
ed("fly/start/layout.rs",
   ("pub(in crate::fly) fn start_top() -> i32 { if show_start_search() { 66 } else { 14 } }",
    "pub(in crate::fly) fn start_top() -> i32 { if show_start_search() { if fate() { FATE_HEAD + 8 } else { 66 } } else { 14 } }"),
   ("else if crate::mac() { 500 } else { 560 } }", "else if crate::mac() && !crate::fate::on() { 500 } else { 560 } }"),
   ("if crate::mac() && QUERY.with_borrow(|q| q.is_empty()) { CAP_H } else { 0 } }", "if fate() { if fate_col() { FATE_PAD } else { 0 } } else if crate::mac() && QUERY.with_borrow(|q| q.is_empty()) { CAP_H } else { 0 } }"),
   ("""pub(in crate::fly) fn links() -> Vec<usize> {
    let mut v = i18n::style::start_links(i18n::style::glass_cfg().links);
""", """pub(in crate::fly) fn links() -> Vec<usize> {
    let mut v = i18n::style::start_links(i18n::style::glass_cfg().links);
    if fate() {
        v.truncate(2 * FATE_LINKS);
        return v;
    }
"""),
   ("pub(in crate::fly) fn list_right(w: i32) -> i32 { if links_on()", "pub(in crate::fly) fn list_right(w: i32) -> i32 { if fate_col() { w - FATE_SIDE } else if links_on()"),
   ("""    if crate::mac() {
        // as tall as its favourites""", """    if fate() {
        // five rows of tiles, or the three that there must be
        let top = FATE_HEAD + 8 + (if store_on() { 62 } else { 0 }) + FATE_PAD;
        return room.min(top + 5 * FATE_CELL + foot()).max(top + 3 * FATE_CELL + foot());
    }
    if crate::mac() {
        // as tall as its favourites"""),
   ("        return GRID_COLS * ((start_h() - list_y() - foot()) / GRID_H).max(1) as usize;", "        return cols() * ((start_h() - list_y() - foot()) / cell_h()).max(1) as usize;"),
   ("    crate::opt(crate::Opt::StartGrid) != 0 && QUERY.with_borrow(|q| q.is_empty())", "    (crate::opt(crate::Opt::StartGrid) != 0 || fate()) && QUERY.with_borrow(|q| q.is_empty())"),
   ("    if grid() { GRID_COLS } else { 1 }", "    if grid() { cols() } else { 1 }"),
   ("""        let (c, row, cw) = ((i % GRID_COLS) as i32, (i / GRID_COLS) as i32, (w - 24) / GRID_COLS as i32);
        return r(12 + c * cw, list_y() + row * GRID_H, 12 + (c + 1) * cw, list_y() + (row + 1) * GRID_H);""",
    """        let (n, h, right) = (cols(), cell_h(), if fate_col() { list_right(w) } else { w - 12 });
        let (c, row, cw) = ((i % n) as i32, (i / n) as i32, (right - 12) / n as i32);
        return r(12 + c * cw, list_y() + row * h, 12 + (c + 1) * cw, list_y() + (row + 1) * h);"""),
   ("// Shell objects stay on the thread that created them", """// ---- Start on the thread of fate (scene=1): a low header, the apps as tiles, the thread with the recent apps at the right

pub(in crate::fly) const FATE_HEAD: i32 = 64;
pub(in crate::fly) const FATE_SIDE: i32 = 204; // the thread's column
pub(in crate::fly) const FATE_COLS: usize = 4;
const FATE_CELL: i32 = 88;
const FATE_PAD: i32 = 10; // over the first row of tiles
const FATE_ROW: i32 = 44; // of the recent apps
const FATE_LINKS: usize = 5; // places in a row under them
const FATE_LINK_H: i32 = 34;

pub(in crate::fly) fn fate() -> bool { crate::start_mac() && crate::fate::on() }
/// Nothing is typed: the tiles and the thread are there.
pub(in crate::fly) fn fate_col() -> bool { fate() && QUERY.with_borrow(|q| q.is_empty()) }
pub(in crate::fly) fn cols() -> usize { if fate() { FATE_COLS } else { GRID_COLS } }
fn cell_h() -> i32 { if fate() { FATE_CELL } else { GRID_H } }

/// The apps on the thread: place in APPS, when it was used (0 = not known), newly installed. Takes the app list's lock.
pub(in crate::fly) fn recent_side() -> Vec<(usize, u64, bool)> {
    thread_local! { static LAST: RefCell<(u64, usize, Vec<(usize, u64, bool)>)> = const { RefCell::new((0, 0, Vec::new())) }; }
    let n = APPS.lock().unwrap().len();
    let ms = unsafe { now_ms() };
    if let Some(v) = LAST.with_borrow(|l| (ms.saturating_sub(l.0) < 400 && l.1 == n).then(|| l.2.clone())) {
        return v;
    }
    let want = i18n::style::glass_cfg().recent as usize;
    let mut v = Vec::new();
    if want > 0 {
        let apps = APPS.lock().unwrap();
        let born = BORN.lock().unwrap();
        let known: Vec<(usize, u64, u64, u32)> = apps
            .iter()
            .enumerate()
            .filter(|(_, a)| !a.is_group && !a.loose)
            .map(|(i, a)| {
                let name = if a.is_store { a.lower.clone() } else { std::path::Path::new(&a.path_str).file_stem().unwrap_or_default().to_string_lossy().to_lowercase() };
                (i, born.as_ref().and_then(|b| b.get(&a.path_str)).copied().unwrap_or(0), crate::last_used(&name), crate::uses(&name))
            })
            .collect();
        let now = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_secs());
        // what was used, the last first; only what is left of the thread goes to apps installed lately
        let mut order: Vec<(u64, usize)> = known.iter().filter(|k| k.2 > 0).map(|k| (k.2, k.0)).collect();
        order.sort_by(|a, b| b.cmp(a));
        let used = order.len();
        let (fresh, new) = pick_recent(&known, now, want);
        order.extend(fresh.into_iter().take(new).map(|i| (0, i)));
        // a pin and a shortcut of the same name are one app here
        let mut seen: Vec<&str> = vec![];
        for (at, (when, i)) in order.into_iter().enumerate() {
            let name = apps[i].lower.as_str();
            if v.len() < want && !seen.contains(&name) {
                seen.push(name);
                v.push((i, when, at >= used));
            }
        }
    }
    LAST.set((ms, n, v.clone()));
    v
}

/// The recent apps down the thread, and the places and tools at its lower end.
pub(in crate::fly) fn side_rects(w: i32, h: i32) -> Vec<(RECT, Act)> {
    let (top, bottom, links) = (list_y(), h - foot(), links());
    let rows = links.len().div_ceil(FATE_LINKS) as i32;
    let fit = ((bottom - top - rows * FATE_LINK_H) / FATE_ROW).max(0) as usize;
    let left = w - FATE_SIDE;
    let mut v: Vec<(RECT, Act)> = recent_side().into_iter().take(fit).enumerate().map(|(j, (i, ..))| (r(left + 8, top + FATE_ROW * j as i32, w - 10, top + FATE_ROW * (j as i32 + 1)), Act::Fav(i))).collect();
    v.extend(links.into_iter().enumerate().map(|(j, i)| {
        let (x, y) = (left + 30 + 33 * (j % FATE_LINKS) as i32, bottom - (rows - (j / FATE_LINKS) as i32) * FATE_LINK_H);
        (r(x, y, x + 33, y + FATE_LINK_H), Act::Link(i as u8))
    }));
    v
}

// Shell objects stay on the thread that created them"""))
ed("fly/start/mod.rs",
   ("pub(in crate::fly) use layout::{FOLDER_HALF_ICON, ", "pub(in crate::fly) use layout::{FATE_COLS, FATE_HEAD, FATE_SIDE, cols, fate, fate_col, recent_side, side_rects};\npub(in crate::fly) use layout::{FOLDER_HALF_ICON, "))
ed("fly/start/favorites.rs", ("    QUERY.with_borrow(|q| q.is_empty()) && fav_show()\n", "    QUERY.with_borrow(|q| q.is_empty()) && fav_show() && !super::layout::fate() // the tiles there start with them\n"))
ed("fly/start/filter.rs",
   ("    if !(crate::start_mac() && i18n::style::glass_cfg().favorites) || !QUERY.with_borrow(|q| q.is_empty()) {\n", "    if fate() || !(crate::start_mac() && i18n::style::glass_cfg().favorites) || !QUERY.with_borrow(|q| q.is_empty()) {\n"),
   ("    let recent = if start_mac { cfg.recent as usize } else { 0 };\n", "    let tied = fate(); // the favourites lead as tiles, the recent apps are beside them\n    let recent = if start_mac && !tied { cfg.recent as usize } else { 0 };\n"),
   ("crate::RECENT_GEN.load(Relaxed) << 9 | (recent as u64) << 2", "crate::RECENT_GEN.load(Relaxed) << 9 | (tied as u64) << 8 | (recent as u64) << 2"),
   ("    let tiles = if recent > 0 && q.is_empty() && cfg.favorites { favorites() } else { vec![] };\n", "    let tiles = if (recent > 0 || tied) && q.is_empty() && cfg.favorites { favorites() } else { vec![] };\n"),
   ("        let mut v = v;\n        if recent > 0 {\n", """        let mut v = v;
        let mut twice: Vec<&str> = vec![]; // names that are tiles already
        if tied && !tiles.is_empty() {
            v = tiles.clone();
            twice = v.iter().filter_map(|&i| apps.get(i).map(|a| a.lower.as_str())).collect();
        }
        if tied {
            seg = Seg { at: v.len(), n: 0, new: 0 };
        }
        if recent > 0 {
"""),
   ("filter(|&(n, i)| n < first || !apps[i].loose)", "filter(|&(n, i)| n < first || !apps[i].loose && !twice.contains(&apps[i].lower.as_str()))"))
ed("fly/layout.rs",
   ("if show_start_search() { v.push((r(w - 58, 24, w - 26, 52), Act::Keyboard)); }", "if show_start_search() { v.push((if fate() { r(w - 50, 18, w - 22, 46) } else { r(w - 58, 24, w - 26, 52) }, Act::Keyboard)); }"),
   ("                if links_on() {\n                    let top = fav_y()", "                if fate_col() {\n                    v.extend(side_rects(w, h));\n                }\n                if links_on() {\n                    let top = fav_y()"))
ed("fly/start_bar.rs", ("        let right = if links_on() { list_right(w) + 3 }", "        let right = if fate_col() { list_right(w) + 7 } else if links_on() { list_right(w) + 3 }"))
ed("fly/wheel.rs", ("let st = (if grid() { GRID_COLS } else { 2 })", "let st = (if grid() { cols() } else { 2 })"))
ed("fly/wnd_mouse.rs", ("let st = if grid() { GRID_COLS } else { 2 };", "let st = if grid() { cols() } else { 2 };"))

# ---- Start: how it looks
ed("fly/draw/mac/mod.rs", ("mod start;\n", "mod start;\nmod start_tied; // the same on the thread of fate\n"))
ed("fly/draw/mac/start.rs",
   ("    let q = QUERY.with_borrow(|q| q.clone());\n    if show_start_search() {\n", """    let q = QUERY.with_borrow(|q| q.clone());
    let tied = fate();
    if tied && show_start_search() {
        let key = rs.iter().copied().find(|(_, a)| *a == Act::Keyboard).map(|(kr, ka)| (kr, hot(ka)));
        super::start_tied::head(dc, w, &q, key, f_gs);
        SelectObject(dc, f_txt);
    } else if show_start_search() {
"""),
   ("    if cap_h() > 0 && !f.is_empty() {\n", "    if cap_h() > 0 && !f.is_empty() && !tied {\n"),
   ("    let apps = APPS.lock().unwrap();\n    let open_group", """    if fate_col() {
        super::start_tied::tiles(dc, &rs, &f, hot, f_small);
        super::start_tied::side(dc, w, h, &rs, hot, [f_txt, f_small]);
    }
    let apps = APPS.lock().unwrap();
    let open_group"""),
   ("    for (rc, a) in &rs {\n        let Act::App(i) = *a else { continue };\n", "    for (rc, a) in rs.iter().filter(|_| !fate_col()) {\n        let Act::App(i) = *a else { continue };\n"),
   ("        if chosen {\n            fill(dc, rc, mix(pal().accent, white, 0.25 * pulse), sc(12));\n", "        if chosen && tied {\n            crate::fate::row(dc, rc, sc(10), pal().accent);\n        } else if chosen {\n            fill(dc, rc, mix(pal().accent, white, 0.25 * pulse), sc(12));\n"),
   ("        let ink = |c: u32| if chosen { white } else { c };\n", "        let ink = |c: u32| if chosen && tied { crate::fate::ink() } else if chosen { white } else { c };\n"),
   ("            Some(p) => power_face(p).1.to_string(),\n            None => String::new(),\n", "            Some(p) => power_face(p).1.to_string(),\n            None if tied => rs.iter().find_map(|(_, a)| if let Act::Link(i) = *a { hot(*a).then(|| super::start_tied::link_name(i)) } else { None }).unwrap_or_default(),\n            None => String::new(),\n"),
   # menus
   ("            let lit = hot(*a) || hot(Act::MenuClose(i));\n            if lit {\n", "            let lit = hot(*a) || hot(Act::MenuClose(i));\n            if lit && tied {\n                crate::fate::row(dc, rc, sc(8), if it.danger { BAD } else { pal().accent });\n            } else if lit {\n"),
   ("            let ink = |c: u32| if lit { rgb(255, 255, 255) } else { c };\n", "            let ink = |c: u32| if lit && tied { if it.danger { mix(BAD, rgb(255, 255, 255), 0.5) } else { crate::fate::ink() } } else if lit { rgb(255, 255, 255) } else { c };\n"),
   ("                let dim = if lit { mix(", "                let dim = if lit && !tied { mix("),
   ("}, if lit { mix(rgb(255, 255, 255), pal().accent, 0.25) } else { pal().dim }, DT_RIGHT);", "}, if lit && !tied { mix(rgb(255, 255, 255), pal().accent, 0.25) } else { pal().dim }, DT_RIGHT);"),
   ("    MITEMS.with_borrow(|items| {\n        let checks", "    let tied = crate::fate::on();\n    MITEMS.with_borrow(|items| {\n        let checks"))

# ---- quick settings
ed("fly/draw/mac/quick.rs",
   ("    let badge = |rc: RECT, on: bool, over: bool| {\n        if on {\n", """    let tied = crate::fate::on();
    let badge = |rc: RECT, on: bool, over: bool| {
        if tied {
            // dark, and what is on is ringed by the thread
            let (x, y, d) = (rc.left as f32, rc.top as f32, (rc.right - rc.left) as f32);
            crate::mac::fill_round(dc, x, y, d, d, d / 2.0, if over { mix(pal().hover, pal().text, 0.1) } else { pal().hover }, 1.0);
            if on {
                let s = crate::display_scale();
                crate::fate::ring(dc, x + d / 2.0, y + d / 2.0, d / 2.0 - s, s);
            }
        } else if on {
"""),
   ("        let ink = if on { on_accent() } else { pal().text };\n        let icon", "        let ink = if on && !tied { on_accent() } else if tied && !on { mix(pal().text, pal().dim, 0.5) } else { pal().text };\n        let icon"),
   ("let faint = mix(ink, if on { pal().accent } else if light", "let faint = mix(ink, if tied { pal().hover } else if on { pal().accent } else if light"),
   ("            wash(dc, full, if up { 0.22 } else if over { 0.14 } else { 0.09 }, sc(20));\n", "            wash(dc, full, if up { 0.22 } else if over { if tied { 0.07 } else { 0.14 } } else if tied { 0.0 } else { 0.09 }, sc(20));\n"),
   ("        let (cw, kd) = ((c.right - c.left) as f32, (c.bottom - c.top) as f32);\n        wash(", """        let (cw, kd) = ((c.right - c.left) as f32, (c.bottom - c.top) as f32);
        if tied {
            let (x, mid) = (c.left as f32, ((c.top + c.bottom) / 2) as f32);
            crate::fate::slider(dc, x, c.right as f32, x + kd / 2.0 + (cw - kd) * frac.clamp(0.0, 1.0), mid, crate::display_scale());
            return;
        }
        wash("""))
ed("fly/draw.rs", ("glass_radius(k), crate::liquid::Mat::Panel, false);\n", "glass_radius(k), crate::liquid::Mat::Panel, false);\n        if crate::fate::on() { crate::fate::tint(dc, cr); }\n"), ("    let (l, rr, m, th) = (rc.left + sc(10), rc.right - sc(10 + SL_PCT_W), (rc.top + rc.bottom) / 2, sc(3));\n", """    let (l, rr, m, th) = (rc.left + sc(10), rc.right - sc(10 + SL_PCT_W), (rc.top + rc.bottom) / 2, sc(3));
    if crate::fate::on() {
        crate::fate::slider(dc, l as f32, rr as f32, l as f32 + (rr - l) as f32 * frac.clamp(0.0, 1.0), m as f32, crate::display_scale());
        return;
    }
"""))

# ---- the calendar
ed("fly/cal_clock.rs", ("""pub(super) fn cal_metrics() -> CalMetrics {
    cal_metrics_for(""", """/// The thread under the month and what it says, with scene=1.
pub(super) const CAL_TIE: i32 = 46;

pub(super) fn cal_metrics() -> CalMetrics {
    let mut m = cal_metrics_plain();
    if cal_tied() {
        m.rem_y += CAL_TIE;
        m.note_y += CAL_TIE;
        m.total_h += CAL_TIE;
    }
    m
}

/// The month is tied up from below; not in the island, where it is alone.
pub(super) fn cal_tied() -> bool { crate::fate::on() && !CAL_MINI.get() }

fn cal_metrics_plain() -> CalMetrics {
    cal_metrics_for("""))
ed("fly/draw/pages/cal.rs",
   ("            let round = sc(mz(18));\n", "            let round = sc(mz(if crate::fate::on() { 14 } else { 18 })); // square there\n"),
   ("        if !cm.show_rem && !cm.show_notifs {\n            return;\n        }\n", """        if cal_tied() {
            let (y, s) = (cy + CAL_H, crate::display_scale());
            crate::fate::tied(dc, sc(20) as f32, sc(w - 20) as f32, sc(y + 6) as f32, 1, s);
            SelectObject(dc, f_txt);
            text(dc, &crate::fate::new_year((n.0, n.1, n.2)), r(16, y + 20, w - 16, y + 41), pal().dim, DT_CENTER);
        }
        if !cm.show_rem && !cm.show_notifs {
            return;
        }
"""))

# ---- volume
ed("popups/vol_osd.rs",
   ("pub(super) const OSD_H: i32 = 52;\n", "pub(super) const OSD_H: i32 = 52;\n/// Its width: longer when the level is a thread.\npub(super) fn osd_w() -> i32 { if crate::fate::on() { 300 } else { OSD_W } }\n"),
   ("    let (w, h) = (sc(OSD_W), sc(OSD_H));\n    if mac() {", "    let (w, h) = (sc(osd_w()), sc(OSD_H));\n    if mac() {"),
   ("    set_tip_transparent(tw, true);\n    let (w, h)", "    set_tip_transparent(tw, true);\n    note_card::forget();\n    let (w, h)"),
   ("    let track_bg = mix(pal().bg, pal().text, if style().light() { 0.20 } else { 0.22 });\n    fill(dc, layout.track, track_bg, layout.track_h);\n", """    let track_bg = mix(pal().bg, pal().text, if style().light() { 0.20 } else { 0.22 });
    let tied = crate::fate::on();
    if tied {
        paint_wave(dc, layout.track, if muted { 0 } else { level });
    } else {
        fill(dc, layout.track, track_bg, layout.track_h);
    }
"""),
   ("    if fw > 0 {\n        fill(dc, RECT { right: layout.track.left + fw", "    if fw > 0 && !tied {\n        fill(dc, RECT { right: layout.track.left + fw"),
   ("unsafe fn paint_vol_osd_content(", """/// The level as the thread: it waves the more the louder it is, and lies still beyond it.
unsafe fn paint_wave(dc: HDC, track: RECT, level: i32) {
    let (s, k) = (display_scale(), level.clamp(0, 100) as f32 / 100.0);
    let (x0, x1, y) = (track.left as f32, track.right as f32, (track.top + track.bottom) as f32 / 2.0);
    let x = x0 + (x1 - x0) * k;
    if x < x1 {
        crate::fate::plain(dc, &[(x, y), (x1, y)], s, pal().line);
    }
    if level > 0 {
        crate::fate::cord(dc, &crate::fate::wave(x0, x.max(x0 + s), y, (1.5 + 9.0 * k) * s, 30.0 * s, level as f32 * 0.45), s);
    }
}

#[cfg(test)]
pub(super) unsafe fn paint_level(dc: HDC, w: i32, h: i32, level: i32) {
    paint_vol_osd_content(dc, w, h, OsdKind::Brightness(level));
    if !crate::fate::on() {
        paint_wave(dc, vol_osd_layout(w, h, display_scale()).track, level);
    }
}

unsafe fn paint_vol_osd_content("""),
   ("        liquid::base(hwnd, bits, r.right, r.bottom, sc(16), liquid::Mat::Panel, false);\n        paint_vol_osd_content", "        liquid::base(hwnd, bits, r.right, r.bottom, if crate::fate::on() { r.bottom / 2 } else { sc(16) }, liquid::Mat::Panel, false);\n        if crate::fate::on() { crate::fate::tint(dc, r); }\n        paint_vol_osd_content"))

# ---- notifications
ed("popups.rs",
   ("mod notice;\nmod notice_draw;\n", "mod note_card; // new notifications on the thread of fate\nmod notice;\nmod notice_draw;\n"),
   ("pub(crate) use notice::{pointer_on_tip, repaint_tip};\n", "pub(crate) use note_card::show_notes;\npub(crate) use notice::{pointer_on_tip, repaint_tip};\n"),
   ("    liquid::forget(tw);\n    TIP_OSD.set(None);\n    set_tip_transparent(tw, false);\n    shot::forget_notice();", "    liquid::forget(tw);\n    note_card::forget();\n    TIP_OSD.set(None);\n    set_tip_transparent(tw, false);\n    shot::forget_notice();"),
   ("    if TIP_OSD.replace(None).is_some() {\n", "    if TIP_OSD.replace(None).is_some() | note_card::shown() {\n"),
   ("    set_tip_transparent(tw, false);\n    let (dc, f) = (GetDC(tw), tip_font());\n    let of = SelectObject(dc, f);\n    let geo", "    note_card::forget();\n    set_tip_transparent(tw, false);\n    let (dc, f) = (GetDC(tw), tip_font());\n    let of = SelectObject(dc, f);\n    let geo"))
ed("popups/tip_wnd.rs", ("        liquid::base(hwnd, bits, r.right, r.bottom, sc(9), liquid::Mat::Label, false);\n        if shot::notice_on() {\n", """        let card = note_card::shown() && !shot::notice_on();
        let _frame = card.then(|| liquid::frame(dc, bits, r.right, r.bottom));
        liquid::base(hwnd, bits, r.right, r.bottom, sc(if card { 14 } else { 9 }), if card { liquid::Mat::Panel } else { liquid::Mat::Label }, false);
        if card {
            note_card::paint(dc, r);
        } else if shot::notice_on() {
"""),
   ("        liquid::present(hwnd, dc, bits, r.right, r.bottom);\n", "        drop(_frame);\n        liquid::present(hwnd, dc, bits, r.right, r.bottom);\n"))
ed("bar_proc.rs", ("""                if !text.is_empty() && show_tip(text, tip_cx(&bar_layout(hwnd), CLOCK), false) {
""", """                let cx = tip_cx(&bar_layout(hwnd), CLOCK);
                let shown = if fate::on() { popups::show_notes(fresh.iter().map(|n| (n.app.clone(), n.text.clone())).collect(), cx) } else { !text.is_empty() && show_tip(text, cx, false) };
                if shown {
"""))

# ---- Alt+Tab
ed("thumbs/mod.rs", ("mod dirty;\nmod icons;\n", "mod dirty;\npub(crate) mod hung; // Alt+Tab on the thread of fate\nmod icons;\n"))
ed("preview_material.rs", ("    pub(super) unsafe fn opaque(&self, r: RECT, radius: i32) {\n", """    /// How much of each pixel is seen, white = all of it; None when DWM shows no transparency.
    pub(super) fn mask(&self) -> Option<HDC> { self.buffers.as_ref().unwrap().coverage.as_ref().map(|c| c.dc) }

    pub(super) unsafe fn opaque(&self, r: RECT, radius: i32) {
"""))
ed("switcher.rs",
   ("        if old != new { invalidate_sw_cards(sw, &[Some(old), Some(new)]); }\n", "        if old != new { if fate::on() { swing(sw, false); } else { invalidate_sw_cards(sw, &[Some(old), Some(new)]); } }\n"),
   ("    let k = if opt(Opt::BigAltTab) != 0 { 5 } else { 3 }; // halves", """    if fate::on() {
        let (w, h, cards) = thumbs::hung::lay(wins.len(), SW.with_borrow(|(_, i)| *i), scr, sch);
        SW_CARDS.with_borrow_mut(|(_, ids)| thumbs::unregister(sw, ids));
        SetWindowRgn(sw, null_mut(), 1);
        let (x, y) = (mon.left + (scr - w) / 2, mon.top + (sch - h) / 2);
        SetWindowPos(sw, HWND_TOPMOST, x, y, w, h, SWP_NOACTIVATE | SWP_SHOWWINDOW);
        let under = thumbs::card_at(&cards, pt.0 - x, pt.1 - y);
        SW_CARDS.set((cards, wins.iter().map(|_| None).collect()));
        switcher_hover::reset(sw, under);
        load::start(sw);
        return;
    }
    let k = if opt(Opt::BigAltTab) != 0 { 5 } else { 3 }; // halves"""),
   ("/// Request a normal close without", """/// Another card is chosen: the thread sags under that one now. The window stays as large as it is.
pub(super) unsafe fn swing(sw: HWND, by_pointer: bool) {
    let mon = SW_MON.get();
    let (n, sel) = SW.with_borrow(|(v, i)| (v.len(), *i));
    let (.., cards) = thumbs::hung::lay(n, sel, mon.right - mon.left, mon.bottom - mon.top);
    let (pt, mut wr) = (cursor(), zeroed::<RECT>());
    GetWindowRect(sw, &mut wr);
    let under = thumbs::card_at(&cards, pt.0 - wr.left, pt.1 - wr.top);
    SW_CARDS.with_borrow_mut(|(r, ids)| {
        thumbs::hung::refit(ids, &cards);
        *r = cards;
    });
    // the cards moved, not the pointer: what is under it now was not picked by it
    SW_HOVER.set(under.filter(|_| by_pointer));
    if !by_pointer { SW_PT.set(Some(pt)); }
    switcher_hover::reset(sw, under);
    InvalidateRect(sw, null(), 0);
    UpdateWindow(sw);
}

/// Request a normal close without"""),
   ("        WM_PAINT => SW.with_borrow(", "        WM_PAINT if fate::on() => SW.with_borrow(|(v, sel)| SW_CARDS.with_borrow(|(_, ids)| thumbs::hung::paint(hwnd, v, ids, *sel, SW_HOVER.get()))),\n        WM_PAINT => SW.with_borrow("),
   ("        let c = thumbs::close_rect(&r[k]);\n", "        let c = if fate::on() { thumbs::hung::close_rect(&r[k]) } else { thumbs::close_rect(&r[k]) };\n"))
ed("thumbs/icons.rs", ("fit_thumbnail(preview_area_with(r, false), src)", "fit_thumbnail(super::hung::area_for(host, r), src)"))
ed("switcher_hover.rs", ("    if old != k {\n        invalidate_sw_cards(sw, &[Some(old), Some(k)]);\n", "    if old != k && fate::on() {\n        swing(sw, true);\n    } else if old != k {\n        invalidate_sw_cards(sw, &[Some(old), Some(k)]);\n"))

# ---- the tests, on a PC where scene=1
ed("fly/tests.rs",
   ("        assert_eq!(compact_h, CAL_CLOCK_H + CAL_H);", "        let tie = if cal_tied() { CAL_TIE } else { 0 };\n        assert_eq!(compact_h, CAL_CLOCK_H + CAL_H + tie);"),
   ("assert_eq!(size(Kind::Cal).1, CAL_CLOCK_H + CAL_H + REM_H);", "assert_eq!(size(Kind::Cal).1, CAL_CLOCK_H + CAL_H + tie + REM_H);"))
ed("main_tests.rs", ("            alt_tab(false);\n\n            let close", "            alt_tab(false);\n            SW_PT.set(None); // the pointer moves on to the close box\n\n            let close"), ("|(cards, _)| thumbs::close_rect(&cards[0]));", "|(cards, _)| if fate::on() { thumbs::hung::close_rect(&cards[0]) } else { thumbs::close_rect(&cards[0]) });"))

# ---- looking at it without the bar
ed("startup.rs", ("""match p.as_str() { "wifi" =>""", """match p.as_str() { "cal" => fly::Kind::Cal, "wifi" =>"""))

# ---- the explorer's right-click menu
ed(R / "plugins/rust-explorer/src/menu/draw.rs",
   ("    if di.itemState & ODS_SELECTED != 0 && !e.off {\n        fill(", """    let lit = di.itemState & ODS_SELECTED != 0 && !e.off;
    let tied = lit && winrust_common::scene::on();
    if tied {
        // the thread of fate: a breath of the accent and a mark of it at the left
        let row = RECT { left: r.left + sc(PAD), top: r.top, right: r.right - sc(PAD), bottom: r.bottom };
        fill(dc, row, winrust_common::style::mix(pal().bg, pal().accent, 0.18), hover_r());
        let air = (r.bottom - r.top) / 5;
        fill(dc, RECT { left: row.left, top: row.top + air, right: row.left + sc(3), bottom: row.bottom - air }, pal().accent, sc(3));
    } else if lit {
        fill("""),
   ("    else { text(dc, e.glyph, icon, if e.off { ink } else { pal().dim }, DT_CENTER); }", "    else { text(dc, e.glyph, icon, if e.off { ink } else if tied { pal().accent } else { pal().dim }, DT_CENTER); }"),
   ("if e.off { ink } else if disabled { pal().dim } else { pal().text }, DT_END_ELLIPSIS | prefix);", "if e.off { ink } else if disabled { pal().dim } else if tied { winrust_common::style::mix(pal().accent, 0x00FF_FFFF, 0.6) } else { pal().text }, DT_END_ELLIPSIS | prefix);"))

keep = HERE / "wr/keep3"
for p in done:
    k = keep / p.relative_to(R)
    if not k.exists():
        k.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, k)
for p, b in done.items():
    p.write_bytes(b.encode("utf-8"))
for p, n in new.items():
    shutil.copyfile(M / n, p)
print("ok", len(done), "changed,", len(new), "new")
