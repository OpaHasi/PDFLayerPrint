using System.Diagnostics;
using System.Globalization;
using System.Text.Json;
using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Input;
using Avalonia.Interactivity;
using Avalonia.Layout;
using Avalonia.Media;
using Avalonia.Media.Imaging;
using Avalonia.Platform.Storage;
using Avalonia.Styling;
using Avalonia.Threading;
using Avalonia.VisualTree;

namespace PDFLayerPrint;

public partial class MainWindow : Window
{
    private const string AppVersion = "1.1.2";
    private const string LatestReleaseApi = "https://api.github.com/repos/OpaHasi/PDFLayerPrint/releases/latest";

    private readonly BackendClient _backend = new();
    private readonly Dictionary<int, bool> _layerStates = [];
    private readonly Dictionary<int, ToggleSwitch> _layerToggles = [];
    private readonly Grid _shell = new();
    private readonly StackPanel _layerStack = new();
    private readonly Image _previewImage = new();
    private readonly TextBlock _titleText = new();
    private readonly TextBlock _subtitleText = new();
    private readonly TextBlock _statusText = new();
    private readonly TextBlock _pageText = new();
    private readonly TextBlock _layerCountText = new();
    private readonly TextBlock _updateText = new();
    private readonly Button _openButton = new();
    private readonly Button _selectAllButton = new();
    private readonly Button _selectNoneButton = new();
    private readonly Button _printButton = new();
    private readonly Button _settingsButton = new();
    private readonly Button _prevButton = new();
    private readonly Button _nextButton = new();
    private readonly ComboBox _printerBox = new();
    private readonly ComboBox _themeBox = new();
    private readonly ComboBox _languageBox = new();
    private readonly ComboBox _dpiBox = new();
    private readonly ComboBox _scaleBox = new();
    private readonly TextBox _pagesBox = new();
    private readonly NumericUpDown _copiesBox = new();
    private readonly ScrollViewer _previewScroll = new();
    private readonly Border _settingsOverlay = new();
    private readonly Border _settingsPanel = new();

    private PdfInfo _pdfInfo = new();
    private string? _pdfPath;
    private int _pageIndex;
    private string _language;
    private bool _darkTheme;
    private CancellationTokenSource? _renderDebounce;

    private readonly Dictionary<string, Dictionary<string, string>> _texts = new()
    {
        ["de"] = new()
        {
            ["open"] = "PDF öffnen", ["noFile"] = "Keine PDF geladen", ["ready"] = "Bereit",
            ["layers"] = "Layer", ["all"] = "Alle auswählen", ["none"] = "Alle abwählen",
            ["print"] = "Drucken", ["printer"] = "Drucker", ["pages"] = "Seiten",
            ["pagesHint"] = "z.B. 2, 4-5, 7", ["copies"] = "Kopien", ["dpi"] = "Qualität",
            ["scale"] = "Skalierung", ["actual"] = "100 % Originalgröße", ["fit"] = "An Seite anpassen",
            ["settings"] = "Einstellungen", ["theme"] = "Design", ["language"] = "Sprache",
            ["light"] = "Hell", ["dark"] = "Dunkel", ["update"] = "Update prüfen",
            ["current"] = "Aktuell", ["newUpdate"] = "Neue Version verfügbar", ["later"] = "Später",
            ["download"] = "OK", ["page"] = "Seite", ["of"] = "von", ["printOptions"] = "Druckoptionen",
            ["preview"] = "PDF-Vorschau", ["choosePdf"] = "PDF-Datei auswählen", ["printing"] = "Druck läuft...",
            ["printed"] = "Druckauftrag wurde gesendet.", ["error"] = "Fehler", ["close"] = "Schließen"
        },
        ["en"] = new()
        {
            ["open"] = "Open PDF", ["noFile"] = "No PDF loaded", ["ready"] = "Ready",
            ["layers"] = "Layers", ["all"] = "Select all", ["none"] = "Clear all",
            ["print"] = "Print", ["printer"] = "Printer", ["pages"] = "Pages",
            ["pagesHint"] = "e.g. 2, 4-5, 7", ["copies"] = "Copies", ["dpi"] = "Quality",
            ["scale"] = "Scale", ["actual"] = "100% actual size", ["fit"] = "Fit to page",
            ["settings"] = "Settings", ["theme"] = "Theme", ["language"] = "Language",
            ["light"] = "Light", ["dark"] = "Dark", ["update"] = "Check update",
            ["current"] = "Current", ["newUpdate"] = "New version available", ["later"] = "Later",
            ["download"] = "OK", ["page"] = "Page", ["of"] = "of", ["printOptions"] = "Print options",
            ["preview"] = "PDF preview", ["choosePdf"] = "Choose PDF file", ["printing"] = "Printing...",
            ["printed"] = "Print job was sent.", ["error"] = "Error", ["close"] = "Close"
        },
        ["es"] = new()
        {
            ["open"] = "Abrir PDF", ["noFile"] = "No hay PDF cargado", ["ready"] = "Listo",
            ["layers"] = "Capas", ["all"] = "Seleccionar todo", ["none"] = "Deseleccionar",
            ["print"] = "Imprimir", ["printer"] = "Impresora", ["pages"] = "Páginas",
            ["pagesHint"] = "p. ej. 2, 4-5, 7", ["copies"] = "Copias", ["dpi"] = "Calidad",
            ["scale"] = "Escala", ["actual"] = "100 % tamaño real", ["fit"] = "Ajustar a página",
            ["settings"] = "Ajustes", ["theme"] = "Tema", ["language"] = "Idioma",
            ["light"] = "Claro", ["dark"] = "Oscuro", ["update"] = "Buscar actualización",
            ["current"] = "Actual", ["newUpdate"] = "Nueva versión disponible", ["later"] = "Más tarde",
            ["download"] = "OK", ["page"] = "Página", ["of"] = "de", ["printOptions"] = "Opciones de impresión",
            ["preview"] = "Vista previa PDF", ["choosePdf"] = "Elegir archivo PDF", ["printing"] = "Imprimiendo...",
            ["printed"] = "Trabajo de impresión enviado.", ["error"] = "Error", ["close"] = "Cerrar"
        },
        ["fr"] = new()
        {
            ["open"] = "Ouvrir PDF", ["noFile"] = "Aucun PDF chargé", ["ready"] = "Prêt",
            ["layers"] = "Calques", ["all"] = "Tout sélectionner", ["none"] = "Tout désélectionner",
            ["print"] = "Imprimer", ["printer"] = "Imprimante", ["pages"] = "Pages",
            ["pagesHint"] = "p. ex. 2, 4-5, 7", ["copies"] = "Copies", ["dpi"] = "Qualité",
            ["scale"] = "Échelle", ["actual"] = "100 % taille réelle", ["fit"] = "Ajuster à la page",
            ["settings"] = "Réglages", ["theme"] = "Thème", ["language"] = "Langue",
            ["light"] = "Clair", ["dark"] = "Sombre", ["update"] = "Vérifier la mise à jour",
            ["current"] = "Actuel", ["newUpdate"] = "Nouvelle version disponible", ["later"] = "Plus tard",
            ["download"] = "OK", ["page"] = "Page", ["of"] = "sur", ["printOptions"] = "Options d'impression",
            ["preview"] = "Aperçu PDF", ["choosePdf"] = "Choisir un fichier PDF", ["printing"] = "Impression...",
            ["printed"] = "Travail d'impression envoyé.", ["error"] = "Erreur", ["close"] = "Fermer"
        }
    };

    public MainWindow()
    {
        InitializeComponent();
        _language = DetectLanguage();
        _darkTheme = false;
        BuildInterface();
        ApplyTheme();
        ApplyLanguage();

        Loaded += async (_, _) =>
        {
            await LoadPrintersAsync();
            await CheckForUpdatesAsync(false);
        };
    }

    private void BuildInterface()
    {
        Content = _shell;
        _shell.RowDefinitions = new RowDefinitions("Auto,*");
        _shell.Margin = new Thickness(18);
        _shell.RowSpacing = 16;

        var appBar = new Border { CornerRadius = new CornerRadius(16), Padding = new Thickness(16, 12) };
        Grid.SetRow(appBar, 0);
        _shell.Children.Add(appBar);

        var appGrid = new Grid { ColumnDefinitions = new ColumnDefinitions("Auto,*,Auto,Auto,Auto"), ColumnSpacing = 12, VerticalAlignment = VerticalAlignment.Center };
        appBar.Child = appGrid;

        ConfigureButton(_openButton, true);
        _openButton.Click += async (_, _) => await OpenPdfAsync();
        appGrid.Children.Add(_openButton);

        var titleStack = new StackPanel { Spacing = 2 };
        Grid.SetColumn(titleStack, 1);
        titleStack.Children.Add(_titleText);
        titleStack.Children.Add(_subtitleText);
        appGrid.Children.Add(titleStack);

        _updateText.VerticalAlignment = VerticalAlignment.Center;
        Grid.SetColumn(_updateText, 2);
        appGrid.Children.Add(_updateText);

        _settingsButton.Content = "⚙";
        _settingsButton.Width = 44;
        _settingsButton.Height = 38;
        ConfigureButton(_settingsButton, false);
        _settingsButton.Click += (_, _) => ShowSettings(true);
        Grid.SetColumn(_settingsButton, 3);
        appGrid.Children.Add(_settingsButton);

        _statusText.VerticalAlignment = VerticalAlignment.Center;
        Grid.SetColumn(_statusText, 4);
        appGrid.Children.Add(_statusText);

        var workspace = new Grid { ColumnDefinitions = new ColumnDefinitions("300,*,320"), ColumnSpacing = 16 };
        Grid.SetRow(workspace, 1);
        _shell.Children.Add(workspace);

        workspace.Children.Add(CreateLayerPanel());
        var preview = CreatePreviewPanel();
        Grid.SetColumn(preview, 1);
        workspace.Children.Add(preview);
        var print = CreatePrintPanel();
        Grid.SetColumn(print, 2);
        workspace.Children.Add(print);

        BuildSettingsOverlay();
    }

    private Control CreateLayerPanel()
    {
        var panel = CreateCard();
        var root = new Grid
        {
            RowDefinitions = new RowDefinitions("Auto,Auto,*"),
            RowSpacing = 14
        };
        panel.Child = root;

        var header = new Grid { ColumnDefinitions = new ColumnDefinitions("*,Auto") };
        var title = Heading("layers");
        header.Children.Add(title);
        Grid.SetColumn(_layerCountText, 1);
        _layerCountText.VerticalAlignment = VerticalAlignment.Center;
        header.Children.Add(_layerCountText);
        Grid.SetRow(header, 0);
        root.Children.Add(header);

        var actions = new Grid { ColumnDefinitions = new ColumnDefinitions("*,*"), ColumnSpacing = 8 };
        ConfigureButton(_selectAllButton, false);
        ConfigureButton(_selectNoneButton, false);
        _selectAllButton.Click += (_, _) => SetAllLayers(true);
        _selectNoneButton.Click += (_, _) => SetAllLayers(false);
        actions.Children.Add(_selectAllButton);
        Grid.SetColumn(_selectNoneButton, 1);
        actions.Children.Add(_selectNoneButton);
        Grid.SetRow(actions, 1);
        root.Children.Add(actions);

        var scroller = new ScrollViewer
        {
            Content = _layerStack,
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled
        };
        Grid.SetRow(scroller, 2);
        root.Children.Add(scroller);
        return panel;
    }

    private Control CreatePreviewPanel()
    {
        var frame = new Border { CornerRadius = new CornerRadius(18), Padding = new Thickness(14) };
        var root = new Grid { RowDefinitions = new RowDefinitions("Auto,*"), RowSpacing = 12 };
        frame.Child = root;

        var toolbar = new Grid { ColumnDefinitions = new ColumnDefinitions("*,Auto,Auto,Auto"), ColumnSpacing = 8 };
        toolbar.Children.Add(Heading("preview"));
        ConfigureButton(_prevButton, false);
        ConfigureButton(_nextButton, false);
        _prevButton.Content = "‹";
        _nextButton.Content = "›";
        _prevButton.Width = 42;
        _nextButton.Width = 42;
        _prevButton.Click += (_, _) => ChangePage(-1);
        _nextButton.Click += (_, _) => ChangePage(1);
        Grid.SetColumn(_prevButton, 1);
        Grid.SetColumn(_pageText, 2);
        Grid.SetColumn(_nextButton, 3);
        _pageText.VerticalAlignment = VerticalAlignment.Center;
        toolbar.Children.Add(_prevButton);
        toolbar.Children.Add(_pageText);
        toolbar.Children.Add(_nextButton);
        root.Children.Add(toolbar);

        _previewImage.Stretch = Stretch.None;
        _previewImage.HorizontalAlignment = HorizontalAlignment.Center;
        _previewImage.VerticalAlignment = VerticalAlignment.Top;

        var pageCard = new Border
        {
            CornerRadius = new CornerRadius(12),
            Padding = new Thickness(12),
            Child = _previewImage,
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Top,
            BoxShadow = new BoxShadows(new BoxShadow { Blur = 24, Spread = -8, OffsetY = 14, Color = Color.FromArgb(80, 0, 0, 0) })
        };

        _previewScroll.Content = pageCard;
        _previewScroll.VerticalScrollBarVisibility = ScrollBarVisibility.Auto;
        _previewScroll.HorizontalScrollBarVisibility = ScrollBarVisibility.Auto;
        _previewScroll.PointerWheelChanged += (_, e) =>
        {
            if (e.KeyModifiers == KeyModifiers.Control)
            {
                e.Handled = true;
            }
        };
        _previewScroll.SizeChanged += (_, _) => QueueRender();
        Grid.SetRow(_previewScroll, 1);
        root.Children.Add(_previewScroll);
        return frame;
    }

    private Control CreatePrintPanel()
    {
        var panel = CreateCard();
        var root = new StackPanel { Spacing = 12 };
        panel.Child = root;
        root.Children.Add(Heading("printOptions"));

        root.Children.Add(Field("printer", _printerBox));
        _pagesBox.MinHeight = 38;
        root.Children.Add(Field("pages", _pagesBox));
        _copiesBox.Minimum = 1;
        _copiesBox.Maximum = 99;
        _copiesBox.Value = 1;
        root.Children.Add(Field("copies", _copiesBox));
        _dpiBox.ItemsSource = new[] { "150", "220", "300", "400" };
        _dpiBox.SelectedItem = "220";
        root.Children.Add(Field("dpi", _dpiBox));
        _scaleBox.ItemsSource = new[] { L("actual"), L("fit") };
        _scaleBox.SelectedIndex = 0;
        root.Children.Add(Field("scale", _scaleBox));

        ConfigureButton(_printButton, true);
        _printButton.Height = 44;
        _printButton.Click += async (_, _) => await PrintAsync();
        root.Children.Add(_printButton);
        return panel;
    }

    private void BuildSettingsOverlay()
    {
        _settingsOverlay.IsVisible = false;
        _settingsOverlay.Background = new SolidColorBrush(Color.FromArgb(120, 0, 0, 0));
        Grid.SetRowSpan(_settingsOverlay, 2);
        _shell.Children.Add(_settingsOverlay);

        var overlayGrid = new Grid { ColumnDefinitions = new ColumnDefinitions("*,360") };
        _settingsOverlay.Child = overlayGrid;
        overlayGrid.PointerPressed += (_, e) =>
        {
            if (e.Source == overlayGrid)
            {
                ShowSettings(false);
            }
        };

        _settingsPanel.CornerRadius = new CornerRadius(18);
        _settingsPanel.Padding = new Thickness(20);
        _settingsPanel.Margin = new Thickness(0, 0, 0, 0);
        Grid.SetColumn(_settingsPanel, 1);
        overlayGrid.Children.Add(_settingsPanel);

        var root = new StackPanel { Spacing = 16 };
        _settingsPanel.Child = root;
        root.Children.Add(Heading("settings"));

        _themeBox.ItemsSource = new[] { L("light"), L("dark") };
        _themeBox.SelectedIndex = 0;
        _themeBox.SelectionChanged += (_, _) =>
        {
            _darkTheme = _themeBox.SelectedIndex == 1;
            ApplyTheme();
        };
        root.Children.Add(Field("theme", _themeBox));

        _languageBox.ItemsSource = new[] { "Deutsch", "English", "Español", "Français" };
        _languageBox.SelectedIndex = _language switch { "de" => 0, "en" => 1, "es" => 2, "fr" => 3, _ => 1 };
        _languageBox.SelectionChanged += (_, _) =>
        {
            _language = _languageBox.SelectedIndex switch { 0 => "de", 1 => "en", 2 => "es", 3 => "fr", _ => "en" };
            ApplyLanguage();
        };
        root.Children.Add(Field("language", _languageBox));

        var updateButton = new Button();
        ConfigureButton(updateButton, false);
        updateButton.Click += async (_, _) => await CheckForUpdatesAsync(true);
        root.Children.Add(updateButton);

        var close = new Button();
        ConfigureButton(close, true);
        close.Click += (_, _) => ShowSettings(false);
        root.Children.Add(close);

        void RefreshSettingsButtons()
        {
            updateButton.Content = L("update");
            close.Content = L("close");
        }

        RefreshSettingsButtons();
        _languageBox.PropertyChanged += (_, _) => RefreshSettingsButtons();
    }

    private async Task OpenPdfAsync()
    {
        var files = await StorageProvider.OpenFilePickerAsync(new FilePickerOpenOptions
        {
            Title = L("choosePdf"),
            AllowMultiple = false,
            FileTypeFilter =
            [
                new FilePickerFileType("PDF") { Patterns = ["*.pdf"], MimeTypes = ["application/pdf"] }
            ]
        });

        var file = files.FirstOrDefault();
        var path = file?.TryGetLocalPath();
        if (string.IsNullOrWhiteSpace(path))
        {
            return;
        }

        try
        {
            SetStatus("PDF wird geladen...");
            _pdfPath = path;
            _pdfInfo = await _backend.ReadPdfInfoAsync(path);
            _pageIndex = 0;
            _layerStates.Clear();
            foreach (var layer in _pdfInfo.Layers)
            {
                _layerStates[layer.Number] = layer.On;
            }

            RebuildLayers();
            ApplyLanguage();
            QueueRender();
            SetStatus(L("ready"));
        }
        catch (Exception ex)
        {
            await ShowMessageAsync(L("error"), ex.Message);
            SetStatus(L("error"));
        }
    }

    private async Task LoadPrintersAsync()
    {
        try
        {
            var info = await _backend.ReadPrintersAsync();
            _printerBox.ItemsSource = info.Printers;
            _printerBox.SelectedItem = info.Printers.FirstOrDefault(p => p == info.Default) ?? info.Printers.FirstOrDefault();
        }
        catch
        {
            _printerBox.ItemsSource = Array.Empty<string>();
        }
    }

    private void RebuildLayers()
    {
        _layerStack.Children.Clear();
        _layerToggles.Clear();

        foreach (var layer in _pdfInfo.Layers)
        {
            var row = new Border { CornerRadius = new CornerRadius(12), Padding = new Thickness(10, 8), Margin = new Thickness(layer.Depth * 14, 0, 0, 8) };
            var grid = new Grid { ColumnDefinitions = new ColumnDefinitions("*,Auto"), ColumnSpacing = 10 };
            row.Child = grid;
            var label = new TextBlock
            {
                Text = layer.Text,
                TextWrapping = TextWrapping.Wrap,
                VerticalAlignment = VerticalAlignment.Center,
                FontSize = 13
            };
            grid.Children.Add(label);

            var toggle = new ToggleSwitch
            {
                IsChecked = _layerStates.GetValueOrDefault(layer.Number, layer.On),
                IsEnabled = !layer.Locked && layer.Type != "label",
                VerticalAlignment = VerticalAlignment.Center
            };
            toggle.IsCheckedChanged += (_, _) =>
            {
                _layerStates[layer.Number] = toggle.IsChecked == true;
                QueueRender();
            };
            Grid.SetColumn(toggle, 1);
            grid.Children.Add(toggle);
            _layerToggles[layer.Number] = toggle;
            _layerStack.Children.Add(row);
        }

        ApplyTheme();
    }

    private void SetAllLayers(bool enabled)
    {
        foreach (var layer in _pdfInfo.Layers.Where(layer => !layer.Locked && layer.Type != "label"))
        {
            _layerStates[layer.Number] = enabled;
            if (_layerToggles.TryGetValue(layer.Number, out var toggle))
            {
                toggle.IsChecked = enabled;
            }
        }

        QueueRender();
    }

    private void ChangePage(int delta)
    {
        if (_pdfInfo.PageCount <= 0)
        {
            return;
        }

        _pageIndex = Math.Clamp(_pageIndex + delta, 0, _pdfInfo.PageCount - 1);
        ApplyLanguage();
        QueueRender();
    }

    private void QueueRender()
    {
        if (string.IsNullOrWhiteSpace(_pdfPath))
        {
            return;
        }

        _renderDebounce?.Cancel();
        var source = new CancellationTokenSource();
        _renderDebounce = source;

        _ = Task.Run(async () =>
        {
            try
            {
                await Task.Delay(160, source.Token);
                await Dispatcher.UIThread.InvokeAsync(RenderPreviewAsync);
            }
            catch (OperationCanceledException)
            {
            }
        });
    }

    private async Task RenderPreviewAsync()
    {
        if (string.IsNullOrWhiteSpace(_pdfPath))
        {
            return;
        }

        try
        {
            var width = Math.Max(320, (int)_previewScroll.Bounds.Width - 70);
            var height = Math.Max(420, (int)_previewScroll.Bounds.Height - 70);
            var output = Path.Combine(Path.GetTempPath(), "PDFLayerPrint", "preview.png");
            await _backend.RenderAsync(_pdfPath, _pageIndex, output, width, height, _layerStates);
            var bytes = await File.ReadAllBytesAsync(output);
            using var stream = new MemoryStream(bytes);
            _previewImage.Source = new Bitmap(stream);
        }
        catch (Exception ex)
        {
            SetStatus(ex.Message.Trim());
        }
    }

    private async Task PrintAsync()
    {
        if (string.IsNullOrWhiteSpace(_pdfPath))
        {
            return;
        }

        var printer = _printerBox.SelectedItem as string;
        if (string.IsNullOrWhiteSpace(printer))
        {
            return;
        }

        try
        {
            var pages = ParsePages(_pagesBox.Text, _pdfInfo.PageCount);
            var copies = Math.Max(1, (int)(_copiesBox.Value ?? 1));
            var dpi = int.TryParse(_dpiBox.SelectedItem as string, out var parsedDpi) ? parsedDpi : 220;
            var scaleMode = _scaleBox.SelectedIndex == 1 ? "fit" : "actual";
            SetStatus(L("printing"));
            _printButton.IsEnabled = false;
            await _backend.PrintAsync(_pdfPath, printer, pages, _layerStates, copies, dpi, scaleMode);
            SetStatus(L("printed"));
        }
        catch (Exception ex)
        {
            await ShowMessageAsync(L("error"), ex.Message);
            SetStatus(L("error"));
        }
        finally
        {
            _printButton.IsEnabled = true;
        }
    }

    private static List<int> ParsePages(string? input, int pageCount)
    {
        if (pageCount <= 0)
        {
            return [];
        }

        if (string.IsNullOrWhiteSpace(input))
        {
            return Enumerable.Range(0, pageCount).ToList();
        }

        var pages = new SortedSet<int>();
        foreach (var part in input.Split(',', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries))
        {
            if (part.Contains('-'))
            {
                var range = part.Split('-', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries);
                if (range.Length != 2 || !int.TryParse(range[0], out var start) || !int.TryParse(range[1], out var end))
                {
                    throw new FormatException("Ungültiger Seitenbereich.");
                }

                if (start > end)
                {
                    (start, end) = (end, start);
                }

                for (var page = start; page <= end; page++)
                {
                    AddPage(page);
                }
            }
            else if (int.TryParse(part, out var page))
            {
                AddPage(page);
            }
            else
            {
                throw new FormatException("Ungültige Seitenangabe.");
            }
        }

        return pages.ToList();

        void AddPage(int oneBased)
        {
            if (oneBased < 1 || oneBased > pageCount)
            {
                throw new ArgumentOutOfRangeException(nameof(input), $"Seite {oneBased} liegt außerhalb des Dokuments.");
            }

            pages.Add(oneBased - 1);
        }
    }

    private async Task CheckForUpdatesAsync(bool userInitiated)
    {
        try
        {
            using var client = new HttpClient();
            client.DefaultRequestHeaders.UserAgent.ParseAdd("PDFLayerPrint/1.1.2");
            using var response = await client.GetAsync(LatestReleaseApi);
            response.EnsureSuccessStatusCode();
            using var doc = JsonDocument.Parse(await response.Content.ReadAsStringAsync());
            var root = doc.RootElement;
            var tag = root.GetProperty("tag_name").GetString() ?? "";
            var url = root.GetProperty("html_url").GetString() ?? "https://github.com/OpaHasi/PDFLayerPrint/releases/latest";
            var downloadUrl = "";
            if (root.TryGetProperty("assets", out var assets))
            {
                foreach (var asset in assets.EnumerateArray())
                {
                    var name = asset.GetProperty("name").GetString() ?? "";
                    if (name.Equals("PDFLayerPrint.exe", StringComparison.OrdinalIgnoreCase))
                    {
                        downloadUrl = asset.GetProperty("browser_download_url").GetString() ?? "";
                        break;
                    }
                }
            }
            var latest = tag.TrimStart('v', 'V');

            if (Version.TryParse(latest, out var latestVersion) && Version.TryParse(AppVersion, out var current) && latestVersion > current)
            {
                _updateText.Text = $"{L("newUpdate")}: {tag}";
                var ok = await ShowConfirmAsync(L("newUpdate"), $"Version {tag} ist verfügbar.");
                if (ok)
                {
                    if (!string.IsNullOrWhiteSpace(downloadUrl))
                    {
                        await DownloadAndInstallUpdateAsync(downloadUrl);
                    }
                    else
                    {
                        Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
                    }
                }
            }
            else
            {
                _updateText.Text = $"{L("current")} {AppVersion}";
                if (userInitiated)
                {
                    await ShowMessageAsync(L("update"), $"{L("current")} {AppVersion}");
                }
            }
        }
        catch
        {
            _updateText.Text = $"v{AppVersion}";
        }
    }

    private async Task DownloadAndInstallUpdateAsync(string downloadUrl)
    {
        var currentExe = Environment.ProcessPath;
        if (string.IsNullOrWhiteSpace(currentExe) || !File.Exists(currentExe))
        {
            Process.Start(new ProcessStartInfo(downloadUrl) { UseShellExecute = true });
            return;
        }

        SetStatus("Update wird geladen...");
        var updateDir = Path.Combine(Path.GetTempPath(), "PDFLayerPrint", "update");
        Directory.CreateDirectory(updateDir);
        var updateExe = Path.Combine(updateDir, "PDFLayerPrint-update.exe");
        var script = Path.Combine(updateDir, "install-update.cmd");

        using (var client = new HttpClient())
        {
            client.DefaultRequestHeaders.UserAgent.ParseAdd("PDFLayerPrint/1.1.2");
            var bytes = await client.GetByteArrayAsync(downloadUrl);
            await File.WriteAllBytesAsync(updateExe, bytes);
        }

        var pid = Environment.ProcessId;
        var batch = $"""
@echo off
timeout /t 1 /nobreak >nul
:wait
tasklist /fi "pid eq {pid}" | find "{pid}" >nul
if not errorlevel 1 (
  timeout /t 1 /nobreak >nul
  goto wait
)
copy /Y "{updateExe}" "{currentExe}" >nul
start "" "{currentExe}"
del "{updateExe}" >nul 2>nul
del "%~f0"
""";
        await File.WriteAllTextAsync(script, batch);
        Process.Start(new ProcessStartInfo("cmd.exe", $"/c \"{script}\"")
        {
            CreateNoWindow = true,
            UseShellExecute = false
        });
        Close();
    }

    private async Task ShowMessageAsync(string title, string message)
    {
        var dialog = DialogShell(title, message, out var buttons);
        var close = new Button { Content = L("close"), MinWidth = 100 };
        ConfigureButton(close, true);
        close.Click += (_, _) => dialog.Close();
        buttons.Children.Add(close);
        await dialog.ShowDialog(this);
    }

    private async Task<bool> ShowConfirmAsync(string title, string message)
    {
        var result = false;
        var dialog = DialogShell(title, message, out var buttons);
        var later = new Button { Content = L("later"), MinWidth = 100 };
        var ok = new Button { Content = L("download"), MinWidth = 100 };
        ConfigureButton(later, false);
        ConfigureButton(ok, true);
        later.Click += (_, _) => dialog.Close();
        ok.Click += (_, _) =>
        {
            result = true;
            dialog.Close();
        };
        buttons.Children.Add(later);
        buttons.Children.Add(ok);
        await dialog.ShowDialog(this);
        return result;
    }

    private Window DialogShell(string title, string message, out StackPanel buttons)
    {
        var dialog = new Window
        {
            Title = title,
            Width = 420,
            Height = 220,
            WindowStartupLocation = WindowStartupLocation.CenterOwner,
            CanResize = false
        };
        var root = new Border { Padding = new Thickness(22), CornerRadius = new CornerRadius(16) };
        var stack = new StackPanel { Spacing = 16 };
        root.Child = stack;
        stack.Children.Add(new TextBlock { Text = title, FontSize = 20, FontWeight = FontWeight.SemiBold });
        stack.Children.Add(new TextBlock { Text = message, TextWrapping = TextWrapping.Wrap });
        buttons = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Right, Spacing = 8 };
        stack.Children.Add(buttons);
        dialog.Content = root;
        return dialog;
    }

    private Border CreateCard()
    {
        return new Border
        {
            CornerRadius = new CornerRadius(18),
            Padding = new Thickness(16)
        };
    }

    private TextBlock Heading(string key)
    {
        return new TextBlock
        {
            Text = L(key),
            FontSize = 16,
            FontWeight = FontWeight.SemiBold,
            VerticalAlignment = VerticalAlignment.Center
        };
    }

    private Control Field(string key, Control input)
    {
        var stack = new StackPanel { Spacing = 6 };
        stack.Children.Add(new TextBlock { Text = L(key), FontSize = 12, FontWeight = FontWeight.SemiBold });
        stack.Children.Add(input);
        return stack;
    }

    private void ConfigureButton(Button button, bool accent)
    {
        button.MinHeight = 36;
        button.Padding = new Thickness(14, 7);
        button.CornerRadius = new CornerRadius(18);
        button.HorizontalContentAlignment = HorizontalAlignment.Center;
        button.VerticalContentAlignment = VerticalAlignment.Center;
        button.Tag = accent ? "accent" : "neutral";
    }

    private void ApplyTheme()
    {
        var bg = _darkTheme ? Color.Parse("#101316") : Color.Parse("#F5F7F8");
        var surface = _darkTheme ? Color.Parse("#181D21") : Color.Parse("#FFFFFF");
        var panel = _darkTheme ? Color.Parse("#20262B") : Color.Parse("#EEF3F4");
        var subtle = _darkTheme ? Color.Parse("#2B3339") : Color.Parse("#E1E8EA");
        var text = _darkTheme ? Color.Parse("#EEF4F5") : Color.Parse("#182024");
        var muted = _darkTheme ? Color.Parse("#AAB7BA") : Color.Parse("#657376");
        var accent = Color.Parse("#147A83");
        var accentText = Color.Parse("#FFFFFF");

        Background = new SolidColorBrush(bg);
        Application.Current!.RequestedThemeVariant = _darkTheme ? ThemeVariant.Dark : ThemeVariant.Light;

        foreach (var border in FindVisualChildren<Border>(_shell))
        {
            border.Background = new SolidColorBrush(surface);
            border.BorderBrush = new SolidColorBrush(subtle);
            border.BorderThickness = new Thickness(1);
        }

        if (_previewScroll.Parent is Grid previewRoot && previewRoot.Parent is Border previewFrame)
        {
            previewFrame.Background = new SolidColorBrush(panel);
        }

        foreach (var row in _layerStack.Children.OfType<Border>())
        {
            row.Background = new SolidColorBrush(panel);
            row.BorderBrush = new SolidColorBrush(subtle);
        }

        _settingsPanel.Background = new SolidColorBrush(surface);
        _settingsOverlay.Background = new SolidColorBrush(Color.FromArgb(120, 0, 0, 0));

        foreach (var textBlock in FindVisualChildren<TextBlock>(_shell))
        {
            textBlock.Foreground = new SolidColorBrush(text);
        }

        _subtitleText.Foreground = new SolidColorBrush(muted);
        _statusText.Foreground = new SolidColorBrush(muted);
        _updateText.Foreground = new SolidColorBrush(muted);
        _layerCountText.Foreground = new SolidColorBrush(muted);

        foreach (var button in FindVisualChildren<Button>(_shell))
        {
            var isAccent = button.Tag as string == "accent";
            button.Background = new SolidColorBrush(isAccent ? accent : panel);
            button.Foreground = new SolidColorBrush(isAccent ? accentText : text);
            button.BorderBrush = new SolidColorBrush(isAccent ? accent : subtle);
        }
    }

    private void ApplyLanguage()
    {
        _openButton.Content = L("open");
        _selectAllButton.Content = L("all");
        _selectNoneButton.Content = L("none");
        _printButton.Content = L("print");
        _pagesBox.Watermark = L("pagesHint");
        _scaleBox.ItemsSource = new[] { L("actual"), L("fit") };
        _themeBox.ItemsSource = new[] { L("light"), L("dark") };
        _themeBox.SelectedIndex = _darkTheme ? 1 : 0;

        _titleText.Text = _pdfPath is null ? "PDFLayerPrint" : Path.GetFileName(_pdfPath);
        _titleText.FontSize = 18;
        _titleText.FontWeight = FontWeight.SemiBold;
        _subtitleText.Text = _pdfPath is null ? L("noFile") : $"{_pdfInfo.PageCount} PDF-Seiten";
        _statusText.Text = L("ready");
        _layerCountText.Text = _pdfInfo.Layers.Count == 0 ? "" : _pdfInfo.Layers.Count.ToString(CultureInfo.InvariantCulture);
        _pageText.Text = _pdfInfo.PageCount == 0 ? "" : $"{L("page")} {_pageIndex + 1} {L("of")} {_pdfInfo.PageCount}";
        _updateText.Text = $"v{AppVersion}";
    }

    private void SetStatus(string value)
    {
        _statusText.Text = value;
    }

    private void ShowSettings(bool visible)
    {
        _settingsOverlay.IsVisible = visible;
    }

    private string L(string key)
    {
        return _texts.TryGetValue(_language, out var texts) && texts.TryGetValue(key, out var value) ? value : key;
    }

    private static string DetectLanguage()
    {
        var language = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName.ToLowerInvariant();
        return language is "de" or "en" or "es" or "fr" ? language : "en";
    }

    private static IEnumerable<T> FindVisualChildren<T>(Control parent) where T : Control
    {
        foreach (var child in parent.GetVisualChildren().OfType<Control>())
        {
            if (child is T typed)
            {
                yield return typed;
            }

            foreach (var descendant in FindVisualChildren<T>(child))
            {
                yield return descendant;
            }
        }
    }
}
