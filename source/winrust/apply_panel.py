import pathlib,re
S=pathlib.Path(__file__).parent; R=S/"wr/src/WinRust-0.9.0"
f=S/"panelmod/shape.rs"; t=f.read_text("utf-8")
a=t.index("                let f = (h * 0.3).min(w / 4.0);\n"); b=t.index("            _ => round_box(x, y, w, h, [r; 4]),")
t=t[:a]+'''                let f = (h * 0.3).min(w / 4.0);
                let top = r.max(f).min(h / 2.0);
                let body = round_box(x - f, y, w - 2.0 * f, h * 2.0, [top, top, 0.0, 0.0]); // it goes on under the screen's edge
                // a foot: what lies beyond the quarter circle around the upper outer corner of its square
                if y > h - f { body.min(f - len(x.min(w - x), y - (h - f))) } else { body }
            }
'''+t[b:]
a=t.index("/// A foot in its own square"); b=t.index("fn mix(a: [f32; 3]"); t=t[:a]+t[b:]
f.write_text(t,"utf-8",newline="\n")
(R/"common/src/style/panel.rs").write_bytes((S/"panelmod/panel.rs").read_bytes())
(R/"plugins/topbar/src/liquid/shape.rs").write_bytes(f.read_bytes())
def once(path,old,new):
    p=R/path; t=p.read_bytes().decode("utf-8"); crlf="\r\n" in t; t=t.replace("\r\n","\n")
    assert t.count(old)==1,(path,t.count(old),old[:80]); t=t.replace(old,new); p.write_bytes((t.replace("\n","\r\n") if crlf else t).encode("utf-8"))
m="common/src/style/mod.rs"
once(m,"mod palette;\n","mod palette;\nmod panel;\n")
once(m,"pub use storage::{SHARED_FILES,","pub use panel::{AUTO, MOTIFS, PANEL_DEFAULT, PanelCfg, SHAPES, panel_cfg, panel_menu_color, parse_panel};\npub use storage::{SHARED_FILES,")
once(m,"    invalidate_glass();\n    invalidate_colors();\n    invalidate_fonts","    invalidate_glass();\n    panel::invalidate_panel();\n    invalidate_colors();\n    invalidate_fonts")
once("common/src/style/storage.rs",'"ui-font.txt", "corners.txt",\n','"ui-font.txt", "corners.txt",\n    "panel.txt",\n')
T="plugins/topbar/src/"
once(T+"liquid/mod.rs","mod gpu;\n","mod gpu;\nmod shape;\n")
once(T+"liquid/mod.rs","/// Whether Liquid Glass GPU rendering is currently active","""/// The islands (left and right edge) of the dock that is painted next; None = not a dock, its outline is the plain one.
/// Each dock sets them before `base` and takes them back after it.
pub(crate) fn islands(v: Option<Vec<(i32, i32)>>) {
    ISLANDS.set(v);
}
thread_local! {
    static ISLANDS: std::cell::Cell<Option<Vec<(i32, i32)>>> = const { std::cell::Cell::new(None) };
}

/// Whether the settings leave anything to the glass renderer: a dock and menus in colours of their own do not need it.
pub(crate) fn wanted() -> bool {
    winrust_common::style::glass_cfg().liquid && !winrust_common::style::panel_cfg().no_glass()
}

/// Whether Liquid Glass GPU rendering is currently active""")
once(T+"liquid/mod.rs","needs_gpu(crate::style().glass(), winrust_common::style::glass_cfg().liquid)","needs_gpu(crate::style().glass(), wanted())")
once(T+"liquid/gpu.rs","!needs_gpu(style_glass, winrust_common::style::glass_cfg().liquid)","!needs_gpu(style_glass, super::wanted())")
F=T+"liquid/fade.rs"
once(F,"    pub(super) gpu: bool,\n}\n","    pub(super) gpu: bool,\n    /// The dock's own fill and outline, its islands and the palette they were made of (0 = the plain surface).\n    pub(super) own: u64,\n}\n")
once(F,"    pub(super) spans: Vec<(i32, i32)>,\n","    pub(super) spans: Vec<(i32, i32)>,\n    /// The outline is not one solid stretch per row: `baked` itself says what is solid.\n    pub(super) holes: bool,\n")
U=T+"liquid/surface.rs"
once(U,"    let gpu = cfg.liquid && mat != Mat::Label;\n    if gpu { warm(); } else if !cfg.liquid { super::gpu::stop_worker(); }\n","""    let own = winrust_common::style::panel_cfg();
    let themed = own.themed() && (mat == Mat::Bar || own.menus);
    let parts = ISLANDS.take().filter(|_| own != winrust_common::style::PANEL_DEFAULT);
    let gpu = cfg.liquid && mat != Mat::Label && !themed;
    if gpu { warm(); } else if !wanted() { super::gpu::stop_worker(); }
""")
once(U,"mat: mat as u8, tint: cfg.tint, clarity: cfg.clarity, light, gpu: use_gpu };","mat: mat as u8, tint: cfg.tint, clarity: cfg.clarity, light, gpu: use_gpu, own: if themed || parts.is_some() { crate::mac::key_of((own, own.colors(), own.rim(), winrust_common::style::panel_menu_color(mat == Mat::Label), &parts)) | 1 } else { 0 } };")
once(U,"vec![0xFF00_0000 | flat(mat, light); frame.len()]","vec![0xFF00_0000 | match mat { _ if !themed => flat(mat, light), Mat::Bar => own.colors().0, _ => winrust_common::style::panel_menu_color(mat == Mat::Label) }; frame.len()]")
once(U,"            e.spans = cut(&mut baked, w, h, radius);\n","""            e.holes = parts.is_some();
            e.spans = match &parts {
                Some(p) => {
                    super::shape::dress(&mut baked, w, h, radius, crate::display_scale(), &own, p);
                    vec![(0, w); h as usize]
                }
                None => cut(&mut baked, w, h, radius),
            };
""")
once(U,"        if e.baked.len() == frame.len() && e.spans.len() == h as usize {\n","""        if e.baked.len() == frame.len() && e.holes {
            for (p, &b) in frame.iter_mut().zip(&e.baked) {
                *p = if b >> 24 == 255 { *p | 0xFF00_0000 } else { b };
            }
        } else if e.baked.len() == frame.len() && e.spans.len() == h as usize {
""")
once(T+"liquid/strip.rs","            || e.spans.iter().any(|&(a, b)| strip.left < a || strip.right > b) {\n","            || e.spans.iter().any(|&(a, b)| strip.left < a || strip.right > b)\n            || e.holes && (0..h).any(|y| e.baked[(y * w + strip.left) as usize..(y * w + strip.right) as usize].iter().any(|p| p >> 24 != 255)) {\n")
once(T+"paint/bar.rs","        liquid::base(hwnd, bits, cr.right, h, mac::radius(h), liquid::Mat::Bar, true);\n","        liquid::islands(mac_dock().then(|| mac::islands(cr.right)));\n        liquid::base(hwnd, bits, cr.right, h, mac::radius(h), liquid::Mat::Bar, true);\n")
once(T+"second/dock.rs","        liquid::base(hwnd, bits, w, h, mac::radius(h), liquid::Mat::Bar, true);\n","        liquid::islands(Some(mac::islands(w)));\n        liquid::base(hwnd, bits, w, h, mac::radius(h), liquid::Mat::Bar, true);\n")
once(T+"paint/strip.rs","crate::opt(Opt::FlatBar) != 0, alpha))","crate::opt(Opt::FlatBar) != 0, (alpha, i18n::style::panel_cfg())))")
once(T+"events.rs","i18n::style::glass_cfg(), i18n::style::icon_size(), i18n::style::custom_colors())","(i18n::style::glass_cfg(), i18n::style::panel_cfg()), i18n::style::icon_size(), i18n::style::custom_colors())")
once(T+"geometry.rs","if mac_dock() { sc(4) } else","if mac_dock() { sc(i18n::style::panel_cfg().gap as i32) } else")
M=T+"mac/mod.rs"
once(M,"pub(crate) fn pad() -> i32 {\n    sc(12)\n}\n","""pub(crate) fn pad() -> i32 {
    // outlines that lean in at the ends keep Start and the clock clear of them
    sc(match i18n::style::panel_cfg().shape { 0 | 6 | 7 => 12, 8 => 22, _ => 18 })
}

/// The stretches of a dock `w` px wide that have a surface: all of it, or Start, the apps and the tray each on an
/// island of its own, with the gap where their divider would stand.
pub(crate) unsafe fn islands(w: i32) -> Vec<(i32, i32)> {
    if !i18n::style::panel_cfg().split || !crate::mac_dock() {
        return vec![(0, w)];
    }
    let (l, n) = (layout(w), primary_n() as i32);
    let (a0, half, air) = (apps_x0(), divider_room() / 2, sc(4));
    let limit = (l.apps.0 - divider_room()).max(a0);
    let lead = (a0 > pad()).then_some(a0 - half);
    let right = l.apps.0 - half;
    let apps = if n > 1 { Some((lead.map_or(0, |x| x + air), (a0 + (n - 1) * l.bw).min(limit) + half - air)) } else { None };
    let mut v = Vec::with_capacity(3);
    v.extend(lead.map(|x| (0, x - air)));
    v.extend(apps);
    v.push((right + air, w));
    v.retain(|p| p.1 - p.0 > sc(8));
    v
}
""")
once(M,"    let (big, l) = (100_000, layout(100_000));\n","    if i18n::style::panel_cfg().wide { return room - if i18n::style::panel_cfg().gap > 0 { sc(16) } else { 0 }; }\n    let (big, l) = (100_000, layout(100_000));\n")
D=T+"mac/draw.rs"
once(D,"    if n > 1 && apps_x0() > pad() {\n","    let split = i18n::style::panel_cfg().split; // islands: the gap between them says it\n    if n > 1 && apps_x0() > pad() && !split {\n")
once(D,"    divider(dc, apps_right + divider_room() / 2, h);\n","    if !split { divider(dc, apps_right + divider_room() / 2, h); }\n")
once(T+"mac/shapes.rs","    if style().light() { rgb(198, 201, 208) }","    if i18n::style::panel_cfg().no_glass() { pal().line } else if style().light() { rgb(198, 201, 208) }")
A=T+"mac/anim.rs"
once(A,"RefCell<Option<(bool, Vec<String>)>>","RefCell<Option<(bool, Vec<String>, [u8; 4])>>")
once(A,"let now = (i18n::style::glass_cfg().fill, i18n::style::dock_apps());","let (g, p) = (i18n::style::glass_cfg(), i18n::style::panel_cfg());\n    let now = (g.fill, i18n::style::dock_apps(), [p.gap, p.wide as u8, p.shape, g.dock]); // the last four move the dock itself")
print("ok")
