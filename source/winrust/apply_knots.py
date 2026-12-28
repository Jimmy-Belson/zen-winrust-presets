"""Real knots instead of the bow, one for each gap, and the thread only outside the islands.
usage: apply_knots.py <scratch> <crop.jpg>   - changes the source in wr\\ and the app's PanelPage.cs / Win.cs in app\\"""
import importlib.util, math, pathlib, sys

S = pathlib.Path(sys.argv[1]); crop = sys.argv[2]; R = S / "wr/src/WinRust-0.9.0"
sys.argv = ["x", crop, str(S / "wintheme/tmp2.html")]
sp = importlib.util.spec_from_file_location("k", S / "wintheme/knots_page.py"); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)

# ---- the knots as strokes in the order they are laid: (edge width, cord width, light width, points of the edge, points of the cord)
KN = []


def grab(curves, heights, w=2.8):
    parts = []
    for c, z in zip(curves, heights):
        for a in range(0, len(c) - 1, 5):
            parts.append((sum(z[a:a + 6]) / len(z[a:a + 6]), c[max(0, a - 1):a + 7]))
    return [(w + 2, w, w * .26, p[1:-1] if len(p) > 3 else p, p) for _, p in sorted(parts, key=lambda q: q[0])]


got = []
K.strands = lambda c, z, w=2.8: got.extend(grab(c, z, w)) or ""
plain = lambda a, b, w=2.1: (0, w, .6, [], [(a, 0), (b, 0)])
for make in (K.overhand, K.reef):
    got.clear(); make(); KN.append(list(got))
got.clear(); K.braid()
KN.append([plain(-21, 21)] + list(got) + [(3.4, 2.1, .5, [(x + dx, -5.6), (x + dx, 5.6)], [(x + dx, -5), (x + dx, 5)]) for x in (-15.5, 15.5) for dx in (-2.1, 0, 2.1)])
turns = []
for i in range(7):
    x = -9.6 + i * 3.2; h = 6.4 if 0 < i < 6 else 5
    turns.append((4.2, 2.7, .8, [(x + 1.2, -h - .8), (x - 1.2, h + .8)], [(x + 1.2, -h), (x - 1.2, h)]))
q = lambda t: tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b, c, d in ((10.5, 13, 14, 13), (5.5, 8, 11, 15)))
tail = [q(i / 7) for i in range(8)]
KN.append([plain(-21, 21)] + turns + [(4, 2.2, .6, tail, tail)])
got.clear(); K.rope(); KN.append(list(got))
KN.append([plain(-21, 21, 2.4)])
num = lambda v: f"{v:.2f}".rstrip("0").rstrip(".") if "." in f"{v:.2f}" else f"{v:.2f}"
num = lambda v, f=num: "0" if f(v) in ("-0", "") else f(v)


def edit(path, pairs, bom=False):
    t = path.read_text("utf-8-sig").replace("\r\n", "\n")
    for a, b in pairs:
        assert t.count(a) == 1, (path.name, t.count(a), a[:90]); t = t.replace(a, b)
    path.write_text(t, "utf-8-sig" if bom else "utf-8", newline="\r\n" if bom else "\n")


# ---- WinRust
rf = lambda v: num(v) if "." in num(v) else num(v) + ".0"
pts = lambda p: "&[" + ", ".join(f"({rf(x)}, {rf(y)})" for x, y in p) + "]"
(R / "plugins/topbar/src/liquid/knots.rs").write_text(
    "//! The knots of the dock's thread, px of a dock at 100 %, around the middle of a gap 40 px wide. Each is a list of strokes in\n"
    "//! the order they are laid, so what crosses over what is only their order: (width of the dark edge, of the cord, of the light on\n"
    "//! it, the edge's line, the cord's line). Made by a script: simple, reef, braid, whipping, rope, plain.\n\n"
    "pub(super) type Stroke = (f32, f32, f32, &'static [(f32, f32)], &'static [(f32, f32)]);\n\n#[rustfmt::skip]\n"
    "pub(super) static KNOTS: [&[Stroke]; 6] = [\n" + "".join("    &[\n" + "".join(f"        ({rf(e)}, {rf(c)}, {rf(l)}, {pts(a)}, {pts(b)}),\n" for e, c, l, a, b in k) + "    ],\n" for k in KN) + "];\n", "utf-8", newline="\n")
edit(R / "plugins/topbar/src/liquid/mod.rs", [("mod gpu;\n", "mod gpu;\nmod knots;\n")])
edit(R / "common/src/style/panel.rs", [
    ("tied in a bow between them.\n    pub link: bool,\n", "tied in a knot between them.\n    pub link: bool,\n    /// The knots of the first and the second gap: 1 simple, 2 reef, 3 braid, 4 whipping, 5 rope, 6 none.\n    pub knot1: u8,\n    pub knot2: u8,\n"),
    ("link: false, border: 0,", "link: false, knot1: 1, knot2: 4, border: 0,"),
    ('                    "link" => c.link = n != 0,\n', '                    "link" => c.link = n != 0,\n                    "knot1" => c.knot1 = n.clamp(1, 6) as u8,\n                    "knot2" => c.knot2 = n.clamp(1, 6) as u8,\n'),
    ("\\r\\nlink=1\\r\\n", "\\r\\nlink=1\\r\\nknot1=2\\r\\nknot2=99\\r\\n"), ("link: true, border: 3,", "link: true, knot1: 2, knot2: 6, border: 3,")])
sh = R / "plugins/topbar/src/liquid/shape.rs"; t = sh.read_text("utf-8")
a = t.index("/// A bow around (0, 0) as lines"); b = t.index("/// How much of the pattern's colour lies at")
t = t[:a] + '''/// How far (x, y) is from a line of points. `flat`: beyond its two ends is not near it at all.
fn near(x: f32, y: f32, v: &[P], flat: bool) -> f32 {
    let mut d = f32::MAX;
    for i in 1..v.len() {
        let ((ax, ay), (bx, by)) = (v[i - 1], v[i]);
        let (ex, ey) = (bx - ax, by - ay);
        let t = ((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey).max(1e-6);
        if flat && (i == 1 && t < 0.0 || i == v.len() - 1 && t > 1.0) {
            continue;
        }
        let t = t.clamp(0.0, 1.0);
        d = d.min(len(x - ax - ex * t, y - ay - ey * t));
    }
    d
}

/// The thread between the islands, tied in each gap, and its two loose ends that swing out to the window's sides. It is
/// fastened to the islands' ends and never runs behind them.
fn string(px: &mut [u32], w: i32, h: i32, s: f32, rim: [f32; 3], parts: &[(i32, i32)], cfg: &PanelCfg) {
    let hf = h as f32;
    let light = mix(rim, [255.0; 3], 0.42);
    let dark = mix(rim, [16.0, 6.0, 20.0], 0.84);
    let (Some(&(first, _)), Some(&(_, last))) = (parts.first(), parts.last()) else { return };
    let y_at = |out: f32| hf / 2.0 + (thread_y(out, hf, s) - hf / 2.0) * { let e = (out / (80.0 * s)).clamp(0.0, 1.0); e * e * (3.0 - 2.0 * e) };
    for x in (0..first).chain(last..w) {
        let out = if x < first { first as f32 - x as f32 - 0.5 } else { x as f32 + 0.5 - last as f32 };
        let (yy, slope) = (y_at(out), y_at(out + 0.5) - y_at((out - 0.5).max(0.0)));
        for y in 0..h {
            let d = (y as f32 + 0.5 - yy).abs() / len(1.0, slope);
            let a = step(d - 1.05 * s).max(0.34 * (-d / (3.4 * s)).exp());
            if a > 0.006 {
                px[(y * w + x) as usize] = blend(px[(y * w + x) as usize], rim, a, true);
            }
        }
    }
    let k = s.min(hf / 34.0); // a low dock gets a smaller knot
    for (n, g) in parts.windows(2).enumerate() {
        let (cx, cy) = ((g[0].1 + g[1].0) as f32 / 2.0, hf / 2.0);
        let knot = KNOTS[(if n == 0 { cfg.knot1 } else { cfg.knot2 }).clamp(1, 6) as usize - 1];
        for y in 0..h {
            for x in (g[0].1 - (2.0 * s) as i32).max(0)..(g[1].0 + (2.0 * s) as i32).min(w) {
                let i = (y * w + x) as usize;
                let (dx, dy) = ((x as f32 + 0.5 - cx) / k, (y as f32 + 0.5 - cy) / k);
                if dx.abs() > 20.5 {
                    px[i] = blend(px[i], rim, step((dy.abs() - 1.1) * k), px[i] >> 24 == 255); // from the knot to the island
                }
                for &(edge, cord, shine, under, over) in knot {
                    let d = near(dx, dy, over, false);
                    if edge > 0.0 {
                        let e = if d < edge { step((near(dx, dy, under, true) - edge / 2.0) * k) } else { 0.0 };
                        if e > 0.0 {
                            px[i] = blend(px[i], dark, e, false);
                        }
                    }
                    let a = step((d - cord / 2.0) * k);
                    if a > 0.0 {
                        px[i] = blend(px[i], rim, a, false);
                        px[i] = blend(px[i], light, step((near(dx + 0.3, dy + 0.6, over, false) - shine / 2.0) * k).min(a) * 0.85, false);
                    }
                }
            }
        }
    }
}

''' + t[b:]
for x, y in [("use winrust_common::style::PanelCfg;\n", "use super::knots::KNOTS;\nuse winrust_common::style::PanelCfg;\n"),
             ("string(px, w, h, s, rim, parts);", "string(px, w, h, s, rim, parts, cfg);"),
             ("            assert_eq!(px[(h / 2 * w + 700) as usize], 0xFF0A_1530, \"the island is untouched\");\n", '''            for x in 330..430 {
                assert_eq!(px[(h / 2 * w + x) as usize], 0xFF0A_1530, "h {h}: the thread shows in an island at {x}");
            }
'''),
             ("            assert!(max(200) > 140 && px[200] >> 24 < 60, \"around the thread it is clear\");\n        }\n    }\n", '''            assert!(max(200) > 140 && px[200] >> 24 < 60, "around the thread it is clear");
        }
    }

    /// Every knot is there, no two look the same, and each gap has its own.
    #[test]
    fn each_gap_has_its_knot() {
        let parts = [(100, 260), (300, 500), (540, 700)];
        let draw = |knot1: u8, knot2: u8| {
            let mut px = vec![0u32; 800 * 47];
            dress(&mut px, 800, 47, 23, 1.0, &PanelCfg { fill: 1, link: true, knot1, knot2, ..PANEL_DEFAULT }, &parts);
            let gap = |x0: usize| (0..47).flat_map(|y| px[y * 800 + x0..y * 800 + x0 + 38].to_vec()).collect::<Vec<u32>>();
            (gap(261), gap(501))
        };
        let all: Vec<_> = (1..=6).map(|n| draw(n, n).0).collect();
        for (i, a) in all.iter().enumerate() {
            assert!(a.iter().filter(|p| **p >> 24 > 200).count() >= 38, "knot {i} is missing");
            for b in &all[i + 1..] {
                assert!(a != b);
            }
        }
        let (a, b) = draw(1, 4);
        assert!(a == all[0] && b == all[3]);
    }
'''),
             ("motif: 4, motif_alpha: 55, link: true,", "link: true,")]:
    assert t.count(x) == 1, (t.count(x), x[:80]); t = t.replace(x, y)
sh.write_text(t, "utf-8", newline="\n")

# ---- the app: the same strokes as one string
data = "/".join("|".join(",".join(num(v) for v in (e, c, l)) + ";" + " ".join(f"{num(x)} {num(y)}" for x, y in a) + ";" + " ".join(f"{num(x)} {num(y)}" for x, y in b) for e, c, l, a, b in k) for k in KN)
(S / "app/Knots.cs").write_text("// Made by a script, the same as WinRust's liquid/knots.rs: knots / strokes | widths; edge; cord\nstatic class Knots { public const string Data = \"" + data + "\"; }\n", "utf-8-sig")
P = S / "app/PanelPage.cs"; t = P.read_text("utf-8-sig").replace("\r\n", "\n")
a = t.index("  static List<double[]> Bow()"); b = t.index("  public static BitmapSource Paint(")
t = t[:a] + '''  static readonly List<List<double[][]>> Ties = Knots.Data.Split('/').Select(k => k.Split('|').Select(s => s.Split(';').Select(x => x == "" ? new double[0] : x.Split(',', ' ').Select(v => double.Parse(v, CultureInfo.InvariantCulture)).ToArray()).ToArray()).ToList()).ToList();
  static double Near(double x, double y, double[] v, bool flat) { double d = 1e9; for (int i = 2; i + 1 < v.Length; i += 2) { double ax = v[i - 2], ay = v[i - 1], ex = v[i] - ax, ey = v[i + 1] - ay, t = ((x - ax) * ex + (y - ay) * ey) / Math.Max(ex * ex + ey * ey, 1e-6); if (flat && (i == 2 && t < 0 || i + 3 >= v.Length && t > 1)) continue; t = Math.Max(0, Math.Min(1, t)); d = Math.Min(d, Len(x - ax - ex * t, y - ay - ey * t)); } return d; }
  // the thread outside the islands and a knot in each gap, as liquid/shape.rs draws them
  static void Thread(byte[] px, int w, int h, double s, Color rim, int[][] parts, int knot1, int knot2) {
    var c0 = new double[] { rim.R, rim.G, rim.B }; var light = To(c0, new double[] { 255, 255, 255 }, .42); var dark = To(c0, new double[] { 16, 6, 20 }, .84); int first = parts[0][0], last = parts[parts.Length - 1][1];
    Func<double, double> at = o => { double e = Math.Max(0, Math.Min(1, o / (80 * s))); return h / 2.0 + (ThreadY(o, h, s) - h / 2.0) * e * e * (3 - 2 * e); };
    for (int x = 0; x < w; x++) { if (x >= first && x < last) continue; double o = x < first ? first - x - .5 : x + .5 - last, yy = at(o), sl = at(o + .5) - at(Math.Max(0, o - .5)); for (int y = 0; y < h; y++) { double d = Math.Abs(y + .5 - yy) / Len(1, sl), a = Math.Max(Step(d - 1.05 * s), .34 * Math.Exp(-d / (3.4 * s))); if (a > .006) Blend(px, (y * w + x) * 4, c0, a, true); } }
    double k = Math.Min(s, h / 34.0); for (int g = 0; g + 1 < parts.Length; g++) { double cx = (parts[g][1] + parts[g + 1][0]) / 2.0; var tie = Ties[Math.Max(1, Math.Min(6, g == 0 ? knot1 : knot2)) - 1];
      for (int y = 0; y < h; y++) for (int x = Math.Max(0, parts[g][1] - (int)(2 * s)); x < Math.Min(w, parts[g + 1][0] + (int)(2 * s)); x++) { int i = (y * w + x) * 4; double dx = (x + .5 - cx) / k, dy = (y + .5 - h / 2.0) / k; if (Math.Abs(dx) > 20.5) Blend(px, i, c0, Step((Math.Abs(dy) - 1.1) * k), px[i + 3] == 255);
          foreach (var l in tie) { double d = Near(dx, dy, l[2], false); if (l[0][0] > 0 && d < l[0][0]) { double e = Step((Near(dx, dy, l[1], true) - l[0][0] / 2) * k); if (e > 0) Blend(px, i, dark, e, false); } double a = Step((d - l[0][1] / 2) * k); if (a > 0) { Blend(px, i, c0, a, false); Blend(px, i, light, Math.Min(a, Step((Near(dx + .3, dy + .6, l[2], false) - l[0][2] / 2) * k)) * .85, false); } } } }
  }
''' + t[b:]
for x, y in [("Thread(px, w, h, s, rim, parts);", 'Thread(px, w, h, s, rim, parts, c.N("knot1"), c.N("knot2"));'),
             ("Нанизать острова на нить с бантиками", "Связать острова нитью"),
             ('"link"); Switch(left, "Во всю', '"link"); Tie("Первый узел", "knot1"); Tie("Второй узел", "knot2"); Switch(left, "Во всю'),
             ("  void Build() {", '''  void Tie(string text, string key) { var box = new StackPanel { Margin = new Thickness(42, 10, 0, 0) }; var t = new TextBlock { Text = text, Margin = new Thickness(0, 0, 0, 6) }; t.SetResourceReference(TextBlock.ForegroundProperty, "dim"); box.Children.Add(t); Pick(box, key, Ties, 1); sync.Add(() => box.Visibility = v.N("link") == 1 ? Visibility.Visible : Visibility.Collapsed); left.Children.Add(box); }
  static readonly string[] Ties = { "Простой", "Морской", "Плетёнка", "Обмотка", "Жгут", "Без узла" };

  void Build() {'''),
             ("void Pick(Panel to, string key, string[] names) {", "void Pick(Panel to, string key, string[] names, int from = 0) {"),
             ("{ int n = i; var b = M.Flat(names[i], false);", "{ int n = i + from; var b = M.Flat(names[i], false);"),
             ('"split", "link", "gap", "wide" }', '"split", "link", "knot1", "knot2", "gap", "wide" }')]:
    assert t.count(x) == 1, (t.count(x), x[:80]); t = t.replace(x, y)
P.write_text(t, "utf-8-sig", newline="\r\n")
edit(S / "app/Win.cs", [('"split", "link", "border",', '"split", "link", "knot1", "knot2", "border",'), ('p.V["menus"] = "1";', 'p.V["menus"] = "1"; p.V["knot1"] = "1"; p.V["knot2"] = "4";')], True)
print("ok", [len(k) for k in KN], len(data))
