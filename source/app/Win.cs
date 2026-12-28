using System; using System.Collections.Generic; using System.Diagnostics; using System.IO; using System.Linq; using System.Runtime.InteropServices; using System.Text; using System.Text.RegularExpressions; using System.Threading; using System.Windows.Media; using Microsoft.Win32;
using Path = System.IO.Path;

// The Windows half of a preset: folder "windows" (theme.txt, still.jpg, cursors\, sounds\) and winrust\panel.txt.
// The user's own look is written down before the first change, value by value, and can be put back as a whole or in parts.
class Win {
  public static readonly string[] Cats = { "zen", "panel", "colors", "wallpaper", "lock", "cursor", "sounds" };
  public static readonly string[] CatNames = { "Браузер Zen", "Панель WinRust", "Цвета Windows", "Обои", "Экран блокировки", "Указатель", "Звуки" };
  readonly Engine E; public string Hive = ""; public bool Dry; // tests: another branch of the registry, and nothing is sent to Windows
  public Win(Engine e) { E = e; }

  [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool SystemParametersInfo(uint a, uint b, string c, uint d);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr SendMessageTimeout(IntPtr h, uint m, IntPtr w, string l, uint f, uint t, out IntPtr r);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern uint RegisterWindowMessage(string s);
  [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] static extern bool SetSysColors(int n, int[] what, int[] val);

  // The wallpaper goes first and the colours last: a new wallpaper makes Windows work out its own accent once more.
  static readonly string[] Order = { "wallpaper", "panel", "lock", "cursor", "sounds", "colors" };

  // ---- which parts follow the preset
  string SetFile { get { return Path.Combine(E.Root, "настройки.txt"); } }
  public string Own { get { return Path.Combine(E.Root, "Моё оформление Windows"); } }
  string Mark { get { return Path.Combine(Own, "включено.txt"); } }
  public bool On(string cat) { try { if (File.Exists(SetFile)) foreach (var l in File.ReadAllLines(SetFile)) if (l.Trim() == cat + "=0") return false; } catch (IOException) { } return true; }
  public void SetOn(string cat, bool on) { File.WriteAllLines(SetFile, Cats.Select(c => c + "=" + ((c == cat ? on : On(c)) ? "1" : "0")).ToArray()); }
  /// The preset whose Windows look is on, "" = the user's own.
  public string Applied { get { try { return File.Exists(Mark) ? File.ReadAllText(Mark).Trim() : ""; } catch (IOException) { return ""; } } }

  // ---- the registry values each part owns
  const string Pers = @"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", Dwm = @"Software\Microsoft\Windows\DWM", Acc = @"Software\Microsoft\Windows\CurrentVersion\Explorer\Accent", Desk = @"Control Panel\Desktop", Sys = @"Control Panel\Colors", Cur = @"Control Panel\Cursors", Cdm = @"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager", Snd = @"AppEvents\Schemes\Apps\.Default\";
  static readonly string[] Pointers = { "Arrow", "Help", "AppStarting", "Wait", "Crosshair", "IBeam", "NWPen", "No", "SizeNS", "SizeWE", "SizeNWSE", "SizeNESW", "SizeAll", "UpArrow", "Hand" };
  static readonly Dictionary<string, string> Tunes = new Dictionary<string, string> { { "Notification.Default", "notify" }, { "SystemNotification", "notify" }, { "Notification.Proximity", "notify" }, { ".Default", "info" }, { "SystemAsterisk", "info" }, { "WindowsUAC", "info" }, { "Notification.IM", "message" }, { "Notification.SMS", "message" }, { "Notification.Mail", "message" }, { "MailBeep", "message" }, { "MessageNudge", "message" }, { "SystemExclamation", "warning" }, { "LowBatteryAlarm", "warning" }, { "SystemHand", "error" }, { "CriticalBatteryAlarm", "error" }, { "DeviceFail", "error" }, { "DeviceConnect", "connect" }, { "DeviceDisconnect", "disconnect" }, { "Notification.Reminder", "calendar" } };
  static IEnumerable<KeyValuePair<string, string>> Values(string cat) {
    Func<string, string[], IEnumerable<KeyValuePair<string, string>>> v = (k, n) => n.Select(x => new KeyValuePair<string, string>(k, x));
    if (cat == "colors") return v(Pers, new[] { "AppsUseLightTheme", "SystemUsesLightTheme", "ColorPrevalence" }).Concat(v(Dwm, new[] { "AccentColor", "AccentColorInactive", "ColorizationColor", "ColorizationAfterglow", "ColorPrevalence" })).Concat(v(Acc, new[] { "AccentPalette", "StartColorMenu", "AccentColorMenu" })).Concat(v(Desk, new[] { "AutoColorization" })).Concat(v(Sys, new[] { "Hilight", "HilightText", "MenuHilight", "HotTrackingColor" }));
    if (cat == "cursor") return v(Cur, new[] { "", "Scheme Source" }.Concat(Pointers).ToArray());
    if (cat == "sounds") return Tunes.Keys.Select(k => new KeyValuePair<string, string>(Snd + k + @"\.Current", ""));
    if (cat == "lock") return v(Cdm, new[] { "RotatingLockScreenEnabled", "RotatingLockScreenOverlayEnabled" });
    return new KeyValuePair<string, string>[0];
  }
  object Get(string key, string name, out RegistryValueKind kind) { kind = RegistryValueKind.None; using (var k = Registry.CurrentUser.OpenSubKey(Hive + key)) { if (k == null) return null; var v = k.GetValue(name, null, RegistryValueOptions.DoNotExpandEnvironmentNames); if (v != null) kind = k.GetValueKind(name); return v; } }
  void Set(string key, string name, object v, RegistryValueKind kind) { using (var k = Registry.CurrentUser.CreateSubKey(Hive + key)) k.SetValue(name, v, kind); }
  void Dw(string key, string name, uint v) { Set(key, name, unchecked((int)v), RegistryValueKind.DWord); }

  // ---- the user's own look
  string TermFile { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Microsoft\Windows Terminal\Fragments\WinRust\colors.json"); } }
  static readonly string[] Bar = { "panel.txt", "glass.txt", "colors.txt" };
  /// The rest of the bar's look: only a bar of another style (someone else's PC) gets it, sizes of one's own are left alone.
  static readonly string[] Base = { "style.txt", "glass.txt", "bar-size.txt", "icon-size.txt", "corners.txt", "side.txt", "align-left.txt", "autohide.txt", "bar-opacity.txt", "tray-all.txt", "icons.txt" };
  bool OtherStyle() { var f = Path.Combine(E.WrData, "style.txt"); try { return !File.Exists(f) || File.ReadAllText(f).Trim().TrimStart('\uFEFF') != "oxid"; } catch (IOException) { return false; } }
  public void Capture() {
    var tmp = Own + ".new"; if (Directory.Exists(tmp)) Directory.Delete(tmp, true); Directory.CreateDirectory(tmp); var o = new StringBuilder();
    foreach (var c in Cats) foreach (var kv in Values(c)) { RegistryValueKind kind; var v = Get(kv.Key, kv.Value, out kind); string t = v == null ? "" : v is byte[] ? Convert.ToBase64String((byte[])v) : v is int ? ((int)v).ToString() : Convert.ToBase64String(Encoding.UTF8.GetBytes(v.ToString())); o.AppendLine(string.Join("\t", c, kv.Key, kv.Value, v == null ? "нет" : kind.ToString(), t)); }
    File.WriteAllText(Path.Combine(tmp, "значения.txt"), o.ToString(), new UTF8Encoding(false));
    var none = new List<string>(); foreach (var f in OtherStyle() ? Bar.Concat(Base).Distinct().ToArray() : Bar) { var s = Path.Combine(E.WrData, f); if (File.Exists(s)) File.Copy(s, Path.Combine(tmp, f)); else none.Add(f); }
    File.WriteAllLines(Path.Combine(tmp, "не было.txt"), none.ToArray());
    if (!Dry && File.Exists(TermFile)) File.Copy(TermFile, Path.Combine(tmp, "terminal.json"));
    RegistryValueKind k2; var wall = Get(Desk, "WallPaper", out k2) as string ?? ""; var keep = "";
    if (File.Exists(wall)) { keep = "обои" + Path.GetExtension(wall); if (Path.GetExtension(wall) == "") keep += ".jpg"; File.Copy(wall, Path.Combine(tmp, keep)); }
    File.WriteAllLines(Path.Combine(tmp, "обои.txt"), new[] { wall, keep, WeNow() ?? "" });
    if (!Dry) try { File.WriteAllText(Path.Combine(tmp, "экран блокировки.txt"), LockNow(tmp)); } catch (Exception) { } // without it the lock screen keeps its last picture
    if (Directory.Exists(Own)) Directory.Delete(Own, true); Directory.Move(tmp, Own);
  }
  public void Restore(string cat) {
    if (cat == "zen" || !Directory.Exists(Own)) return; Action back = () => Values(cat, Path.Combine(Own, "значения.txt")); if (cat == "colors") Hold(back); else back();
    Rest(cat);
  }
  void Values(string cat, string f) {
    if (File.Exists(f)) foreach (var l in File.ReadAllLines(f)) { var p = l.Split('\t'); if (p.Length != 5 || p[0] != cat) continue; if (p[3] == "нет") { using (var k = Registry.CurrentUser.OpenSubKey(Hive + p[1], true)) if (k != null) k.DeleteValue(p[2], false); continue; }
        var kind = (RegistryValueKind)Enum.Parse(typeof(RegistryValueKind), p[3]); Set(p[1], p[2], kind == RegistryValueKind.DWord ? int.Parse(p[4]) : kind == RegistryValueKind.Binary ? (object)Convert.FromBase64String(p[4]) : Encoding.UTF8.GetString(Convert.FromBase64String(p[4])), kind); }
  }
  void Rest(string cat) {
    if (cat == "panel") { var gone = Path.Combine(Own, "не было.txt"); var none = File.Exists(gone) ? File.ReadAllLines(gone) : new[] { "panel.txt" }; if (!Directory.Exists(E.WrData)) return; foreach (var n in Bar.Concat(Base).Distinct()) { var s = Path.Combine(Own, n); var d = Path.Combine(E.WrData, n); if (File.Exists(s)) Put(s, d); else if (none.Contains(n) && File.Exists(d)) File.Delete(d); } TellBar(); }
    if (cat == "colors") { var t = Path.Combine(Own, "terminal.json"); if (!Dry && File.Exists(t) && File.Exists(TermFile)) File.Copy(t, TermFile, true); }
    if (cat == "cursor") Pointer();
    if (cat == "wallpaper") { var w = File.ReadAllLines(Path.Combine(Own, "обои.txt")); var kept = w[1] == "" ? "" : Path.Combine(Own, w[1]); Wall(File.Exists(w[0]) ? w[0] : kept, w[2]); }
    if (cat == "lock" && !Dry) { var t = Path.Combine(Own, "экран блокировки.txt"); if (File.Exists(t)) { var p = File.ReadAllText(t).Trim(); if (File.Exists(p)) { Lock(p); Spot(); } } }
  }
  void Spot() { // the picture is set first: setting one switches the daily pictures off, their own switch comes after
    foreach (var l in File.ReadAllLines(Path.Combine(Own, "значения.txt"))) { var p = l.Split('\t'); if (p.Length == 5 && p[0] == "lock" && p[3] == "DWord") Set(p[1], p[2], int.Parse(p[4]), RegistryValueKind.DWord); }
  }
  /// Everything back to the user's own look; the browser and its presets stay.
  public string RestoreAll() { if (Applied == "") return null; string err = null; foreach (var c in Order) try { Restore(c); } catch (Exception e) { err = "Не всё вернулось: " + e.Message; } if (err == null) File.Delete(Mark); return err; }

  // ---- a preset's look
  Dictionary<string, string> Theme(Preset p) { var r = new Dictionary<string, string>(); var f = Path.Combine(p.Dir, @"windows\theme.txt"); if (File.Exists(f)) foreach (var l in File.ReadAllLines(f)) { var i = l.IndexOf('='); if (i > 0) r[l.Substring(0, i).Trim().TrimStart('\uFEFF')] = l.Substring(i + 1).Trim(); } return r; }
  public string Apply(Preset p, Action<string> say) {
    if (Applied == "") Capture(); File.WriteAllText(Mark, p.Key, new UTF8Encoding(false)); var bad = new List<string>();
    foreach (var c in Order) if (On(c)) { say("Меняю: " + CatNames[Array.IndexOf(Cats, c)].ToLower() + "…"); try { One(p, c); } catch (Exception e) { bad.Add(CatNames[Array.IndexOf(Cats, c)].ToLower() + " (" + e.Message.Trim() + ")"); } }
    return bad.Count == 0 ? null : "Не поменялось: " + string.Join(", ", bad);
  }
  /// One switch on the page: this part follows the preset from now on, or is the user's own again.
  public void Part(Preset p, string cat, bool on) { if (on) One(p, cat); else Restore(cat); if (cat == "wallpaper") { if (On("colors")) One(p, "colors"); else Restore("colors"); } }
  /// Writes the colours, and once more if Windows replaced them meanwhile.
  void Hold(Action write) { RegistryValueKind k; Func<string> now = () => string.Join(",", Values("colors").Select(x => { var v = Get(x.Key, x.Value, out k); return v is byte[] ? Convert.ToBase64String((byte[])v) : v + ""; })); for (int i = 0; i < 4; i++) { write(); if (Dry) return; var want = now(); PushColors(); Thread.Sleep(1300); if (now() == want) return; } }
  public void One(Preset p, string cat) {
    var w = Path.Combine(p.Dir, "windows"); var t = Theme(p); string v;
    if (cat == "panel") Panel(p);
    else if (cat == "colors") Hold(() => Colors(p));
    else if (cat == "cursor") { var d = Path.Combine(w, "cursors"); if (!File.Exists(Path.Combine(d, "Arrow.cur"))) return; foreach (var n in Pointers) { var f = Path.Combine(d, n + (n == "Wait" || n == "AppStarting" ? ".ani" : ".cur")); if (File.Exists(f)) Set(Cur, n, f, RegistryValueKind.ExpandString); } Set(Cur, "", "Пресет: " + p.Title, RegistryValueKind.String); Dw(Cur, "Scheme Source", 0); Pointer(); }
    else if (cat == "sounds") { foreach (var kv in Tunes) { var f = Path.Combine(w, "sounds", kv.Value + ".wav"); if (File.Exists(f)) Set(Snd + kv.Key + @"\.Current", "", f, RegistryValueKind.ExpandString); } }
    else if (cat == "lock") { var f = Path.Combine(w, "still.jpg"); if (File.Exists(f) && !Dry) { Lock(f); Dw(Cdm, "RotatingLockScreenEnabled", 0); } }
    else if (cat == "wallpaper") { string live = null; if (t.TryGetValue("wallpaper", out v)) foreach (var one in v.Split('|')) { live = one.StartsWith("we:") ? Workshop(one.Substring(3)) : Path.GetFullPath(Path.Combine(w, one)); if (live != null && File.Exists(live)) break; live = null; } Wall(Path.Combine(w, "still.jpg"), Ready(live, p)); }
  }

  // ---- colours
  static Color Mix(Color a, Color b, double t) { return Color.FromRgb((byte)Math.Round(a.R + (b.R - a.R) * t), (byte)Math.Round(a.G + (b.G - a.G) * t), (byte)Math.Round(a.B + (b.B - a.B) * t)); }
  static uint Abgr(Color c) { return 0xFF000000u | (uint)c.B << 16 | (uint)c.G << 8 | c.R; }
  static string Tri(Color c) { return c.R + " " + c.G + " " + c.B; }
  static double Lum(Color c) { Func<byte, double> f = x => { var s = x / 255.0; return s <= .03928 ? s / 12.92 : Math.Pow((s + .055) / 1.055, 2.4); }; return .2126 * f(c.R) + .7152 * f(c.G) + .0722 * f(c.B); }
  /// Darkened until white text on it (or it on white) is easy to read.
  static Color Readable(Color c, Color dark) { for (double t = 0; t < 1; t += .05) { var m = Mix(c, dark, t); if (1.05 / (Lum(m) + .05) >= 4.5) return m; } return dark; }
  void Colors(Preset p) {
    Color a = p.Col["accent"], bg = p.Col["bg"], title = p.Col["active"], b = Readable(a, title); var pal = new[] { Mix(a, System.Windows.Media.Colors.White, .5), a, Mix(a, b, .5), b, Mix(b, bg, .25), Mix(b, bg, .5), Mix(b, bg, .75) };
    var bytes = pal.SelectMany(c => new byte[] { c.R, c.G, c.B, 255 }).Concat(new byte[] { 0x88, 0x17, 0x98, 0 }).ToArray();
    Dw(Desk, "AutoColorization", 0); // or Windows picks the colour from the wallpaper again
    foreach (var n in new[] { "AppsUseLightTheme", "SystemUsesLightTheme" }) Dw(Pers, n, 0); Dw(Pers, "ColorPrevalence", 1);
    Set(Acc, "AccentPalette", bytes, RegistryValueKind.Binary); Dw(Acc, "AccentColorMenu", Abgr(title)); Dw(Acc, "StartColorMenu", Abgr(Mix(title, bg, .5))); // window frames follow this one
    uint argb = 0xC4000000u | (uint)title.R << 16 | (uint)title.G << 8 | title.B; Dw(Dwm, "AccentColor", Abgr(title)); Dw(Dwm, "AccentColorInactive", Abgr(bg)); Dw(Dwm, "ColorizationColor", argb); Dw(Dwm, "ColorizationAfterglow", argb); Dw(Dwm, "ColorPrevalence", 1);
    foreach (var n in new[] { "Hilight", "MenuHilight", "HotTrackingColor" }) Set(Sys, n, Tri(b), RegistryValueKind.String); Set(Sys, "HilightText", "255 255 255", RegistryValueKind.String);
    if (!Dry && File.Exists(TermFile)) { var j = File.ReadAllText(TermFile); var c = p.Col; Action<string, Color> s = (n, x) => j = Regex.Replace(j, "(\"" + n + "\":\\s*\")#[0-9A-Fa-f]{6}", "${1}" + string.Format("#{0:X2}{1:X2}{2:X2}", x.R, x.G, x.B)); s("background", c["bg"]); s("foreground", c["text"]); s("cursorColor", a); s("selectionBackground", c["active"]); File.WriteAllText(TermFile, j, new UTF8Encoding(false)); }
  }
  void PushColors() {
    if (Dry) return; RegistryValueKind k; Func<string, int> c = n => { var s = (Get(Sys, n, out k) as string ?? "0 120 215").Split(' ').Select(int.Parse).ToArray(); return s[0] | s[1] << 8 | s[2] << 16; };
    SetSysColors(4, new[] { 13, 14, 29, 26 }, new[] { c("Hilight"), c("HilightText"), c("MenuHilight"), c("HotTrackingColor") }); IntPtr r;
    foreach (var s in new[] { "ImmersiveColorSet", "WindowsThemeElement" }) SendMessageTimeout((IntPtr)0xFFFF, 0x1A, IntPtr.Zero, s, 2, 300, out r);
  }
  void Pointer() { if (!Dry) SystemParametersInfo(0x57, 0, null, 0); }

  // ---- wallpaper: a still picture for Windows, the live one through Wallpaper Engine when it runs
  void Wall(string still, string live) {
    if (Dry) { Set(Desk, "WallPaper", still, RegistryValueKind.String); return; }
    if (still != "" && File.Exists(still)) SystemParametersInfo(20, 0, still, 3);
    var we = We(); if (we != null && !string.IsNullOrEmpty(live) && File.Exists(live)) Process.Start(new ProcessStartInfo(we, "-control openWallpaper -file \"" + live + "\"") { UseShellExecute = false, WorkingDirectory = Path.GetDirectoryName(we) });
  }
  /// Wallpaper Engine cannot open a video whose path has other than Latin letters: such a one goes into its own projects, under a plain name.
  string Ready(string live, Preset p) {
    if (Dry || live == null || live.All(c => c < 128)) return live; var we = We(); if (we == null) return null;
    var d = Path.Combine(Path.GetDirectoryName(we), @"projects\myprojects\zen-preset-" + Engine.Num(p.Key)); Directory.CreateDirectory(d); var v = Path.Combine(d, "wallpaper" + Path.GetExtension(live)); FileInfo a = new FileInfo(live), b = new FileInfo(v);
    if (!b.Exists || b.Length != a.Length || b.LastWriteTimeUtc != a.LastWriteTimeUtc) File.Copy(live, v, true);
    var j = Path.Combine(p.Dir, "preview.jpg"); if (File.Exists(j)) File.Copy(j, Path.Combine(d, "preview.jpg"), true); var title = string.Concat(("Пресет: " + p.Title).Select(c => c < 128 && c != '"' && c != '\\' ? c.ToString() : "\\u" + ((int)c).ToString("x4")));
    var o = Path.Combine(d, "project.json"); File.WriteAllText(o, "{\n\t\"file\" : \"" + Path.GetFileName(v) + "\",\n\t\"preview\" : \"preview.jpg\",\n\t\"title\" : \"" + title + "\",\n\t\"type\" : \"video\"\n}\n", new UTF8Encoding(false)); return o;
  }
  static string We() { foreach (var n in new[] { "wallpaper64", "wallpaper32" }) foreach (var p in Process.GetProcessesByName(n)) try { return p.MainModule.FileName; } catch (System.ComponentModel.Win32Exception) { } catch (InvalidOperationException) { } return null; }
  static string Workshop(string id) { var we = We(); if (we == null) return null; var i = we.IndexOf(@"\common\", StringComparison.OrdinalIgnoreCase); if (i < 0) return null; var f = Path.Combine(we.Substring(0, i), @"workshop\content\431960", id, "project.json"); return File.Exists(f) ? f : null; }
  static string WeNow() {
    var we = We(); if (we == null) return null; var f = Path.Combine(Path.GetDirectoryName(we), "config.json"); if (!File.Exists(f)) return null;
    var m = Regex.Match(File.ReadAllText(f), "\"wallpaperconfig\"\\s*:\\s*\\{.*?\"file\"\\s*:\\s*\"((?:[^\"\\\\]|\\\\.)*)\"", RegexOptions.Singleline); if (!m.Success) return null;
    var s = Regex.Unescape(m.Groups[1].Value.Replace(@"\/", "/")).Replace('/', '\\'); var j = Path.Combine(Path.GetDirectoryName(s), "project.json"); return File.Exists(j) ? j : s;
  }

  // ---- lock screen
  static void Until(Windows.Foundation.IAsyncInfo op) { for (int i = 0; i < 400 && op.Status == Windows.Foundation.AsyncStatus.Started; i++) Thread.Sleep(20); if (op.Status != Windows.Foundation.AsyncStatus.Completed) throw new IOException("Windows не приняла картинку"); }
  static void Lock(string file) { var f = Windows.Storage.StorageFile.GetFileFromPathAsync(file); Until(f); var s = Windows.System.UserProfile.LockScreen.SetImageFileAsync(f.GetResults()); Until(s); s.GetResults(); }
  static string LockNow(string dir) { var u = Windows.System.UserProfile.LockScreen.OriginalImageFile; if (u == null || !u.IsFile) return ""; var s = u.LocalPath; if (!File.Exists(s)) return ""; if (s.StartsWith(Environment.GetFolderPath(Environment.SpecialFolder.Windows), StringComparison.OrdinalIgnoreCase)) return s; File.Copy(s, Path.Combine(dir, "экран блокировки.jpg"), true); return Path.Combine(dir.Substring(0, dir.Length - 4), "экран блокировки.jpg"); }

  // ---- the WinRust bar
  /// A new file takes the old one's place in one step: the bar never sees half of it, and notices at once.
  public static void Put(string src, string dst) { var t = dst + ".new"; File.Copy(src, t, true); if (File.Exists(dst)) File.Replace(t, dst, null); else File.Move(t, dst); }
  public void TellBar() { if (!Dry) PostMessage((IntPtr)0xFFFF, RegisterWindowMessage("WinRustStyleChanged"), IntPtr.Zero, IntPtr.Zero); }
  public void Panel(Preset p) {
    if (!Directory.Exists(E.WrData)) return; if (OtherStyle()) foreach (var n in Base) { var s = Path.Combine(p.Dir, "winrust", n); if (File.Exists(s)) Put(s, Path.Combine(E.WrData, n)); }
    var c = Path.Combine(p.Dir, @"winrust\colors.txt"); if (File.Exists(c)) Put(c, Path.Combine(E.WrData, "colors.txt"));
    var look = Path.Combine(E.WrData, "windows-looks.txt"); if (File.Exists(look)) { File.Copy(look, look + ".bak", true); File.Delete(look); } // a ready-made look would hide the colours
    var a = Path.Combine(p.Dir, @"winrust\settings-no-aurora.txt"); if (File.Exists(a) && Directory.Exists(E.WrUser)) File.Copy(a, Path.Combine(E.WrUser, "settings-no-aurora.txt"), true);
    var f = Path.Combine(p.Dir, @"winrust\panel.txt"); if (File.Exists(f)) Put(f, Path.Combine(E.WrData, "panel.txt")); TellBar();
  }
  /// Whether the installed bar knows panel.txt (the official WinRust does not).
  public bool BarKnows() {
    var f = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), @"topbar\topbar.exe"); if (!File.Exists(f)) return false; var want = Encoding.ASCII.GetBytes("panel.txt"); byte[] b; using (var s = new FileStream(f, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete)) { b = new byte[s.Length]; int n = 0, r; while ((r = s.Read(b, n, b.Length - n)) > 0) n += r; }
    for (int i = Array.IndexOf(b, want[0]); i >= 0 && i < b.Length - want.Length; i = Array.IndexOf(b, want[0], i + 1)) { int j = 1; while (j < want.Length && b[i + j] == want[j]) j++; if (j == want.Length) return true; } return false;
  }
}

// panel.txt and the size lines of glass.txt
class Pan {
  public static readonly string[] Keys = { "fill", "color", "color2", "shape", "split", "link", "knot1", "knot2", "wind", "scene", "folders", "border", "border_color", "glow", "motif", "motif_alpha", "gap", "wide", "menus" };
  public Dictionary<string, string> V = new Dictionary<string, string>();
  public static Pan Read(string file) { var p = new Pan(); foreach (var k in Keys) p.V[k] = ""; p.V["fill"] = "0"; p.V["motif_alpha"] = "40"; p.V["gap"] = "4"; p.V["menus"] = "1"; p.V["knot1"] = "1"; p.V["knot2"] = "4"; try { if (File.Exists(file)) foreach (var l in File.ReadAllLines(file)) { var i = l.IndexOf('='); if (i > 0 && p.V.ContainsKey(l.Substring(0, i))) p.V[l.Substring(0, i)] = l.Substring(i + 1).Trim(); } } catch (IOException) { } return p; }
  public int N(string k) { int n; return int.TryParse(V[k], out n) ? n : 0; }
  public bool Has(string k) { return Regex.IsMatch(V[k], "^[0-9A-Fa-f]{6}$"); }
  public Color C(string k, Color auto) { if (!Has(k)) return auto; var v = Convert.ToUInt32(V[k], 16); return Color.FromRgb((byte)(v >> 16), (byte)(v >> 8), (byte)v); }
  public void Save(string file) { var t = file + ".tmp"; File.WriteAllText(t, string.Join("\n", Keys.Where(k => V[k] != "").Select(k => k + "=" + V[k])) + "\n", new UTF8Encoding(false)); Win.Put(t, file); File.Delete(t); }
  public static int Glass(string wr, string key, int def) { var f = Path.Combine(wr, "glass.txt"); try { if (File.Exists(f)) { var m = Regex.Match(File.ReadAllText(f), "^" + key + @"=(\d+)", RegexOptions.Multiline); if (m.Success) return int.Parse(m.Groups[1].Value); } } catch (IOException) { } return def; }
  public static void SetGlass(string wr, string key, int v) { var f = Path.Combine(wr, "glass.txt"); if (!File.Exists(f)) return; var s = File.ReadAllText(f); var re = new Regex("^" + key + @"=\d+", RegexOptions.Multiline); s = re.IsMatch(s) ? re.Replace(s, key + "=" + v) : s.TrimEnd() + "\n" + key + "=" + v + "\n"; var t = f + ".tmp"; File.WriteAllText(t, s, new UTF8Encoding(false)); Win.Put(t, f); File.Delete(t); }
}
