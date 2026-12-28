using System; using System.Collections.Generic; using System.IO.Compression; using System.IO; using System.Linq; using System.Net; using System.Reflection; using System.Security.Cryptography; using System.Text; using System.Text.RegularExpressions;

// Updates from GitHub, and the first download: the program alone is enough, it fetches the rest. "обновления.txt" beside it may
// name another repository ("owner/name"), or "нет" for none. Its folder "app" holds the files themselves and "files.txt": the version, then "sha256 size path" for each of them. Only what
// differs is downloaded, checked against its sum and put in place at the end, all of it or nothing. A file the user changed
// (the panel page writes panel.txt) is left alone. Nothing about the user or the computer is sent.
class Upd {
  public class Item { public string Sum, Path; public long Size; }
  public string Root, Feed, Version; public List<Item> News = new List<Item>(); public int Kept;
  List<Item> remote = new List<Item>();
  string Seen { get { return Path.Combine(Root, "files-installed.txt"); } }
  public long Bytes { get { return News.Sum(i => i.Size); } }

  const string Home = "Jimmy-Belson/zen-winrust-presets"; const int Many = 40; // more files than that come as one archive
  string Repo() {
    var f = Path.Combine(Root, "обновления.txt"); var r = File.Exists(f) ? File.ReadAllLines(f).Select(l => l.Trim()).FirstOrDefault(l => l != "" && !l.StartsWith("#")) ?? Home : Home;
    r = Regex.Replace(r, @"^https://github\.com/", "").TrimEnd('/'); return Regex.IsMatch(r, @"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$") ? r : null;
  }
  public string Base() { if (Feed != null) return Feed.TrimEnd('/') + "/"; var r = Repo(); return r == null ? null : "https://raw.githubusercontent.com/" + r + "/main/app/"; }
  static WebClient Web() { ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072; var w = new WebClient { Encoding = Encoding.UTF8 }; w.Headers[HttpRequestHeader.UserAgent] = "Presets"; w.CachePolicy = new System.Net.Cache.RequestCachePolicy(System.Net.Cache.RequestCacheLevel.NoCacheNoStore); return w; }
  static string Sum(string f) { using (var s = new FileStream(f, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete)) using (var h = SHA256.Create()) return string.Concat(h.ComputeHash(s).Select(b => b.ToString("x2"))); }
  /// Only names that stay inside our folder.
  static bool Safe(string p) { return p != "" && !Path.IsPathRooted(p) && p.IndexOfAny(new[] { ':', '\\', '*', '?', '"', '<', '>', '|' }) < 0 && p.Split('/').All(s => s != "" && s != "." && s != ".." && s == s.Trim() && !s.EndsWith(".")); }
  public static List<Item> Parse(string text, out string version) {
    var lines = text.TrimStart('\uFEFF').Split('\n').Select(l => l.TrimEnd('\r')).Where(l => l != "").ToList(); version = lines.Count > 0 && lines[0].StartsWith("version ") ? lines[0].Substring(8).Trim() : null; var r = new List<Item>(); if (version == null) throw new InvalidDataException("в репозитории нет списка файлов");
    foreach (var l in lines.Skip(1)) { var m = Regex.Match(l, "^([0-9a-f]{64}) ([0-9]{1,12}) (.+)$"); if (!m.Success || !Safe(m.Groups[3].Value)) throw new InvalidDataException("список файлов повреждён"); r.Add(new Item { Sum = m.Groups[1].Value, Size = long.Parse(m.Groups[2].Value), Path = m.Groups[3].Value }); }
    return r;
  }
  string Local(string p) { return Path.Combine(Root, p.Replace('/', '\\')); }

  /// Asks the repository; true when there is something new.
  public bool Look() {
    var from = Base(); News.Clear(); Kept = 0; if (from == null) return false; string v; using (var w = Web()) remote = Parse(w.DownloadString(from + "files.txt"), out v); Version = v;
    var had = new Dictionary<string, string>(); if (File.Exists(Seen)) try { string o; foreach (var i in Parse(File.ReadAllText(Seen), out o)) had[i.Path] = i.Sum; } catch (InvalidDataException) { }
    foreach (var i in remote) { var f = Local(i.Path); if (!File.Exists(f)) { News.Add(i); continue; } var now = new FileInfo(f).Length == i.Size ? Sum(f) : null; if (now == i.Sum) continue;
      string was; bool known = had.TryGetValue(i.Path, out was); bool own = known ? (now ?? Sum(f)) != was : i.Path.EndsWith("/winrust/panel.txt"); if (own) { Kept++; continue; } News.Add(i); }
    if (News.Count == 0) Remember(); return News.Count > 0;
  }
  void Remember() { try { File.WriteAllText(Seen, "version " + Version + "\n" + string.Concat(remote.Where(i => File.Exists(Local(i.Path))).Select(i => i.Sum + " " + i.Size + " " + i.Path + "\n")), new UTF8Encoding(false)); } catch (IOException) { } catch (UnauthorizedAccessException) { } }

  /// Downloads what is new and puts it in place. Null when all is well.
  public string Take(Action<string> say) {
    var from = Base(); if (from == null) return "Не указан репозиторий."; var tmp = Path.Combine(Root, "обновление"); var moved = new List<string>();
    try {
      // named by their sums: what came whole the last time is not fetched again
      Directory.CreateDirectory(tmp); Func<Item, string> at = i => Path.Combine(tmp, i.Sum); Func<Item, bool> have = i => File.Exists(at(i)) && new FileInfo(at(i)).Length == i.Size && Sum(at(i)) == i.Sum;
      var need = News.GroupBy(i => i.Sum).Select(g => g.First()).Where(i => !have(i)).ToList(); int n = 0;
      if (Feed == null && need.Count > Many) Whole(need, at, tmp, say);
      foreach (var i in need) { n++; if (have(i)) continue; say("Скачиваю " + n + " из " + need.Count + "…"); for (int go = 1; ; go++) try { using (var w = Web()) w.DownloadFile(from + string.Join("/", i.Path.Split('/').Select(Uri.EscapeDataString)), at(i)); break; } catch (WebException) { if (go == 3) throw; System.Threading.Thread.Sleep(1500 * go); }
        if (!have(i)) { File.Delete(at(i)); return "Файл скачался с ошибкой, ничего не изменено: " + i.Path; } }
      say("Раскладываю файлы…");
      foreach (var i in News) { var f = Local(i.Path); Directory.CreateDirectory(Path.GetDirectoryName(f)); var old = f + ".before"; if (File.Exists(old)) File.Delete(old); if (File.Exists(f)) File.Move(f, old); moved.Add(f); File.Copy(at(i), f); } // a running program can be renamed, so this one too
    } catch (Exception e) {
      if (!(e is IOException || e is UnauthorizedAccessException || e is WebException)) throw;
      foreach (var f in moved) try { if (File.Exists(f)) File.Delete(f); if (File.Exists(f + ".before")) File.Move(f + ".before", f); } catch (Exception) { }
      return "Обновление не поставилось, всё осталось как было: " + e.Message;
    }
    try { Directory.Delete(tmp, true); } catch (Exception) { }
    foreach (var f in moved) try { File.Delete(f + ".before"); } catch (Exception) { } // the running program goes at the next start
    Remember(); return null;
  }
  /// The whole repository in one archive: one request instead of hundreds.
  void Whole(List<Item> need, Func<Item, string> at, string tmp, Action<string> say) {
    var zip = Path.Combine(tmp, "all.zip"); var ask = (HttpWebRequest)WebRequest.Create("https://codeload.github.com/" + Repo() + "/zip/refs/heads/main"); ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072; ask.UserAgent = "Presets"; ask.Timeout = 30000; ask.ReadWriteTimeout = 60000;
    using (var r = ask.GetResponse()) using (var s = r.GetResponseStream()) using (var o = File.Create(zip)) { var b = new byte[1 << 16]; long all = 0, told = -1; int k; while ((k = s.Read(b, 0, b.Length)) > 0) { o.Write(b, 0, k); all += k; if (all >> 20 != told) { told = all >> 20; say("Скачиваю: " + told + " МБ примерно из " + (need.Sum(i => i.Size) >> 20) + "…"); } } }
    say("Распаковываю…"); var want = need.ToDictionary(i => i.Path); using (var z = ZipFile.OpenRead(zip)) foreach (var e in z.Entries) { var p = e.FullName; int c = p.IndexOf("/app/", StringComparison.Ordinal); Item i; if (c > 0 && p.IndexOf('/') == c && want.TryGetValue(p.Substring(c + 5), out i)) e.ExtractToFile(at(i), true); }
    File.Delete(zip);
  }
  public static void Sweep(string root) { foreach (var f in new[] { "Пресеты.exe.before" }) try { var p = Path.Combine(root, f); if (File.Exists(p)) File.Delete(p); } catch (Exception) { } }
}
