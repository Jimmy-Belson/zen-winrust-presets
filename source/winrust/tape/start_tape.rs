//! Start as a cassette: the search on a paper label with its stripes, the apps as tiles below, and at the right the ones
//! opened lately, listed and numbered like the songs of a side.

use super::*;
use super::start_tied::app_icon;
use crate::fate;
use winrust_common::scene::tape::{self, CREAM, INK, PAPER, RED, SUN};

const LABEL: i32 = 50; // the paper; the stripes fill the rest of the header

pub(super) unsafe fn head(dc: HDC, w: i32, q: &str, key: Option<(RECT, bool)>, f_gs: HFONT) {
    fill(dc, r(1, 1, w - 1, LABEL), CREAM, 0);
    tape::stripes(dc, r(1, LABEL, w - 1, FATE_HEAD));
    let big = CreateFontW(-sc(17), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, wide(ui_face()).as_ptr());
    let glass = CreateFontW(-sc(17), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, wide(winrust_common::style::icon_face()).as_ptr());
    let old = SelectObject(dc, glass);
    let _paper = tape::paper();
    text(dc, "\u{E721}", r(18, 8, 46, 42), INK, DT_CENTER);
    SelectObject(dc, big);
    let line = r(54, 8, w - 60, 42);
    if !ime::paint(dc, q, line) {
        text(dc, t!("Поиск приложений", "Search apps", ar: "البحث في التطبيقات", ja: "アプリを検索", pt: "Pesquisar apps", zh: "搜索应用", es: "Buscar aplicaciones", tw: "搜尋應用程式", uk: "Пошук програм", fr: "Rechercher des applications", de: "Apps suchen", tr: "Uygulama ara"), line, PAPER.dim, DT_LEFT);
    }
    fill(dc, r(20, 43, w - 20, 44), PAPER.line, 0);
    if let Some((kr, over)) = key {
        let kr = RECT { top: sc(11), bottom: sc(39), ..kr };
        crate::mac::wash(dc, kr, if over { 0.12 } else { 0.0 }, sc(6));
        SelectObject(dc, f_gs);
        text(dc, "\u{E765}", kr, if over { INK } else { PAPER.dim }, DT_CENTER);
    }
    SelectObject(dc, old);
    DeleteObject(big);
    DeleteObject(glass);
}

/// The list at the right, and the places and tools under it.
pub(super) unsafe fn side(dc: HDC, w: i32, h: i32, rs: &[(RECT, Act)], hot: &dyn Fn(Act) -> bool, [f_txt, f_small, f_semi]: [HFONT; 3]) {
    let x = w - FATE_SIDE + 8;
    fill(dc, r(x, if show_start_search() { FATE_HEAD + 10 } else { 12 }, x + 1, h - 74), pal().line, 0);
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
                let row = RECT { left: rc.left + sc(8), ..rc };
                if over {
                    crate::mac::fill_round(dc, row.left as f32, (row.top + sc(2)) as f32, (row.right - row.left) as f32, (row.bottom - row.top - sc(4)) as f32, sc(5) as f32, CREAM, 0.14);
                }
                fill(dc, RECT { left: row.left + sc(6), top: row.bottom - 1, right: row.right - sc(4), bottom: row.bottom }, pal().line, 0);
                SelectObject(dc, f_semi);
                if over {
                    crate::tape::play_mark(dc, row.left + sc(8), mid, RED);
                } else {
                    text(dc, &(n + 1).to_string(), RECT { left: row.left + sc(2), right: row.left + sc(20), ..row }, SUN, DT_CENTER);
                }
                let ic = app_icon(&named[n].1, sc(28));
                if !ic.is_null() {
                    crate::mac::draw_icon(dc, ic, (row.left + sc(24)) as f32, (mid - sc(14)) as f32, sc(28) as f32, 0.0);
                }
                let line = RECT { left: row.left + sc(60), top: mid - sc(18), right: row.right - sc(4), bottom: mid + sc(1) };
                SelectObject(dc, f_txt);
                text(dc, &named[n].0, line, pal().text, DT_LEFT);
                SelectObject(dc, f_small);
                let when = if lately[n].2 { t!("Новое", "New", ar: "جديد", tw: "新增", zh: "新增", es: "Nuevo", uk: "Нове", fr: "Nouveau", de: "Neu", tr: "Yeni").to_string() } else { fate::ago(lately[n].1, now, midnight) };
                text(dc, &when, RECT { top: mid, bottom: mid + sc(18), ..line }, if lately[n].2 { SUN } else { pal().dim }, DT_LEFT);
            }
            Act::Link(i) => {
                let Some(link) = i18n::style::START_LINKS.get(i as usize) else { continue };
                crate::mac::wash(dc, rc, if hot(a) { 0.1 } else { 0.0 }, sc(6));
                SelectObject(dc, f_link);
                text(dc, link.0, rc, if hot(a) { SUN } else { mix(pal().text, pal().dim, 0.6) }, DT_CENTER);
            }
            _ => {}
        }
    }
    SelectObject(dc, f_txt);
    DeleteObject(f_link);
}
