using System; using System.Collections.Generic; using System.Diagnostics; using System.IO; using System.Linq; using System.Security.Cryptography; using System.Text; using System.Threading;
using Path = System.IO.Path;

// The two WinRust programs that can draw shapes, knots and the evening: folder "программы" beside this one. They are built from
// WinRust 0.9.0 and take the place of the same programs of that version only; what was there is kept in "программы\прежние".
class Kit {
  public const string Version = "0.9.0", Page = "https://github.com/HuhDept/WinRust/releases/tag/v0.9.0";
  public string Root, Prog = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), Known; public bool Dry; // tests: another Program Files, nothing is started or stopped
  class Item { public string Name, Hash; public Item(string n, string h) { Name = n; Hash = h; } }
  static readonly Item[] Items = { new Item("topbar", KitHash.Topbar), new Item("rust-explorer", KitHash.Explorer) };
  public string Src { get { return Path.Combine(Root, "программы"); } }
  string Kept { get { return Path.Combine(Src, "прежние"); } }
  string Dst(Item i) { return Path.Combine(Prog, i.Name, i.Name + ".exe"); }

  readonly Dictionary<string, string> seen = new Dictionary<string, string>();
  string Hash(string f) {
    var n = new FileInfo(f); if (!n.Exists) return ""; var k = f + "|" + n.Length + "|" + n.LastWriteTimeUtc.Ticks; string h; if (seen.TryGetValue(k, out h)) return h;
    using (var s = new FileStream(f, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete)) using (var a = SHA256.Create()) h = string.Concat(a.ComputeHash(s).Select(b => b.ToString("X2"))); return seen[k] = h;
  }
  string Installed() { if (Known != null) return Known; using (var k = Microsoft.Win32.Registry.LocalMachine.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\WinRust")) return k == null ? "" : k.GetValue("DisplayVersion") as string ?? ""; }
  /// "ready": ours are in place; "none": no WinRust; "other": another version of it; "lost": ours are not beside the program; "can": they can be put in.
  public string State() {
    try {
      if (!File.Exists(Dst(Items[0]))) return "none"; var here = Items.Where(i => File.Exists(Dst(i))).ToArray(); if (here.All(i => Hash(Dst(i)) == i.Hash)) return "ready";
      if (Installed() != Version) return "other"; return here.All(i => Hash(Path.Combine(Src, i.Name + ".exe")) == i.Hash) ? "can" : "lost";
    } catch (IOException) { return "lost"; } catch (UnauthorizedAccessException) { return "lost"; }
  }

  // ---- WinRust renews itself once an hour and would put its plain programs over ours: with ours in place that is off
  const string Arp = @"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\WinRust";
  string Fake { get { return Path.Combine(Prog, "auto.txt"); } } // tests
  string Mark { get { return Path.Combine(Kept, "автообновление было включено.txt"); } }
  /// Whether WinRust renews itself.
  public bool Auto() { try { if (Dry) return !File.Exists(Fake) || File.ReadAllText(Fake) != "0"; using (var k = Microsoft.Win32.Registry.LocalMachine.OpenSubKey(Arp)) return k != null && !0.Equals(k.GetValue("AutoUpdate")); } catch (Exception) { return false; } }
  void Renew(bool on) {
    if (Dry) { File.WriteAllText(Fake, on ? "1" : "0"); return; }
    var exe = Path.Combine(Prog, @"WinRust\WinRust.exe"); if (File.Exists(exe)) try { using (var p = Process.Start(new ProcessStartInfo(exe, "autoupdate " + (on ? "on" : "off")) { UseShellExecute = false, CreateNoWindow = true })) p.WaitForExit(20000); } catch (System.ComponentModel.Win32Exception) { }
    if (Auto() != on) try { using (var k = Microsoft.Win32.Registry.LocalMachine.OpenSubKey(Arp, true)) if (k != null) k.SetValue("AutoUpdate", on ? 1 : 0, Microsoft.Win32.RegistryValueKind.DWord); } catch (Exception) { }
  }
  /// Off while ours are in place; on again with the plain ones, if it was on before.
  void Hold(bool back) { try { if (back) { if (File.Exists(Mark)) { Renew(true); File.Delete(Mark); } } else if (Auto()) { Directory.CreateDirectory(Kept); File.WriteAllText(Mark, "Вернётся вместе с прежними программами WinRust."); Renew(false); } } catch (IOException) { } catch (UnauthorizedAccessException) { } }
  public string Work(bool back) { var err = Swap(back); if (err == null) Hold(back); return err; }

  /// Asks Windows for the permission and runs `Work` there; null = done, else what went wrong.
  public string Elevate(bool back) {
    var log = Path.Combine(Path.GetTempPath(), "presets-" + Guid.NewGuid().ToString("N") + ".txt"); var me = System.Reflection.Assembly.GetExecutingAssembly().Location;
    try { using (var p = Process.Start(new ProcessStartInfo(me, (back ? "--programs-back" : "--programs") + " \"" + log + "\"") { Verb = "runas", UseShellExecute = true })) p.WaitForExit(); }
    catch (System.ComponentModel.Win32Exception) { return "Windows не разрешила замену: панель и проводник остались прежними."; }
    try { if (!File.Exists(log)) return "Замена программ не закончилась."; var t = File.ReadAllText(log).Trim(); File.Delete(log); return t == "ok" ? null : t; } catch (IOException e) { return e.Message; }
  }

  // ---- with the permission
  static void Write(string from, string to) { File.WriteAllBytes(to, File.ReadAllBytes(from)); } // the bytes alone: the mark of a downloaded file stays behind
  static void Task(string what) { try { using (var p = Process.Start(new ProcessStartInfo("schtasks.exe", what + " /tn topbar") { UseShellExecute = false, CreateNoWindow = true })) p.WaitForExit(8000); } catch (System.ComponentModel.Win32Exception) { } }
  List<Process> Running(Item i) { return Process.GetProcessesByName(i.Name).Where(p => { try { return string.Equals(p.MainModule.FileName, Dst(i), StringComparison.OrdinalIgnoreCase); } catch (Exception) { return false; } }).ToList(); }
  bool Restart(Item[] items, bool[] ran) {
    if (Dry) return true; int b = Array.IndexOf(items, Items[0]); bool bar = b >= 0 && ran[b]; if (b >= 0) Task("/end"); foreach (var i in items) foreach (var p in Running(i)) try { p.Kill(); } catch (Exception) { }
    Thread.Sleep(700); if (bar) Task("/run"); for (int n = 0; n < 6 && bar && Running(Items[0]).Count == 0; n++) Thread.Sleep(1000);
    if (bar && Running(Items[0]).Count == 0) try { Process.Start(Dst(Items[0])); } catch (Exception) { }
    for (int n = 0; n < 16; n++) { if (items.Select((i, k) => !ran[k] || Running(i).Count > 0).All(x => x)) break; Thread.Sleep(1000); }
    Thread.Sleep(6000); return items.Select((i, k) => !ran[k] || Running(i).Count > 0).All(x => x);
  }
  string Swap(bool back) {
    var items = Items.Where(i => File.Exists(Dst(i))).ToArray(); if (items.Length == 0 || items[0] != Items[0]) return "WinRust не найден."; if (Installed() != Version) return "Установлена другая версия WinRust, нужна " + Version + ".";
    Func<Item, string> from = i => Path.Combine(back ? Kept : Src, i.Name + ".exe"); if (back) items = items.Where(i => File.Exists(from(i))).ToArray(); if (items.Length == 0) return "Прежних программ нет в папке «программы\\прежние».";
    if (!back) foreach (var i in items) if (Hash(from(i)) != i.Hash) return "Файл " + i.Name + ".exe в папке «программы» повреждён.";
    var todo = items.Where(i => Hash(Dst(i)) != Hash(from(i))).ToArray(); if (todo.Length == 0) return null;
    var ran = todo.Select(i => Running(i).Count > 0).ToArray(); var moved = new List<Item>();
    try {
      if (!back) { Directory.CreateDirectory(Kept); foreach (var i in todo) { var k = Path.Combine(Kept, i.Name + ".exe"); if (!File.Exists(k)) Write(Dst(i), k); } }
      foreach (var i in todo) { var old = Dst(i) + ".before"; if (File.Exists(old)) File.Delete(old); File.Move(Dst(i), old); moved.Add(i); Write(from(i), Dst(i)); if (Hash(Dst(i)) != Hash(from(i))) throw new IOException(i.Name + " записалась не полностью"); } // a running program can be renamed, not overwritten
      if (!Restart(todo, ran)) throw new IOException("программа не запустилась");
      foreach (var i in todo) try { File.Delete(Dst(i) + ".before"); } catch (Exception) { } return null;
    } catch (Exception e) {
      if (!Dry) foreach (var i in moved) foreach (var p in Running(i)) try { p.Kill(); p.WaitForExit(3000); } catch (Exception) { }
      foreach (var i in moved) try { if (File.Exists(Dst(i))) File.Delete(Dst(i)); File.Move(Dst(i) + ".before", Dst(i)); } catch (Exception) { } if (moved.Count > 0) Restart(todo, ran); return "Программы WinRust не заменились, вернул прежние: " + e.Message;
    }
  }
}