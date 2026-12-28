//! Start on the thread of fate: a low evening header with the greeting and the search field, the apps as tiles, and at the
//! right the thread with a bead for each app opened lately. A typed search shows the usual list under the same header.

use super::*;
use crate::fate;
use winrust_common::scene;

fn solid(c: u32) -> u32 {
    0xFF00_0000 | (c & 255) << 16 | (c & 0xFF00) | (c >> 16 & 255)
}

pub(super) unsafe fn head(dc: HDC, w: i32, q: &str, key: Option<(RECT, bool)>, f_gs: HFONT) {
    let s = crate::display_scale();
    let white = rgb(255, 255, 255);
    scene::dusk(dc, r(0, 0, w, FATE_HEAD), s);
    let y = sc(FATE_HEAD);
    fill(dc, RECT { left: 0, top: y, right: sc(w), bottom: y + sc(1).max(1) }, pal().accent, 0);
    let (big, mid) = (CreateFontW(-sc(19), 0, 0, 0, 600, 0, 0, 0, 1, 0, 0, 5, 0, wide(ui_face()).as_ptr()), CreateFontW(-sc(15), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, wide(ui_face()).as_ptr()));
    let glass = CreateFontW(-sc(14), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, wide(winrust_common::style::icon_face()).as_ptr());
    let old = SelectObject(dc, big);
    text(dc, fate::greeting(crate::display_now().wHour), r(20, 14, 194, 50), white, DT_LEFT);
    let field = r(200, 15, w - 16, 49);
    crate::mac::fill_round(dc, field.left as f32, field.top as f32, (field.right - field.left) as f32, (field.bottom - field.top) as f32, sc(10) as f32, pal().bg, 0.8);
    fill_outline_alpha(dc, field, 0, solid(pal().line), s.max(1.0), sc(20));
    SelectObject(dc, glass);
    text(dc, "\u{E721}", r(208, 15, 234, 49), pal().dim, DT_CENTER);
    SelectObject(dc, mid);
    let line = r(240, 15, w - 56, 49);
    if !ime::paint(dc, q, line) {
        text(dc, t!("Поиск приложений", "Search apps", ar: "البحث في التطبيقات", ja: "アプリを検索", pt: "Pesquisar apps", zh: "搜索应用", es: "Buscar aplicaciones", tw: "搜尋應用程式", uk: "Пошук програм", fr: "Rechercher des applications", de: "Apps suchen", tr: "Uygulama ara"), line, pal().dim, DT_LEFT);
    }
    if let Some((kr, over)) = key {
        crate::mac::wash(dc, kr, if over { 0.1 } else { 0.0 }, sc(8));
        SelectObject(dc, f_gs);
        text(dc, "\u{E765}", kr, if over { pal().text } else { pal().dim }, DT_CENTER);
    }
    SelectObject(dc, old);
    for f in [big, mid, glass] {
        DeleteObject(f);
    }
}

unsafe fn app_icon(path: &[u16], n: i32) -> HICON {
    ICONS.with_borrow_mut(|m| *m.entry(path.to_vec()).or_insert_with(|| lnk_icon_at(path, n.max(sc(48)).max(icon_px()))))
}

/// The apps as tiles; `f`: the list the rows of `rs` count in.
pub(super) unsafe fn tiles(dc: HDC, rs: &[(RECT, Act)], f: &[usize], hot: &dyn Fn(Act) -> bool, f_small: HFONT) {
    let s = crate::display_scale();
    let (sel, picked) = (SEL.get(), CHOSEN.get());
    let open = OPEN_GROUP.lock().unwrap().clone();
    // what is needed of each app, so the list is not held while icons are read
    let shown: Vec<(RECT, Act, usize, String, Vec<u16>, bool, bool)> = {
        let apps = APPS.lock().unwrap();
        rs.iter()
            .filter_map(|&(rc, a)| {
                let Act::App(i) = a else { return None };
                let app = apps.get(*f.get(i)?)?;
                Some((rc, a, i, app.name.clone(), app.path.clone(), app.path_str.starts_with(GROUP), is_open_folder_child(app, &open)))
            })
            .collect()
    };
    let favs = SEG.get().at;
    SelectObject(dc, f_small);
    for (rc, a, i, name, path, folder, inside) in shown {
        if i > 0 && i == favs && favs % FATE_COLS == 0 && i > SCROLL.get() {
            // the pinned and the most used ones end here
            fill(dc, RECT { left: rc.left + sc(8), top: rc.top, right: rc.left + (rc.right - rc.left) * FATE_COLS as i32 - sc(8), bottom: rc.top + sc(1).max(1) }, crate::mac::hair(), 0);
        }
        let cell = RECT { left: rc.left + sc(2), top: rc.top + sc(3), right: rc.right - sc(2), bottom: rc.bottom - sc(2) };
        crate::mac::wash(dc, cell, if hot(a) { 0.08 } else if inside { 0.04 } else { 0.0 }, sc(12));
        if picked && i == sel {
            fate::frame(dc, cell, sc(12) as f32, s, true);
        }
        let n = sc(40);
        let (x, y) = ((rc.left + rc.right - n) / 2, rc.top + sc(9));
        if folder {
            scene::draw_folder(dc, x, y, n, 255);
        } else {
            let ic = app_icon(&path, n);
            if !ic.is_null() {
                crate::mac::draw_icon(dc, ic, x as f32, y as f32, n as f32, 0.0);
            }
        }
        let under = RECT { left: rc.left + sc(4), top: rc.top + sc(52), right: rc.right - sc(4), bottom: rc.bottom };
        winrust_common::dwrite::draw_text(dc, &name, under, if hot(a) || picked && i == sel { pal().text } else { mix(pal().text, pal().dim, 0.25) }, DT_CENTER | DT_WORDBREAK | DT_NOPREFIX | DT_END_ELLIPSIS | 0x2000 /* DT_EDITCONTROL: no half line */);
    }
}

/// The thread at the right with the apps opened lately on it, and the places and tools under them.
pub(super) unsafe fn side(dc: HDC, w: i32, h: i32, rs: &[(RECT, Act)], hot: &dyn Fn(Act) -> bool, [f_txt, f_small]: [HFONT; 2]) {
    let s = crate::display_scale();
    let x = sc(w - FATE_SIDE + 17) as f32;
    fate::cord(dc, &[(x, sc(if show_start_search() { FATE_HEAD } else { 0 }) as f32), (x, sc(h - 64) as f32)], s);
    let t = crate::display_now();
    let now = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_secs());
    let midnight = now - (t.wHour as u64 * 3600 + t.wMinute as u64 * 60 + t.wSecond as u64).min(now);
    let lately = recent_side();
    let named: Vec<(String, Vec<u16>)> = {
        let apps = APPS.lock().unwrap();
        lately.iter().map(|l| apps.get(l.0).map_or_else(Default::default, |a| (a.name.clone(), a.path.clone()))).collect()
    };
    let f_link = CreateFontW(-sc(15), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, wide(winrust_common::style::icon_face()).as_ptr());
    for &(rc, a) in rs {
        match a {
            Act::Fav(ai) => {
                let Some(n) = lately.iter().position(|l| l.0 == ai) else { continue };
                let (over, mid) = (hot(a), (rc.top + rc.bottom) / 2);
                let left = x as i32 + sc(11);
                crate::mac::wash(dc, RECT { left, top: rc.top + sc(2), bottom: rc.bottom - sc(2), ..rc }, if over { 0.08 } else { 0.0 }, sc(10));
                fate::bead(dc, x, mid as f32, s, over);
                let ic = app_icon(&named[n].1, sc(28));
                if !ic.is_null() {
                    crate::mac::draw_icon(dc, ic, (left + sc(6)) as f32, (mid - sc(14)) as f32, sc(28) as f32, 0.0);
                }
                let line = RECT { left: left + sc(42), top: mid - sc(18), right: rc.right - sc(4), bottom: mid + sc(1) };
                SelectObject(dc, f_txt);
                text(dc, &named[n].0, line, pal().text, DT_LEFT);
                SelectObject(dc, f_small);
                let when = if lately[n].2 { t!("Новое", "New", ar: "جديد", tw: "新增", zh: "新增", es: "Nuevo", uk: "Нове", fr: "Nouveau", de: "Neu", tr: "Yeni").to_string() } else { fate::ago(lately[n].1, now, midnight) };
                text(dc, &when, RECT { top: mid, bottom: mid + sc(18), ..line }, if lately[n].2 { pal().accent } else { pal().dim }, DT_LEFT);
            }
            Act::Link(i) => {
                let Some(link) = i18n::style::START_LINKS.get(i as usize) else { continue };
                crate::mac::wash(dc, rc, if hot(a) { 0.1 } else { 0.0 }, sc(9));
                SelectObject(dc, f_link);
                text(dc, link.0, rc, if hot(a) { pal().accent } else { mix(pal().text, pal().dim, 0.6) }, DT_CENTER);
            }
            _ => {}
        }
    }
    SelectObject(dc, f_txt);
    DeleteObject(f_link);
}

/// The name of a place at the right, which is only a symbol there: Start's foot says it while it is pointed at.
pub(super) fn link_name(i: u8) -> String {
    let Some(&(_, ru, en, ja, pt, zh, _)) = i18n::style::START_LINKS.get(i as usize) else { return String::new() };
    winrust_common::tables::extra(en, t!(ru, en, ja: ja, pt: pt, zh: zh)).to_string()
}
