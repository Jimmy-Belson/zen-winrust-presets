using System; using System.Collections.Generic; using System.Diagnostics; using System.IO; using System.Linq; using System.Reflection; using System.Runtime.InteropServices; using System.Security.Cryptography; using System.Text; using System.Text.RegularExpressions; using System.Threading; using System.Threading.Tasks;
using System.Windows; using System.Windows.Automation; using System.Windows.Controls; using System.Windows.Data; using System.Windows.Input; using System.Windows.Interop; using System.Windows.Media; using System.Windows.Media.Animation; using System.Windows.Media.Imaging; using System.Windows.Shapes; using System.Windows.Shell; using System.Windows.Threading;
using Path = System.IO.Path;
[assembly: AssemblyTitle("Пресеты Zen, WinRust и Windows")] [assembly: AssemblyProduct("Пресеты Zen и WinRust")] [assembly: AssemblyVersion("3.0.0.0")]

// One preset = a folder "N-name" next to the program: zen\ (files for the profile's chrome folder), winrust\colors.txt, info.txt, preview.jpg, preview.mp4
class Preset {
  public string Dir, Title, About; public Dictionary<string, Color> Col = new Dictionary<string, Color>();
  public string Key { get { return Path.GetFileName(Dir); } }
  /// It dresses all of Windows: the panel, Start, menus, Alt+Tab, the explorer, not only colours and pictures.
  public bool Full { get { try { return File.ReadAllLines(Path.Combine(Dir, @"winrust\panel.txt")).Any(l => l.StartsWith("scene=") && l.Substring(6).Trim() != "0"); } catch (IOException) { return false; } catch (UnauthorizedAccessException) { return false; } } }
  public static readonly string[] Names = { "bg", "line", "hover", "active", "accent", "text", "dim" };
  public static Dictionary<string, Color> Read(string file) {
    var r = new Dictionary<string, Color>(); var def = new[] { 0x17141CU, 0x3A3444U, 0x262130U, 0x352D45U, 0xB79CFFU, 0xF3EEFAU, 0xA79FB5U };
    for (int i = 0; i < 7; i++) r[Names[i]] = Hex(def[i]);
    try { foreach (var l in File.ReadAllLines(file)) { var p = l.Split('='); uint v; if (p.Length == 2 && r.ContainsKey(p[0].Trim()) && uint.TryParse(p[1].Trim(), System.Globalization.NumberStyles.HexNumber, null, out v)) r[p[0].Trim()] = Hex(v); } } catch (IOException) { } catch (UnauthorizedAccessException) { }
    return r;
  }
  static Color Hex(uint v) { return Color.FromRgb((byte)(v >> 16), (byte)(v >> 8), (byte)v); }
}

class Engine {
  public string Root, Profile, Zen, WrData = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData), "WinRust"), WrUser = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "WinRust");
  public readonly Win W; public readonly Kit K = new Kit(); public Engine() { W = new Win(this); }
  public bool LeaveZen; // tests: work on a copy, do not touch the running browser
  public string Chrome { get { return Path.Combine(Profile, "chrome"); } }

  public List<Preset> Load() {
    var l = new List<Preset>(); foreach (var d in Directory.GetDirectories(Root)) { if (!File.Exists(Path.Combine(d, @"zen\userChrome.css"))) continue;
      var p = new Preset { Dir = d }; var info = Path.Combine(d, "info.txt"); var t = File.Exists(info) ? File.ReadAllLines(info) : new string[0]; var n = Regex.Replace(p.Key, @"^\d+-", "");
      p.Title = t.Length > 0 && t[0].Trim() != "" ? t[0].Trim() : n.Length > 0 ? char.ToUpper(n[0]) + n.Substring(1) : p.Key; p.About = t.Length > 1 ? t[1].Trim() : ""; p.Col = Preset.Read(Path.Combine(d, @"winrust\colors.txt")); l.Add(p); }
    return l.OrderBy(p => Num(p.Key)).ThenBy(p => p.Key).ToList();
  }
  public static int Num(string k) { var m = Regex.Match(k, @"^(\d+)-"); return m.Success ? int.Parse(m.Groups[1].Value) : 9999; }

  public void Find() {
    if (Profile == null) { var root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "zen"); var ini = Path.Combine(root, "profiles.ini"); var best = DateTime.MinValue;
      if (File.Exists(ini)) { string path = null; bool rel = true; foreach (var l in File.ReadAllLines(ini).Concat(new[] { "[end]" })) {
          if (l.StartsWith("[")) { if (path != null) { var d = rel ? Path.Combine(root, path.Replace('/', '\\')) : path; var f = Path.Combine(d, "prefs.js"); if (File.Exists(f) && File.GetLastWriteTime(f) > best) { best = File.GetLastWriteTime(f); Profile = d; } } path = null; rel = true; }
          else if (l.StartsWith("Path=")) path = l.Substring(5).Trim(); else if (l.StartsWith("IsRelative=")) rel = l.Trim().EndsWith("1"); } } }
    if (Zen == null) foreach (var h in new[] { Microsoft.Win32.Registry.CurrentUser, Microsoft.Win32.Registry.LocalMachine }) using (var k = h.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\zen.exe")) { var v = k == null ? null : k.GetValue(null) as string; if (Zen == null && v != null && File.Exists(v.Trim('"'))) Zen = v.Trim('"'); }
  }

  static string Hash(string f) { using (var s = new FileStream(f, FileMode.Open, FileAccess.Read, FileShare.ReadWrite)) using (var h = SHA1.Create()) return Convert.ToBase64String(h.ComputeHash(s)); }
  static readonly string[] Mark = { "userChrome.css", "home.html" };
  public Preset Current(List<Preset> all) {
    if (Profile == null) return null; try { return all.FirstOrDefault(p => Mark.All(m => { var a = Path.Combine(p.Dir, "zen", m); var b = Path.Combine(Chrome, m); return File.Exists(a) && File.Exists(b) && Hash(a) == Hash(b); })); } catch (IOException) { return null; }
  }

  static List<Process> ZenProcs() { return Process.GetProcessesByName("zen").ToList(); }
  // Returns null when all is well, otherwise a message for the user.
  public string Apply(Preset p, List<Preset> all, Action<string> say) {
    var err = W.On("zen") && Current(all) != p ? Browser(p, all, say) : null; if (err != null && err.StartsWith("Zen не закрылся")) return err;
    string win; try { win = W.Apply(p, say); } catch (Exception e) { if (!(e is IOException || e is UnauthorizedAccessException)) throw; win = "Windows: " + e.Message; }
    return err == null ? win : win == null ? err : err + " " + win;
  }
  string Browser(Preset p, List<Preset> all, Action<string> say) {
    if (Profile == null || !Directory.Exists(Profile)) return "Zen не найден, остальное включено. Установите Zen, откройте один раз и нажмите пресет снова.";
    var src = Directory.GetFiles(Path.Combine(p.Dir, "zen")).Where(f => Path.GetFileName(f) != "prefs.txt").ToList(); string exe = Zen;
    bool was = !LeaveZen && ZenProcs().Count > 0;
    if (was) { say("Закрываю Zen…"); foreach (var z in ZenProcs()) try { exe = z.MainModule.FileName; break; } catch (System.ComponentModel.Win32Exception) { } catch (InvalidOperationException) { }
      for (int i = 0; i < 25 && ZenProcs().Count > 0; i++) { foreach (var z in ZenProcs()) try { if (z.MainWindowHandle != IntPtr.Zero) z.CloseMainWindow(); } catch (InvalidOperationException) { } Thread.Sleep(800); }
      if (ZenProcs().Count > 0) return "Zen не закрылся: возможно, он о чём-то спрашивает. Закройте его сами и нажмите ещё раз. Ничего не изменено."; }
    string err = null;
    try {
      say("Меняю оформление…"); Directory.CreateDirectory(Chrome);
      if (Current(all) == null && File.Exists(Path.Combine(Chrome, "userChrome.css"))) SaveOwn(all, src);
      // all new files are written next to the old ones first: a full disk or a missing file leaves the old look whole
      var tmp = new List<string>(); try { foreach (var f in src) { var t = Path.Combine(Chrome, Path.GetFileName(f) + ".new"); tmp.Add(t); File.Copy(f, t, true); } }
      catch { foreach (var t in tmp) if (File.Exists(t)) File.Delete(t); throw; }
      foreach (var t in tmp) { var d = t.Substring(0, t.Length - 4); if (File.Exists(d)) File.Delete(d); File.Move(t, d); }
      Prefs();
    } catch (Exception e) { if (!(e is IOException || e is UnauthorizedAccessException)) throw; err = "Не получилось: " + e.Message; }
    if (was && exe != null) { say("Открываю Zen…"); Process.Start(new ProcessStartInfo(exe) { WorkingDirectory = Path.GetDirectoryName(exe), UseShellExecute = true }); }
    return err;
  }
  // A look that is no preset yet is never lost: it becomes one.
  void SaveOwn(List<Preset> all, List<string> src) {
    int n = all.Count == 0 ? 1 : all.Select(p => Num(p.Key)).Where(v => v < 9999).DefaultIfEmpty(0).Max() + 1; var d = Path.Combine(Root, n + "-мой вид"); Directory.CreateDirectory(Path.Combine(d, "zen")); Directory.CreateDirectory(Path.Combine(d, "winrust"));
    foreach (var name in src.Select(f => Path.GetFileName(f)).Concat(new[] { "home.mp4", "home.webm", "home.html" }).Distinct()) { var f = Path.Combine(Chrome, name); if (File.Exists(f)) File.Copy(f, Path.Combine(d, "zen", name), true); }
    var c = Path.Combine(WrData, "colors.txt"); if (File.Exists(c)) File.Copy(c, Path.Combine(d, @"winrust\colors.txt"), true); var still = Path.Combine(d, @"zen\sub-still.jpg"); if (File.Exists(still)) File.Copy(still, Path.Combine(d, "preview.jpg"), true);
    File.WriteAllText(Path.Combine(d, "info.txt"), "Мой вид\r\nСохранён " + DateTime.Now.ToString("dd.MM.yyyy HH:mm"), new UTF8Encoding(false));
  }
  void Prefs() {
    var f = Path.Combine(Profile, "prefs.js"); if (!File.Exists(f)) return; var t = File.ReadAllText(f); var o = t;
    var want = new Dictionary<string, string> { { "toolkit.legacyUserProfileCustomizations.stylesheets", "true" }, { "browser.startup.homepage", "\"" + new Uri(Path.Combine(Chrome, "home.html")).AbsoluteUri + "\"" } };
    foreach (var k in want) { var re = new Regex("^user_pref\\(\"" + Regex.Escape(k.Key) + "\", (.*)\\);\\r?\\n?", RegexOptions.Multiline); var m = re.Match(t); if (m.Success && Uri.UnescapeDataString(m.Groups[1].Value) == Uri.UnescapeDataString(k.Value)) continue; t = re.Replace(t, "").TrimEnd() + "\nuser_pref(\"" + k.Key + "\", " + k.Value + ");\n"; }
    if (t != o) File.WriteAllText(f, t, new UTF8Encoding(false));
  }
}

class Card { public Preset P; public Border Box; public Button Go; public MediaElement Vid; public Grid Shot; }

class Main : Window {
  [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int n);
  readonly Engine E; List<Preset> all; Preset cur; bool busy; readonly List<Card> cards = new List<Card>(); readonly WrapPanel list = new WrapPanel { HorizontalAlignment = HorizontalAlignment.Center }; readonly TextBlock status = new TextBlock { VerticalAlignment = VerticalAlignment.Center, TextTrimming = TextTrimming.CharacterEllipsis, FontSize = 13 };
  const double CW = 304;
  const string Tick = "<Style xmlns='http://schemas.microsoft.com/winfx/2006/xaml/presentation' xmlns:x='http://schemas.microsoft.com/winfx/2006/xaml' TargetType='CheckBox'><Setter Property='Foreground' Value='{DynamicResource text}'/><Setter Property='Cursor' Value='Hand'/><Setter Property='FocusVisualStyle'><Setter.Value><Style><Setter Property='Control.Template'><Setter.Value><ControlTemplate><Rectangle StrokeThickness='2' Stroke='{DynamicResource text}' RadiusX='6' RadiusY='6' Margin='-4,-2'/></ControlTemplate></Setter.Value></Setter></Style></Setter.Value></Setter><Setter Property='Template'><Setter.Value><ControlTemplate TargetType='CheckBox'><DockPanel Background='Transparent'><Border x:Name='b' Width='34' Height='18' CornerRadius='9' Background='{DynamicResource hover}' BorderBrush='{DynamicResource dim}' BorderThickness='1' VerticalAlignment='Center'><Ellipse x:Name='k' Width='10' Height='10' Fill='{DynamicResource dim}' HorizontalAlignment='Left' Margin='3,0'/></Border><ContentPresenter Margin='8,0,0,1' VerticalAlignment='Center' RecognizesAccessKey='False'/></DockPanel><ControlTemplate.Triggers><Trigger Property='IsChecked' Value='True'><Setter TargetName='b' Property='Background' Value='{DynamicResource accent}'/><Setter TargetName='b' Property='BorderBrush' Value='{DynamicResource accent}'/><Setter TargetName='k' Property='Fill' Value='{DynamicResource bg}'/><Setter TargetName='k' Property='HorizontalAlignment' Value='Right'/></Trigger><Trigger Property='IsEnabled' Value='False'><Setter Property='Opacity' Value='.5'/></Trigger></ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter></Style>";
  const string Rail = "<Style xmlns='http://schemas.microsoft.com/winfx/2006/xaml/presentation' xmlns:x='http://schemas.microsoft.com/winfx/2006/xaml' TargetType='Slider'><Setter Property='Cursor' Value='Hand'/><Setter Property='FocusVisualStyle'><Setter.Value><Style><Setter Property='Control.Template'><Setter.Value><ControlTemplate><Rectangle StrokeThickness='2' Stroke='{DynamicResource text}' RadiusX='6' RadiusY='6' Margin='-4,-2'/></ControlTemplate></Setter.Value></Setter></Style></Setter.Value></Setter><Setter Property='Template'><Setter.Value><ControlTemplate TargetType='Slider'><Grid Height='22' Background='Transparent'><Border Height='4' CornerRadius='2' Background='{DynamicResource line}'/><Track x:Name='PART_Track'><Track.DecreaseRepeatButton><RepeatButton Command='Slider.DecreaseLarge' Focusable='False'><RepeatButton.Template><ControlTemplate TargetType='RepeatButton'><Grid Background='Transparent'><Border Height='4' CornerRadius='2' Background='{DynamicResource accent}'/></Grid></ControlTemplate></RepeatButton.Template></RepeatButton></Track.DecreaseRepeatButton><Track.IncreaseRepeatButton><RepeatButton Command='Slider.IncreaseLarge' Focusable='False'><RepeatButton.Template><ControlTemplate TargetType='RepeatButton'><Border Background='Transparent'/></ControlTemplate></RepeatButton.Template></RepeatButton></Track.IncreaseRepeatButton><Track.Thumb><Thumb><Thumb.Template><ControlTemplate TargetType='Thumb'><Ellipse x:Name='e' Width='16' Height='16' Fill='{DynamicResource accent}' Stroke='{DynamicResource bg}' StrokeThickness='3'/><ControlTemplate.Triggers><Trigger Property='IsMouseOver' Value='True'><Setter TargetName='e' Property='StrokeThickness' Value='2'/></Trigger></ControlTemplate.Triggers></ControlTemplate></Thumb.Template></Thumb></Track.Thumb></Track></Grid></ControlTemplate></Setter.Value></Setter></Style>";
  const string Bar = "<Style xmlns='http://schemas.microsoft.com/winfx/2006/xaml/presentation' xmlns:x='http://schemas.microsoft.com/winfx/2006/xaml' TargetType='ScrollBar'><Setter Property='Width' Value='10'/><Setter Property='MinWidth' Value='10'/><Setter Property='Template'><Setter.Value><ControlTemplate TargetType='ScrollBar'><Border Background='Transparent'><Track x:Name='PART_Track' IsDirectionReversed='True'><Track.Thumb><Thumb><Thumb.Template><ControlTemplate TargetType='Thumb'><Border x:Name='b' Margin='2' CornerRadius='3' Background='{DynamicResource line}'/><ControlTemplate.Triggers><Trigger Property='IsMouseOver' Value='True'><Setter TargetName='b' Property='Background' Value='{DynamicResource dim}'/></Trigger></ControlTemplate.Triggers></ControlTemplate></Thumb.Template></Thumb></Track.Thumb></Track></Border></ControlTemplate></Setter.Value></Setter></Style>";

  public Main(Engine e) {
    E = e; Title = "Пресеты Zen и WinRust"; Width = 1012; Height = 836; MinWidth = 420; MinHeight = 400; WindowStartupLocation = WindowStartupLocation.CenterScreen; FontFamily = new FontFamily("Segoe UI Variable Text, Segoe UI"); FontSize = 14; UseLayoutRounding = true; TextOptions.SetTextFormattingMode(this, TextFormattingMode.Display);
    WindowChrome.SetWindowChrome(this, new WindowChrome { CaptionHeight = 56, GlassFrameThickness = new Thickness(0, 0, 0, 1), CornerRadius = new CornerRadius(0), ResizeBorderThickness = new Thickness(6), UseAeroCaptionButtons = false });
    SourceInitialized += (s, a) => { int round = 2, dark = 1; var h = new WindowInteropHelper(this).Handle; DwmSetWindowAttribute(h, 33, ref round, 4); DwmSetWindowAttribute(h, 20, ref dark, 4); };
    foreach (var c in Preset.Read(Path.Combine(E.WrData, "colors.txt"))) Resources[c.Key] = new SolidColorBrush(c.Value);
    SetResourceReference(BackgroundProperty, "bg"); SetResourceReference(ForegroundProperty, "text"); Resources[typeof(System.Windows.Controls.Primitives.ScrollBar)] = System.Windows.Markup.XamlReader.Parse(Bar); Resources[typeof(CheckBox)] = System.Windows.Markup.XamlReader.Parse(Tick); Resources[typeof(Slider)] = System.Windows.Markup.XamlReader.Parse(Rail);

    var head = new DockPanel { Height = 56, LastChildFill = true }; var close = Cap("\uE8BB", "Закрыть", () => Close()); var min = Cap("\uE921", "Свернуть", () => WindowState = WindowState.Minimized); DockPanel.SetDock(close, Dock.Right); DockPanel.SetDock(min, Dock.Right); head.Children.Add(close); head.Children.Add(min);
    var tabs = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(12, 0, 0, 0) }; tab = new[] { Tab("Пресеты", 0), Tab("Панель", 1) }; foreach (var b in tab) tabs.Children.Add(b); head.Children.Add(tabs);
    var foot = new DockPanel { Height = 54, Margin = new Thickness(24, 0, 16, 0) }; own = Flat("Вернуть моё оформление", false); own.VerticalAlignment = VerticalAlignment.Center; own.Margin = new Thickness(8, 0, 0, 0); own.ToolTip = "Цвета, обои, указатель, звуки и панель станут такими, как до первого пресета"; own.Click += (s, a) => Work("Возвращаю ваше оформление Windows…", () => E.W.RestoreAll(), "Ваше оформление Windows возвращено. Zen остался с последним пресетом."); DockPanel.SetDock(own, Dock.Right); foot.Children.Add(own); var open = Flat("Папка с пресетами", false); open.Click += (s, a) => Process.Start("explorer.exe", "\"" + E.Root + "\""); open.VerticalAlignment = VerticalAlignment.Center; DockPanel.SetDock(open, Dock.Right); foot.Children.Add(open); newer = Flat("Обновить", true); newer.VerticalAlignment = VerticalAlignment.Center; newer.Margin = new Thickness(8, 0, 8, 0); newer.Visibility = Visibility.Collapsed; newer.Click += (s, a) => Update(); DockPanel.SetDock(newer, Dock.Right); foot.Children.Add(newer); status.SetResourceReference(TextBlock.ForegroundProperty, "dim"); foot.Children.Add(status); AutomationProperties.SetLiveSetting(status, AutomationLiveSetting.Polite);
    var line = new Border { Height = 1 }; line.SetResourceReference(Border.BackgroundProperty, "line");
    var g = new Grid(); foreach (var h in new[] { GridLength.Auto, new GridLength(1, GridUnitType.Star), GridLength.Auto, GridLength.Auto }) g.RowDefinitions.Add(new RowDefinition { Height = h });
    var first = new StackPanel(); first.Children.Add(Follow()); first.Children.Add(list); page0 = new ScrollViewer { Content = first, VerticalScrollBarVisibility = ScrollBarVisibility.Auto, Padding = new Thickness(12, 0, 12, 12), Focusable = false }; page1 = new PanelPage(this, E) { Visibility = Visibility.Collapsed }; Grid.SetRow(page0, 1); Grid.SetRow(page1, 1); Grid.SetRow(line, 2); Grid.SetRow(foot, 3); g.Children.Add(head); g.Children.Add(page0); g.Children.Add(page1); g.Children.Add(line); g.Children.Add(foot); Content = g;
    Refresh(); Go(0); Idle(); Closing += (s, a) => { if (busy) { a.Cancel = true; status.Text = "Подождите, пресет ещё ставится…"; } };
    Activated += (s, a) => { if (!busy) Refresh(); };
    // asked once, in the background; without the net nothing is said
    U = new Upd { Root = E.Root, Feed = Feed }; Loaded += (s, a) => Task.Factory.StartNew(() => all.Count > 0 && U.Look()).ContinueWith(t => { if (t.IsFaulted) { var x = t.Exception; return; } if (t.Result) { newer.Visibility = Visibility.Visible; if (!busy) status.Text = "Есть обновление " + U.Version + "."; } }, TaskScheduler.FromCurrentSynchronizationContext());
  }
  public static string Feed; Upd U; Button newer; public bool again; public string Place;
  public static string Home { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "Пресеты Zen и WinRust"); } }
  /// The program was downloaded alone: it fetches the presets into Documents and goes on from there.
  FrameworkElement Welcome() {
    bool there = File.Exists(Path.Combine(Home, "Пресеты.exe")) && !string.Equals(E.Root.TrimEnd((char)92), Home, StringComparison.OrdinalIgnoreCase);
    var s = new StackPanel { Width = 560, Margin = new Thickness(12, 40, 12, 24) }; s.Children.Add(new TextBlock { Text = there ? "Пресеты уже есть на этом компьютере" : "Осталось скачать пресеты", FontSize = 26, FontWeight = FontWeights.SemiBold, TextWrapping = TextWrapping.Wrap });
    var t = new TextBlock { Text = there ? "Они лежат в папке «Документы», «Пресеты Zen и WinRust». Откройте приложение оттуда или из меню «Пуск»." : "Картинки, видео, указатели, звуки, панель и проводник скачаются с GitHub, это около 180 МБ. Всё ляжет в папку «Документы», «Пресеты Zen и WinRust», а приложение появится в меню «Пуск».", FontSize = 15, LineHeight = 23, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 10, 0, 22) }; t.SetResourceReference(TextBlock.ForegroundProperty, "dim"); s.Children.Add(t);
    var b = Flat(there ? "Открыть" : "Скачать пресеты", true); b.FontSize = 15; b.Padding = new Thickness(22, 10, 22, 11); b.HorizontalAlignment = HorizontalAlignment.Left; s.Children.Add(b);
    b.Click += (o, a) => { if (busy) return; if (there) { Place = Home; again = true; Close(); return; } b.IsEnabled = false; Action<string> say = x => Dispatcher.BeginInvoke(new Action(() => status.Text = x));
      Work("Смотрю список файлов…", () => { var err = Fetch(Home, say); if (err == null) { Link(Path.Combine(Home, "Пресеты.exe")); Place = Home; again = true; } return err; }, "Готово."); var wait = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(300) }; wait.Tick += (x, y) => { if (busy) return; wait.Stop(); b.IsEnabled = true; if (again) Close(); }; wait.Start(); };
    return s;
  }
  public static string Fetch(string to, Action<string> say) {
    try { Directory.CreateDirectory(to); var u = new Upd { Root = to, Feed = Feed }; if (u.Look()) { var err = u.Take(say); if (err != null) return err; } return null; }
    catch (System.Net.WebException e) { return "GitHub не отвечает, проверьте интернет: " + e.Message; } catch (IOException e) { return "Не получилось: " + e.Message; } catch (UnauthorizedAccessException e) { return "Не получилось: " + e.Message; }
  }
  /// A shortcut in the Start menu.
  static void Link(string exe) { if (Feed != null) return; try { var k = Type.GetTypeFromProgID("WScript.Shell"); dynamic sh = Activator.CreateInstance(k); dynamic l = sh.CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Пресеты Zen и WinRust.lnk")); l.TargetPath = exe; l.WorkingDirectory = Path.GetDirectoryName(exe); l.Description = "Пресеты для Zen, WinRust и Windows"; l.Save(); } catch (Exception) { } }
  void Update() {
    if (busy) return; var mb = U.Bytes / 1048576.0; if (MessageBox.Show(this, "Обновление " + U.Version + ": файлов " + U.News.Count + ", " + (mb < 1 ? "меньше 1" : mb.ToString("0")) + " МБ." + (U.Kept > 0 ? "\n\nФайлы, которые вы меняли сами, останутся вашими: " + U.Kept + "." : "") + "\n\nСкачать и поставить? Приложение откроется заново.", Title, MessageBoxButton.YesNo, MessageBoxImage.Question) != MessageBoxResult.Yes) return;
    Action<string> say = x => Dispatcher.BeginInvoke(new Action(() => status.Text = x));
    Work("Скачиваю обновление…", () => { var err = U.Take(say); if (err == null) again = true; return err; }, "Обновлено."); var wait = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(300) }; wait.Tick += (s, a) => { if (busy) return; wait.Stop(); if (again) Close(); }; wait.Start();
  }
  Button[] tab; Button own; ScrollViewer page0; PanelPage page1; int page; readonly List<CheckBox> parts = new List<CheckBox>();
  Button Tab(string text, int n) { var b = Flat(text, false); b.FontSize = 18; b.FontWeight = FontWeights.SemiBold; b.FontFamily = new FontFamily("Segoe UI Variable Display, Segoe UI"); b.Padding = new Thickness(12, 4, 12, 6); b.VerticalAlignment = VerticalAlignment.Center; b.Background = Brushes.Transparent; WindowChrome.SetIsHitTestVisibleInChrome(b, true); b.Click += (s, a) => Go(n); return b; }
  public void Go(int n) { page = n; for (int i = 0; i < 2; i++) { tab[i].SetResourceReference(ForegroundProperty, i == n ? "text" : "dim"); AutomationProperties.SetItemStatus(tab[i], i == n ? "открыта" : ""); } page0.Visibility = n == 0 ? Visibility.Visible : Visibility.Collapsed; page1.Visibility = n == 1 ? Visibility.Visible : Visibility.Collapsed; if (n == 1) page1.Show(Worn()); Idle(); }
  public void Say(string t) { status.Text = t; }
  /// The preset in use: as Windows wears it, else as the browser does.
  Preset Worn() { return all.FirstOrDefault(p => p.Key == E.W.Applied) ?? cur; }
  FrameworkElement Follow() {
    var w = new WrapPanel { Margin = new Thickness(12, 4, 12, 10) }; var t = new TextBlock { Text = "Вместе с пресетом меняются:", Margin = new Thickness(0, 4, 16, 4), VerticalAlignment = VerticalAlignment.Center }; t.SetResourceReference(TextBlock.ForegroundProperty, "dim"); w.Children.Add(t);
    for (int i = 0; i < Win.Cats.Length; i++) { var cat = Win.Cats[i]; var name = Win.CatNames[i]; var c = new CheckBox { Content = name, IsChecked = E.W.On(cat), Margin = new Thickness(0, 4, 18, 4) }; parts.Add(c); w.Children.Add(c);
      c.Click += (s, a) => { bool on = c.IsChecked == true; try { E.W.SetOn(cat, on); } catch (Exception e) { status.Text = "Не сохранилось: " + e.Message; return; } var p = all.FirstOrDefault(x => x.Key == E.W.Applied); if (cat == "zen" || p == null) { status.Text = on ? name + ": будет меняться вместе с пресетом." : name + ": пресеты это больше не меняют."; Marks(); return; }
        Work(name + "…", () => { E.W.Part(p, cat, on); return null; }, on ? name + ": теперь в стиле «" + p.Title + "»." : name + ": снова как было у вас."); }; }
    return w;
  }
  void Work(string text, Func<string> f, string done) {
    if (busy) return; busy = true; status.Text = text; Mouse.OverrideCursor = Cursors.AppStarting; foreach (var c in parts) c.IsEnabled = false; own.IsEnabled = false; foreach (var c in cards) c.Go.IsEnabled = false;
    Task.Factory.StartNew(f).ContinueWith(t => { busy = false; Mouse.OverrideCursor = null; foreach (var c in parts) c.IsEnabled = true; Refresh(); status.Text = t.IsFaulted ? "Не получилось: " + t.Exception.InnerException.Message : t.Result ?? done; if (page == 1) page1.Show(Worn()); }, TaskScheduler.FromCurrentSynchronizationContext());
  }
  void Idle() { status.Text = E.Profile == null && all.Count > 0 && E.W.On("zen") ? "Zen не найден: пресет поменяет всё, кроме браузера." : all.Count == 0 ? "" : "Браузер Zen перезапустится сам, остальное сменится сразу."; }

  void Refresh() {
    var fresh = E.Load(); var now = E.Current(fresh);
    if (all == null || !fresh.Select(p => p.Key + p.Title + p.About).SequenceEqual(all.Select(p => p.Key + p.Title + p.About))) { all = fresh; cards.Clear(); list.Children.Clear(); foreach (var p in all) { var c = Make(p); cards.Add(c); list.Children.Add(c.Box); } if (all.Count == 0) list.Children.Add(Welcome()); now = E.Current(all); } else now = now == null ? null : all.First(p => p.Key == now.Key);
    cur = now; Marks();
  }
  void Marks() {
    bool win = Win.Cats.Any(c => c != "zen" && E.W.On(c)), zen = E.W.On("zen"); own.IsEnabled = !busy && E.W.Applied != ""; own.Visibility = E.W.Applied == "" ? Visibility.Collapsed : Visibility.Visible; bool needs = E.W.On("panel") && !refused && E.K.State() == "can";
    foreach (var c in cards) { bool on = (!zen || c.P == cur || E.Profile == null) && (!win || c.P.Key == E.W.Applied) && (zen && E.Profile != null || win) && !needs; c.Go.Content = on ? "Включён" : "Включить"; c.Go.IsEnabled = !busy && !on && (zen || win); c.Go.Tag = on ? "on" : null; c.Go.SetResourceReference(Control.ForegroundProperty, on ? "accent" : "bg"); AutomationProperties.SetName(c.Go, (on ? "Включён: " : "Включить: ") + c.P.Title); if (on || !c.P.Full) c.Box.SetResourceReference(Border.BorderBrushProperty, on ? "accent" : "line"); else c.Box.BorderBrush = new LinearGradientBrush(c.P.Col["accent"], c.P.Col["line"], 60); }
    var worn = Worn(); if (worn != null) Paint(worn.Col);
  }
  void Paint(Dictionary<string, Color> to) { foreach (var c in to) { var old = ((SolidColorBrush)Resources[c.Key]).Color; if (old == c.Value) continue; var b = new SolidColorBrush(old); if (SystemParameters.ClientAreaAnimation) b.BeginAnimation(SolidColorBrush.ColorProperty, new ColorAnimation(old, c.Value, TimeSpan.FromMilliseconds(450))); else b = new SolidColorBrush(c.Value); Resources[c.Key] = b; } }

  Card Make(Preset p) {
    var c = new Card { P = p }; c.Shot = new Grid { Height = CW * 9 / 16, ClipToBounds = true }; var jpg = Path.Combine(p.Dir, "preview.jpg"); if (!File.Exists(jpg)) jpg = Path.Combine(p.Dir, @"zen\sub-still.jpg");
    if (File.Exists(jpg)) try { var b = new BitmapImage(); b.BeginInit(); b.CacheOption = BitmapCacheOption.OnLoad; b.DecodePixelWidth = 1056; b.UriSource = new Uri(jpg); b.EndInit(); var im = new Image { Source = b, Stretch = Stretch.UniformToFill, HorizontalAlignment = HorizontalAlignment.Center }; RenderOptions.SetBitmapScalingMode(im, BitmapScalingMode.HighQuality); c.Shot.Children.Add(im); } catch (Exception) { } // a broken picture only leaves the card plain
    if (p.Full) {
      // a ribbon on the picture: this one changes everything
      var rb = new StackPanel { Orientation = Orientation.Horizontal }; var ink = new SolidColorBrush(p.Col["bg"]);
      rb.Children.Add(new TextBlock { Text = "\uE771", FontFamily = new FontFamily("Segoe Fluent Icons, Segoe MDL2 Assets"), FontSize = 13, Foreground = ink, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, 0, 7, 0) }); rb.Children.Add(new TextBlock { Text = "Вся Windows", FontSize = 13, FontWeight = FontWeights.SemiBold, Foreground = ink });
      var pill = new Border { Child = rb, Background = new LinearGradientBrush(p.Col["accent"], Mixed(p.Col["accent"], p.Col["text"], .55), 0), CornerRadius = new CornerRadius(9), Padding = new Thickness(11, 5, 13, 6), Margin = new Thickness(12), HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Top, ToolTip = "Своя панель, «Пуск», меню, быстрые настройки, календарь, Alt+Tab, уведомления, проводник и папки" };
      Panel.SetZIndex(pill, 5); c.Shot.Children.Add(pill);
    }
    var body = new Grid { Margin = new Thickness(16, 12, 16, 16) }; body.ColumnDefinitions.Add(new ColumnDefinition()); body.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto }); body.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto }); body.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
    var text = new StackPanel(); text.Children.Add(new TextBlock { Text = p.Title, FontSize = 16, FontWeight = FontWeights.SemiBold, TextTrimming = TextTrimming.CharacterEllipsis }); var ab = new TextBlock { Text = p.About, FontSize = 12.5, TextWrapping = TextWrapping.Wrap, Height = 34, Margin = new Thickness(0, 2, 0, 0), LineHeight = 17, LineStackingStrategy = LineStackingStrategy.BlockLineHeight }; ab.SetResourceReference(TextBlock.ForegroundProperty, "dim"); text.Children.Add(ab); Grid.SetColumnSpan(text, 2); body.Children.Add(text);
    var sw = new StackPanel { Orientation = Orientation.Horizontal, VerticalAlignment = VerticalAlignment.Bottom, Margin = new Thickness(0, 12, 0, 8) }; foreach (var k in new[] { "bg", "active", "accent", "text" }) { var e = new Ellipse { Width = 16, Height = 16, Margin = new Thickness(0, 0, 6, 0), Fill = new SolidColorBrush(p.Col[k]), StrokeThickness = 1 }; e.SetResourceReference(Shape.StrokeProperty, "line"); sw.Children.Add(e); } Grid.SetRow(sw, 1); body.Children.Add(sw);
    c.Go = Flat("Включить", true); c.Go.Margin = new Thickness(0, 12, 0, 0); c.Go.Click += (s, a) => Go(p); Grid.SetRow(c.Go, 1); Grid.SetColumn(c.Go, 1); body.Children.Add(c.Go);
    var st = new StackPanel(); st.Children.Add(c.Shot); st.Children.Add(body); c.Box = new Border { Width = CW + 2, Margin = new Thickness(8), BorderThickness = new Thickness(1), CornerRadius = new CornerRadius(12), Child = st, SnapsToDevicePixels = true }; c.Box.SetResourceReference(Border.BackgroundProperty, "hover");
    c.Shot.Clip = new RectangleGeometry(new Rect(0, 0, CW, CW * 9 / 16 + 12), 11, 11);
    c.Box.MouseEnter += (s, a) => Play(c, true); c.Box.MouseLeave += (s, a) => Play(c, false); return c;
  }
  static Color Mixed(Color a, Color b, double t) { return Color.FromRgb((byte)(a.R + (b.R - a.R) * t), (byte)(a.G + (b.G - a.G) * t), (byte)(a.B + (b.B - a.B) * t)); }
  // the picture comes alive under the pointer: a small muted copy of the video, loaded only then
  void Play(Card c, bool on) {
    if (!on) { if (c.Vid != null) { c.Vid.Stop(); c.Vid.Close(); c.Shot.Children.Remove(c.Vid); c.Vid = null; } return; }
    var f = Path.Combine(c.P.Dir, "preview.mp4"); if (c.Vid != null || busy || !SystemParameters.ClientAreaAnimation || !File.Exists(f)) return;
    var v = new MediaElement { LoadedBehavior = MediaState.Manual, UnloadedBehavior = MediaState.Close, IsMuted = true, Volume = 0, Stretch = Stretch.UniformToFill, Opacity = 0, Source = new Uri(f) }; v.MediaOpened += (s, a) => v.BeginAnimation(OpacityProperty, new DoubleAnimation(1, TimeSpan.FromMilliseconds(250)) { BeginTime = TimeSpan.FromMilliseconds(120) }); v.MediaEnded += (s, a) => { v.Position = TimeSpan.Zero; v.Play(); }; v.MediaFailed += (s, a) => Play(c, false); c.Vid = v; c.Shot.Children.Add(v); v.Play();
  }
  void Go(Preset p) {
    foreach (var c in cards) Play(c, false); if (busy) return; if (E.Profile == null) E.Find(); bool put = Ask(); Action<string> say = x => Dispatcher.BeginInvoke(new Action(() => status.Text = x));
    Work("Ставлю «" + p.Title + "»…", () => { var err = E.Apply(p, all, say); if (!put) return err; say("Меняю программы WinRust, подтвердите в окне Windows…"); var k = E.K.Elevate(false); refused = k != null; return err == null ? k : k == null ? err : err + " " + k; }, "Готово: «" + p.Title + "» включён.");
  }
  bool refused, told; // the programs were not wanted, or it was said that there is no WinRust: once is enough
  /// Whether the two programs of WinRust are to be put in with this preset.
  bool Ask() {
    if (!E.W.On("panel") || refused) return false; var st = E.K.State(); if (st == "ready") return E.K.Auto(); // ours, but WinRust would renew itself over them
    if (st == "can") { bool yes = MessageBox.Show(this, "Формы панели, узлы и закат в окнах рисуют наши версии двух программ WinRust: панели и проводника.\n\nПоставить их вместо обычных? Прежние сохранятся в папке «программы\\прежние». Windows спросит разрешение, панель и рабочий стол перезапустятся. Автообновление WinRust выключится, иначе оно убрало бы оформление.\n\n«Нет»: поменяется всё остальное.", Title, MessageBoxButton.YesNo, MessageBoxImage.Question) == MessageBoxResult.Yes; refused = !yes; return yes; }
    if (told) return false;
    if (st == "none") { told = true; if (MessageBox.Show(this, "На этом компьютере нет WinRust, поэтому панель и проводник останутся обычными. Остальное поменяется.\n\nОткрыть страницу WinRust " + Kit.Version + "? После установки нажмите пресет ещё раз.", Title, MessageBoxButton.YesNo, MessageBoxImage.Information) == MessageBoxResult.Yes) Process.Start(Kit.Page); }
    else if (st == "other") { told = true; MessageBox.Show(this, "Наши панель и проводник сделаны для WinRust " + Kit.Version + ", а здесь другая версия. Цвета панели поменяются, а формы, узлы и закат не появятся.", Title, MessageBoxButton.OK, MessageBoxImage.Information); }
    else if (st == "lost") { told = true; MessageBox.Show(this, "Рядом с приложением нет папки «программы» или файлы в ней повреждены. Цвета панели поменяются, а формы, узлы и закат не появятся.", Title, MessageBoxButton.OK, MessageBoxImage.Information); }
    return false;
  }

  public Button Flat(string text, bool main) {
    var b = new Button { Content = text, Cursor = Cursors.Hand, FontSize = 13, FontWeight = main ? FontWeights.SemiBold : FontWeights.Normal, Padding = new Thickness(14, 7, 14, 8), MinWidth = main ? 98 : 0, FocusVisualStyle = Ring() }; b.SetResourceReference(BackgroundProperty, main ? "accent" : "hover"); b.SetResourceReference(ForegroundProperty, main ? "bg" : "text"); b.Template = Tpl(8); return b;
  }
  Button Cap(string glyph, string name, Action a) { var b = new Button { Content = glyph, FontFamily = new FontFamily("Segoe Fluent Icons, Segoe MDL2 Assets"), FontSize = 10, Width = 46, Height = 36, VerticalAlignment = VerticalAlignment.Top, Background = Brushes.Transparent, ToolTip = name, FocusVisualStyle = Ring(), Template = Tpl(0) }; b.SetResourceReference(ForegroundProperty, "text"); AutomationProperties.SetName(b, name); WindowChrome.SetIsHitTestVisibleInChrome(b, true); b.Click += (s, e) => a(); return b; }
  static Style Ring() { var r = new FrameworkElementFactory(typeof(Rectangle)); r.SetValue(Shape.StrokeThicknessProperty, 2.0); r.SetResourceReference(Shape.StrokeProperty, "text"); r.SetValue(Rectangle.RadiusXProperty, 9.0); r.SetValue(Rectangle.RadiusYProperty, 9.0); r.SetValue(MarginProperty, new Thickness(-3)); var s = new Style(); s.Setters.Add(new Setter(Control.TemplateProperty, new ControlTemplate { VisualTree = r })); return s; }
  static ControlTemplate Tpl(double rad) {
    var g = new FrameworkElementFactory(typeof(Grid)); var b = new FrameworkElementFactory(typeof(Border), "b"); b.SetValue(Border.CornerRadiusProperty, new CornerRadius(rad)); b.SetValue(Border.BackgroundProperty, new TemplateBindingExtension(BackgroundProperty)); b.SetValue(Border.BorderThicknessProperty, new Thickness(1)); b.SetValue(Border.BorderBrushProperty, Brushes.Transparent);
    var o = new FrameworkElementFactory(typeof(Border), "o"); o.SetValue(Border.CornerRadiusProperty, new CornerRadius(rad)); o.SetValue(Border.BackgroundProperty, Brushes.White); o.SetValue(OpacityProperty, 0.0);
    var c = new FrameworkElementFactory(typeof(ContentPresenter), "c"); c.SetValue(HorizontalAlignmentProperty, HorizontalAlignment.Center); c.SetValue(VerticalAlignmentProperty, VerticalAlignment.Center); c.SetValue(MarginProperty, new TemplateBindingExtension(PaddingProperty)); g.AppendChild(b); g.AppendChild(o); g.AppendChild(c);
    var t = new ControlTemplate(typeof(Button)) { VisualTree = g }; Action<DependencyProperty, double> tr = (p, v) => { var x = new Trigger { Property = p, Value = true }; x.Setters.Add(new Setter(OpacityProperty, v, "o")); t.Triggers.Add(x); }; tr(IsMouseOverProperty, .14); tr(System.Windows.Controls.Primitives.ButtonBase.IsPressedProperty, .26);
    var off = new Trigger { Property = IsEnabledProperty, Value = false }; off.Setters.Add(new Setter(OpacityProperty, .5)); t.Triggers.Add(off);
    // the preset in use: an outline instead of a filled button
    var on = new Trigger { Property = TagProperty, Value = "on" }; on.Setters.Add(new Setter(Border.BackgroundProperty, Brushes.Transparent, "b")); on.Setters.Add(new Setter(Border.BorderBrushProperty, new DynamicResourceExtension("accent"), "b")); on.Setters.Add(new Setter(ForegroundProperty, new DynamicResourceExtension("accent"))); on.Setters.Add(new Setter(OpacityProperty, 1.0)); t.Triggers.Add(on); return t;
  }
}

static class Program {
  [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int c);
  // Without arguments: the window. "--apply 3": switch at once, for a hotkey or a shortcut.
  [STAThread] static int Main(string[] a) {
    var e = new Engine { Root = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location) }; string apply = null, work = null; bool own = false, back = false, upd = false, restart = false; string fetch = null, place = null;
    for (int i = 0; i < a.Length; i++) { var v = i + 1 < a.Length ? a[i + 1] : null; if (a[i] == "--apply") { apply = v; i++; } else if (a[i] == "--root") { e.Root = v; i++; } else if (a[i] == "--profile") { e.Profile = v; i++; } else if (a[i] == "--winrust") { e.WrData = v; e.WrUser = v; i++; } else if (a[i] == "--leave-zen") e.LeaveZen = true; else if (a[i] == "--hive") { e.W.Hive = v; e.W.Dry = true; i++; } else if (a[i] == "--own") own = true; else if (a[i] == "--programs" || a[i] == "--programs-back") { back = a[i] != "--programs"; work = v ?? ""; i++; } else if (a[i] == "--prog") { e.K.Prog = v; e.K.Dry = true; i++; } else if (a[i] == "--known") { e.K.Known = v; i++; } else if (a[i] == "--feed") { global::Main.Feed = v; i++; } else if (a[i] == "--update") upd = true; else if (a[i] == "--fetch") { fetch = v; i++; } }
    if (fetch != null) { var m = global::Main.Fetch(fetch, t => { }) ?? "ok"; File.WriteAllText(Path.Combine(fetch, "update.log"), m); return m == "ok" ? 0 : 1; }
    if (upd) { var u = new Upd { Root = e.Root, Feed = global::Main.Feed }; string m; try { m = !u.Look() ? "new 0 kept " + u.Kept : (u.Take(t => { }) ?? "updated " + u.News.Count + " kept " + u.Kept + " to " + u.Version); } catch (Exception x) { m = "error " + x.Message; } File.WriteAllText(Path.Combine(e.Root, "update.log"), m); return m.StartsWith("error") ? 1 : 0; }
    Upd.Sweep(e.Root); e.K.Root = e.Root; if (work == "" && back) { var err = e.K.Elevate(true); MessageBox.Show(err ?? "Прежние программы WinRust возвращены.", "Пресеты Zen и WinRust"); return err == null ? 0 : 1; }
    if (work != null) { string r; try { r = e.K.Work(back) ?? "ok"; } catch (Exception x) { r = "Не получилось: " + x.Message; } File.WriteAllText(work, r); return r == "ok" ? 0 : 1; }
    e.Find();
    if (own) { var err = e.W.RestoreAll(); if (err != null) Console.Error.WriteLine(err); return err == null ? 0 : 1; }
    if (apply != null) { var all = e.Load(); var p = all.FirstOrDefault(x => x.Key.StartsWith(apply + "-")); var err = p == null ? "Нет пресета с номером " + apply + "." : e.Apply(p, all, t => { }); if (err == null) return 0; if (e.LeaveZen) { Console.Error.WriteLine(err); return 1; } MessageBox.Show(err, "Пресеты Zen и WinRust", MessageBoxButton.OK, MessageBoxImage.Warning); return 1; }
    bool first; using (new Mutex(true, "Local\\ZenWinRustPresets" + (e.LeaveZen ? "Test" : ""), out first)) {
      if (!first) { var me = Process.GetCurrentProcess(); foreach (var o in Process.GetProcessesByName(me.ProcessName)) if (o.Id != me.Id && o.MainWindowHandle != IntPtr.Zero) { ShowWindow(o.MainWindowHandle, 9); SetForegroundWindow(o.MainWindowHandle); } return 0; }
      var w = new Main(e); new Application().Run(w); restart = w.again; place = w.Place ?? e.Root; }
    if (restart) Process.Start(new ProcessStartInfo(Path.Combine(place, "Пресеты.exe")) { WorkingDirectory = place, UseShellExecute = true }); return 0;
  }
}
