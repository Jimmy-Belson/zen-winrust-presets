"""usage: apply_boards.py <WinRust source>  -  the dock as surfboards (shape=12), on top of apply_shards.py"""
import pathlib, shutil, sys
HERE = pathlib.Path(__file__).parent; R = pathlib.Path(sys.argv[1]); KEEP = HERE / "wr/keep6"; done = {}
T, C = R / "plugins/topbar/src", R / "common/src"
def ed(p, *pairs):
    k = KEEP / p.relative_to(R); b = done[p] if p in done else (k if k.exists() else p).read_bytes().decode("utf-8"); crlf = "\r\n" in b; b = b.replace("\r\n", "\n")
    for old, new in pairs:
        assert b.count(old) == 1, f"{p.name}: {b.count(old)} times: {old[:100]!r}"; b = b.replace(old, new)
    done[p] = b.replace("\n", "\r\n") if crlf else b
ed(C / "style/panel.rs", ("11 a shard of the halo for every app.", "11 a shard of the halo for every app, 12 a surfboard."), ("pub const SHAPES: u8 = 12;", "pub const SHAPES: u8 = 13;"), ('parse_panel("shape=12").shape', 'parse_panel("shape=13").shape'))
ed(T / "liquid/mod.rs", ("mod shards;\n", "mod shards;\nmod boards;\n"), ("pub(crate) use shards::{", "pub(crate) use boards::{Board, FOOT, SHELL, STAR, boards_body};\npub(crate) use shards::{"))
s = (T / "liquid/shape.rs"); b = (KEEP / s.relative_to(R) if (KEEP / s.relative_to(R)).exists() else s).read_bytes().decode("utf-8"); assert b.count("0..SHAPES - 2") == 2; done[s] = b.replace("0..SHAPES - 2", "0..SHAPES - 3")
ed(T / "liquid/shards.rs",
   ("made: Vec<u32>, end: i32) {", "made: Vec<u32>, cells: Vec<(i32, i32)>) {"), ("e.tied = vec![(0, end)];", "e.tied = cells;"), ("; its shards end at column `end`.", "; `cells`: the columns that float (the shards all together, a board each)."),
   ("fn afloat(hwnd: HWND) -> Option<i32> {\n    if winrust_common::style::panel_cfg().shape != 11 ||", "fn afloat(hwnd: HWND) -> Option<Vec<(i32, i32)>> {\n    if winrust_common::style::panel_cfg().shape < 11 ||"),
   ("and_then(|e| e.tied.first().map(|t| t.1))", "map(|e| e.tied.clone()).filter(|t| !t.is_empty())"), ("and to which column.", "and which columns."),
   ("    let Some(end) = afloat(hwnd) else { return };", "    let Some(cells) = afloat(hwnd) else { return };"),
   ("    wave(&from, frame, w, h, end, crate::display_scale(), super::sway::now());", "    show(&from, frame, w, h, &cells, crate::display_scale(), super::sway::now());"),
   ("/// Whether `hwnd` floats", "/// The frame `from` as it floats at the moment `t`.\npub(super) fn show(from: &[u32], to: &mut [u32], w: i32, h: i32, cells: &[(i32, i32)], s: f32, t: f64) {\n    if winrust_common::style::panel_cfg().shape == 12 { super::boards::rock(from, to, w, h, cells, s, t) } else { wave(from, to, w, h, cells[0].1, s, t) }\n}\n\n/// Whether `hwnd` floats"))
ed(T / "liquid/sway.rs", ("|| c.shape == 11)", "|| c.shape >= 11)"),
   ("        if winrust_common::style::panel_cfg().shape == 11 { std::thread::sleep(FRAME); } // slow enough for half the frames\n", "        match winrust_common::style::panel_cfg().shape { 11 => std::thread::sleep(FRAME), 12 => std::thread::sleep(FRAME * 2), _ => {} } // slow enough for fewer frames\n"),
   ("        if cfg.shape == 11 {\n            GdiFlush();\n            let end = e.tied[0].1;\n            super::shards::wave(&e.last, std::slice::from_raw_parts_mut(bits, len), w, h, end, s, now());\n            return vec![(0, end)];", "        if cfg.shape >= 11 {\n            GdiFlush();\n            super::shards::show(&e.last, std::slice::from_raw_parts_mut(bits, len), w, h, &e.tied, s, now());\n            return vec![(if cfg.shape == 12 { e.tied[0].0.max(0) } else { 0 }, e.tied[e.tied.len() - 1].1.min(w))];"))
ed(T / "mac/mod.rs",
   ("    if shards() { return (icon.min(30.0), 112.0); }", "    if boards() { return (icon.min(28.0), 178.0); }\n    if shards() { return (icon.min(30.0), 112.0); }"),
   ("pub(crate) fn shards() -> bool { i18n::style::panel_cfg().shape == 11 }", "pub(crate) fn shards() -> bool { i18n::style::panel_cfg().shape >= 11 }\n/// ... or on a surfboard.\nfn boards() -> bool { i18n::style::panel_cfg().shape == 12 }"),
   ("pub(crate) fn pop_height() -> i32 { if shards()", "pub(crate) fn pop_height() -> i32 { if boards() { sc(146) } else if shards()"),
   ("fn plate() -> (i32, i32) { (sc(68), sc(22)) }", "fn plate() -> (i32, i32) { if boards() { (sc(135), sc(25)) } else { (sc(68), sc(22)) } }"),
   ("pub(crate) unsafe fn shards_stand(hwnd: HWND, bits: *mut u32, w: i32, h: i32) {\n", "pub(crate) unsafe fn shards_stand(hwnd: HWND, bits: *mut u32, w: i32, h: i32) {\n    if boards() { return boards_stand(hwnd, bits, w, h); }\n"),
   ("    liquid::stand(hwnd, bits, w, h, made, x0 - sc(10));\n}\n", '''    liquid::stand(hwnd, bits, w, h, made, vec![(0, x0 - sc(10))]);
}

/// The same with surfboards: every button has its own colours and lean by its place in the row.
unsafe fn boards_stand(hwnd: HWND, bits: *mut u32, w: i32, h: i32) {
    let s = crate::display_scale();
    let (l, fg, hot) = (layout(w), GetForegroundWindow(), HOT.get());
    let (mut v, mut at) = (Vec::<liquid::Board>::new(), Vec::new());
    let mut add = |key: i32, x: f32, k: f32, app: bool, open: bool, front: bool| {
        let (up, over) = (ease(hv(20_000 + key, front)), hv(key, hot == key));
        let n = key.rem_euclid(9) as usize;
        let tall = (120.0 + [0.0, 6.0, -4.0, 3.0, 5.0, -3.0, 6.0, 0.0, 4.0][n]) * k;
        let tall = tall + (154.0 - tall) * up + 5.0 * over * (1.0 - up);
        let lean = [-3.0f32, 2.0, -2.0, 1.0, 3.0, -3.0, 2.0, -1.0, 3.0][n].to_radians();
        let y = h as f32 - (liquid::FOOT + (n % 3) as f32 * 3.0) * s;
        let icon = (x + lean.sin() * tall * 0.46 * s, y - tall * 0.46 * s);
        let kind = if app { [0, 1, 4, 3, 2, 5, 6, 8][(key - 1).rem_euclid(8) as usize] } else { 7 };
        v.push(liquid::Board { x, y, w: (50.0 * k + 8.0 * up) * s, h: tall * s, lean, kind, front: up, open: open && !front, icon, disc: if app { (18.5 + 1.5 * up) * k * s } else { 0.0 } });
        at.push((key, icon.0, icon.1));
    };
    if l.btn_width(0) > 0 { add(0, l.start_x as f32 + l.btn_width(0) as f32 / 2.0, 1.0, false, false, fly::is_open(fly::Kind::Start)); }
    let ((sx, sw, _), (tx, tw)) = (search(), taskview());
    if sw > 0 { add(SEARCH, sx as f32 + sw as f32 / 2.0, 0.68, false, false, false); }
    if tw > 0 { add(TASKVIEW, tx as f32 + tw as f32 / 2.0, 0.68, false, false, false); }
    let limit = l.apps.0 - divider_room();
    BTNS.with_borrow(|b| for (i, b) in b.iter().take(PRIMARY_N.get()).enumerate().skip(1) {
        let x = l.btn_pos(i as i32);
        if x + l.bw / 2 >= limit { break; }
        add(i as i32, x as f32 + l.bw as f32 / 2.0, (l.bw as f32 / cell().max(1) as f32).clamp(0.5, 1.0), true, !b.wins.is_empty(), b.wins.contains(&fg));
    });
    SHARDS.set(at);
    let room = 36.0 * s;
    let mut cells: Vec<(i32, i32)> = v.iter().map(|b| ((b.x - room) as i32, (b.x + room) as i32)).collect();
    for i in 1..cells.len() { let m = ((v[i - 1].x + v[i].x) / 2.0) as i32; if cells[i - 1].1 > m { (cells[i - 1].1, cells[i].0) = (m, m); } }
    let x0 = (l.apps.0 - sc(40)) as f32;
    let mut things = vec![(liquid::STAR, x0 - 9.0 * s)];
    if apps_x0() > pad() { things.push((liquid::SHELL, (apps_x0() - divider_room() / 2) as f32)); }
    let made = liquid::boards_body(w, h, s, &v, (x0, (w - sc(6)) as f32, plate().0 as f32), &things);
    liquid::stand(hwnd, bits, w, h, made, cells);
}
'''),
   ("10 => 33, 11 => 34,", "10 => 33, 11 => 34, 12 => 58,"),
   ("else if shards() { 26 } else { 29 })", "else if boards() { 62 } else if shards() { 26 } else { 29 })"))
# the picture test draws whichever of the two is set
b = done[T / "liquid/shards.rs"]; done[T / "liquid/shards.rs"] = b
for p in done:
    k = KEEP / p.relative_to(R)
    if not k.exists(): k.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, k)
for p, b in done.items(): p.write_bytes(b.encode("utf-8"))
for n in ("boards.rs", "boards.bin"): shutil.copyfile(HERE / "boardmod" / n, T / "liquid" / n)
print("ok", len(done))