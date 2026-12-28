"""The panel settings (shapes, fills) and then the thread with bows, on the source that already has the earlier fixes.
usage: apply_link.py <scratch> <folder with panel.rs, shape.rs, apply_panel.py>"""
import pathlib, sys

S = pathlib.Path(sys.argv[1]); K = pathlib.Path(sys.argv[2]); R = S / "wr/src/WinRust-0.9.0"
src = {n: (K / n).read_text("utf-8-sig").replace("\r\n", "\n") for n in ("panel.rs", "shape.rs", "apply_panel.py")}


def swap(name, old, new):
    assert src[name].count(old) == 1, (name, src[name].count(old), old[:80])
    src[name] = src[name].replace(old, new)


# ---- the setting
swap("panel.rs", "    pub split: bool,\n", "    pub split: bool,\n    /// Those islands hang on a thread in the rim's colour that runs across the whole screen, tied in a bow between them.\n    pub link: bool,\n")
swap("panel.rs", "shape: 0, split: false, border: 0,", "shape: 0, split: false, link: false, border: 0,")
swap("panel.rs", '                    "split" => c.split = n != 0,\n', '                    "split" => c.split = n != 0,\n                    "link" => c.link = n != 0,\n')
swap("panel.rs", "\\r\\nsplit=1\\r\\n", "\\r\\nsplit=1\\r\\nlink=1\\r\\n")
swap("panel.rs", "shape: 8, split: true, border: 3,", "shape: 8, split: true, link: true, border: 3,")
swap("panel.rs", "    /// Nothing is left that needs", "    /// Start, the apps and the tray are apart.\n    pub fn islands(&self) -> bool {\n        self.split || self.link\n    }\n    /// Nothing is left that needs")

# ---- the drawing
swap("shape.rs", "            let t = x / s;\n            let yy = h * (0.5 + 0.24 * (t * 0.021).sin() + 0.13 * (t * 0.0473 + 1.3).sin());\n", "            let t = x / s;\n            let yy = thread_y(x, h, s);\n")
swap("shape.rs", "/// How much of the pattern's colour lies at", '''/// Where the thread runs at `x`.
fn thread_y(x: f32, h: f32, s: f32) -> f32 {
    let t = x / s;
    h * (0.5 + 0.24 * (t * 0.021).sin() + 0.13 * (t * 0.0473 + 1.3).sin())
}

/// `c` over (`under` = false) or under what `p` holds, premultiplied.
fn blend(p: u32, c: [f32; 3], a: f32, under: bool) -> u32 {
    let a = a.clamp(0.0, 1.0);
    let old = [(p >> 24) as f32, (p >> 16 & 255) as f32, (p >> 8 & 255) as f32, (p & 255) as f32];
    let new = [255.0 * a, c[0] * a, c[1] * a, c[2] * a];
    let k = if under { 1.0 - old[0] / 255.0 } else { 1.0 - a };
    let v = |i: usize| (if under { old[i] + new[i] * k } else { new[i] + old[i] * k }).round().clamp(0.0, 255.0) as u32;
    let top = v(0);
    top << 24 | v(1).min(top) << 16 | v(2).min(top) << 8 | v(3).min(top)
}

/// A bow around (0, 0) as lines: two loops and two ends, for a dock 47 px high.
fn bow() -> Vec<(P, P)> {
    let curves: [[P; 4]; 4] = [
        [(0.0, 0.0), (-7.0, -15.0), (-21.0, -13.0), (-17.0, -3.0)],
        [(-17.0, -3.0), (-13.0, 6.5), (-5.0, 2.0), (0.0, 0.0)],
        [(0.0, 0.0), (-2.5, 6.5), (-6.5, 11.0), (-11.5, 16.0)],
        [(-11.5, 16.0), (-12.5, 17.0), (-13.0, 16.5), (-12.0, 17.5)],
    ];
    let mut v = Vec::new();
    for side in [1.0, -1.0] {
        for c in &curves {
            let at = |i: usize| {
                let (t, n) = (i as f32 / 14.0, 1.0 - i as f32 / 14.0);
                let k = [n * n * n, 3.0 * n * n * t, 3.0 * n * t * t, t * t * t];
                ((0..4).map(|j| c[j].0 * k[j]).sum::<f32>() * side, (0..4).map(|j| c[j].1 * k[j]).sum::<f32>())
            };
            v.extend((0..14).map(|i| (at(i), at(i + 1))));
        }
    }
    v
}

/// The thread behind the islands, from one end of the dock's window to the other, and a bow in each gap between two.
fn string(px: &mut [u32], w: i32, h: i32, s: f32, rim: [f32; 3], parts: &[(i32, i32)]) {
    let hf = h as f32;
    let light = mix(rim, [255.0; 3], 0.12);
    let dark = mix(rim, [20.0, 6.0, 18.0], 0.72);
    for x in 0..w {
        if parts.iter().any(|p| x > p.0 + h && x < p.1 - h) {
            continue; // well inside an island
        }
        let fx = x as f32 + 0.5;
        let yy = thread_y(fx, hf, s);
        let slope = thread_y(fx + 0.5, hf, s) - thread_y(fx - 0.5, hf, s);
        for y in 0..h {
            let i = (y * w + x) as usize;
            if px[i] >> 24 == 255 {
                continue;
            }
            let d = (y as f32 + 0.5 - yy).abs() / len(1.0, slope);
            let a = step(d - 1.05 * s).max(0.34 * (-d / (3.4 * s)).exp());
            if a > 0.006 {
                px[i] = blend(px[i], light, a, true);
            }
        }
    }
    let k = hf / 47.0;
    let lines = bow();
    for g in parts.windows(2) {
        let cx = (g[0].1 + g[1].0) as f32 / 2.0;
        let cy = thread_y(cx, hf, s).clamp(hf * 0.40, hf * 0.52);
        let r = (23.0 * k).ceil() as i32;
        for y in 0..h {
            for x in (cx as i32 - r).max(0)..(cx as i32 + r + 1).min(w) {
                let (dx, dy) = ((x as f32 + 0.5 - cx) / k, (y as f32 + 0.5 - cy) / k);
                let mut d = f32::MAX;
                for &((ax, ay), (bx, by)) in &lines {
                    let (ex, ey) = (bx - ax, by - ay);
                    let t = (((dx - ax) * ex + (dy - ay) * ey) / (ex * ex + ey * ey).max(1e-6)).clamp(0.0, 1.0);
                    d = d.min(len(dx - ax - ex * t, dy - ay - ey * t));
                }
                let ball = len(dx, dy) - 3.6;
                let i = (y * w + x) as usize;
                let shade = step((d - 2.1).min(ball - 1.0) * k);
                if shade > 0.0 {
                    px[i] = blend(px[i], dark, shade * 0.85, false);
                }
                let a = step((d - 1.15).min(ball) * k);
                if a > 0.0 {
                    px[i] = blend(px[i], mix(light, [255.0; 3], (0.22 - dy * 0.02).clamp(0.0, 0.4)), a, false);
                }
            }
        }
    }
}

/// How much of the pattern's colour lies at''')
swap("shape.rs", "        px[(y * w + x0) as usize..((y + 1) * w) as usize].fill(0);\n    }\n}\n", "        px[(y * w + x0) as usize..((y + 1) * w) as usize].fill(0);\n    }\n    if cfg.link {\n        string(px, w, h, s, rim, parts);\n    }\n}\n")
swap("shape.rs", "    #[test]\n    fn glass_keeps_its_picture", '''    /// The thread reaches both ends of the window and every gap, never lies over an island, and stays premultiplied.
    #[test]
    fn the_thread_ties_the_islands() {
        for h in [30, 47, 56, 94] {
            let (w, parts) = (1400, [(300, 460), (504, 900), (944, 1120)]);
            let cfg = PanelCfg { fill: 1, color: 0x0A1530, border: 2, border_color: 0xEE6F86, link: true, ..PANEL_DEFAULT };
            let mut px = vec![0xFF10_2030; (w * h) as usize];
            dress(&mut px, w, h, h / 2, h as f32 / 47.0, &cfg, &parts);
            let max = |x: i32| (0..h).map(|y| px[(y * w + x) as usize] >> 24).max().unwrap();
            for x in [0, 1, 150, 299, 461, 482, 503, 901, 922, 1121, 1300, 1399] {
                assert!(max(x) > 200, "h {h}: the thread is missing at {x}");
            }
            assert_eq!(px[(h / 2 * w + 700) as usize], 0xFF0A_1530, "the island is untouched");
            for &p in &px {
                let a = p >> 24;
                assert!([p >> 16 & 255, p >> 8 & 255, p & 255].iter().all(|&c| c <= a), "{p:08X}");
            }
            assert!(max(200) == 255 && px[200] >> 24 < 60, "around the thread it is clear");
        }
    }

    #[test]
    fn glass_keeps_its_picture''')
swap("shape.rs", "        for motif in 1..MOTIFS {\n            shot(", '''        let mut px = vec![0u32; 1800 * 47];
        dress(&mut px, 1800, 47, 23, 1.0, &PanelCfg { fill: 2, color: 0x0A1530, color2: 0x1E3670, border: 2, border_color: 0xEE6F86, glow: 15, motif: 4, motif_alpha: 55, link: true, ..PANEL_DEFAULT }, &[(300, 470), (510, 1000), (1040, 1500)]);
        super::super::surface::picture(&dir.join("link.bmp"), &px, 1800, 47);
        for motif in 1..MOTIFS {
            shot(''')

# ---- the dock: the thread needs the screen's width, the islands stay in the middle of it
swap("apply_panel.py", "    sc(match i18n::style::panel_cfg().shape { 0 | 6 | 7 => 12, 8 => 22, _ => 18 })\n}\n", '''    sc(match i18n::style::panel_cfg().shape { 0 | 6 | 7 => 12, 8 => 22, _ => 18 }) + wing()
}

thread_local! {
    static WING: Cell<i32> = const { Cell::new(0) }; // the clear stretch at each end of the window that only the thread crosses
    static PAINTED: Cell<i32> = const { Cell::new(0) }; // the same as the frame on screen has it
}

/// Px between the window's end and the first island: the thread's own stretch (another monitor's dock has none).
fn wing() -> i32 {
    if i18n::style::panel_cfg().link && !second::lent() { WING.get() } else { 0 }
}
''')
swap("apply_panel.py", "    if !i18n::style::panel_cfg().split || !crate::mac_dock() {\n        return vec![(0, w)];\n    }\n", "    PAINTED.set(wing());\n    if !i18n::style::panel_cfg().islands() || !crate::mac_dock() {\n        return vec![(0, w)];\n    }\n")
swap("apply_panel.py", "divider_room() / 2, sc(4));", "divider_room() / 2, sc(if i18n::style::panel_cfg().link { 20 } else { 4 }));")
swap("apply_panel.py", "    v.extend(lead.map(|x| (0, x - air)));", "    v.extend(lead.map(|x| (wing(), x - air)));")
swap("apply_panel.py", "lead.map_or(0, |x| x + air)", "lead.map_or(wing(), |x| x + air)")
swap("apply_panel.py", "    v.push((right + air, w));", "    v.push((right + air, w - wing()));")
swap("apply_panel.py", '    if i18n::style::panel_cfg().wide { return room', '    let link = i18n::style::panel_cfg().link && !second::lent();\\n    WING.set(if link { 0 } else { WING.get() });\\n    if i18n::style::panel_cfg().wide { return room')
swap("apply_panel.py", "let split = i18n::style::panel_cfg().split;", "let split = i18n::style::panel_cfg().islands();")
swap("apply_panel.py", "[p.gap, p.wide as u8, p.shape, g.dock]", "[p.gap, p.wide as u8 | (p.link as u8) << 1, p.shape, g.dock]")
swap("apply_panel.py", "crate::mac::key_of(", "crate::key_of(")
swap("apply_panel.py", 'print("ok")', '''once(M,"    w.min(room - sc(16))\\n","    let w = w.min(room - sc(16));\\n    if link {\\n        WING.set((room - w) / 2);\\n        return room;\\n    }\\n    w\\n")
once(M,"    if cr.right != target_w() {\\n        SetTimer(hwnd, 41, 1, None);\\n    }\\n","    if cr.right != target_w() {\\n        SetTimer(hwnd, 41, 1, None);\\n    } else if PAINTED.get() != wing() {\\n        InvalidateRect(hwnd, null(), 0); // the window stays as wide, what is on it moves to the middle again\\n    }\\n")
once(M,"pub(crate) fn divider_room() -> i32 {\\n    sc(29)\\n}\\n","pub(crate) fn divider_room() -> i32 {\\n    sc(if i18n::style::panel_cfg().link { 61 } else { 29 }) // a bow is tied in it\\n}\\n")
print("ok")''')

# the drawing module is ready made: the script only has to put it in place
a = src["apply_panel.py"].index('f=S/"panelmod/shape.rs"'); b = src["apply_panel.py"].index('(R/"common/src/style/panel.rs")')
body = src["apply_panel.py"][:a] + src["apply_panel.py"][b:]
c = body.index('(R/"common/src/style/panel.rs")'); d = body.index("def once(")
body = body[:c] + body[d:]
(R / "common/src/style/panel.rs").write_text(src["panel.rs"], "utf-8", newline="\n")
(R / "plugins/topbar/src/liquid/shape.rs").write_text(src["shape.rs"], "utf-8", newline="\n")
(S / "apply_panel_full.py").write_text(body, "utf-8")
exec(compile(body, "apply_panel_full.py", "exec"), {"__name__": "x"})
