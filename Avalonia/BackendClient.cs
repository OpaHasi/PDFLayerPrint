using System.Diagnostics;
using System.Reflection;
using System.Text;
using System.Text.Json;

namespace PDFLayerPrint;

public sealed class BackendClient
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true
    };

    private readonly string _backendExe;

    public BackendClient()
    {
        _backendExe = ExtractBackend();
    }

    public async Task<PdfInfo> ReadPdfInfoAsync(string pdfPath)
    {
        var json = await RunAsync(["list", "--pdf", pdfPath]);
        return JsonSerializer.Deserialize<PdfInfo>(json, JsonOptions) ?? new PdfInfo();
    }

    public async Task<PrinterInfo> ReadPrintersAsync()
    {
        var json = await RunAsync(["printers"]);
        return JsonSerializer.Deserialize<PrinterInfo>(json, JsonOptions) ?? new PrinterInfo();
    }

    public async Task RenderAsync(string pdfPath, int pageIndex, string outputPath, int maxWidth, int maxHeight, Dictionary<int, bool> layerStates)
    {
        await RunAsync([
            "render",
            "--pdf", pdfPath,
            "--page", pageIndex.ToString(),
            "--out", outputPath,
            "--max-width", maxWidth.ToString(),
            "--max-height", maxHeight.ToString(),
            "--zoom", "1.0",
            "--states", EncodeStates(layerStates)
        ]);
    }

    public async Task PrintAsync(string pdfPath, string printer, IReadOnlyList<int> pages, Dictionary<int, bool> layerStates, int copies, int dpi, string scaleMode)
    {
        await RunAsync([
            "print",
            "--pdf", pdfPath,
            "--printer", printer,
            "--pages", JsonSerializer.Serialize(pages),
            "--states", EncodeStates(layerStates),
            "--copies", copies.ToString(),
            "--dpi", dpi.ToString(),
            "--scale-mode", scaleMode
        ]);
    }

    private async Task<string> RunAsync(IEnumerable<string> args)
    {
        var start = new ProcessStartInfo(_backendExe)
        {
            UseShellExecute = false,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            CreateNoWindow = true,
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8
        };

        foreach (var arg in args)
        {
            start.ArgumentList.Add(arg);
        }

        using var process = Process.Start(start) ?? throw new InvalidOperationException("Backend konnte nicht gestartet werden.");
        var outputTask = process.StandardOutput.ReadToEndAsync();
        var errorTask = process.StandardError.ReadToEndAsync();
        await process.WaitForExitAsync();

        var output = await outputTask;
        var error = await errorTask;
        if (process.ExitCode != 0)
        {
            throw new InvalidOperationException(string.IsNullOrWhiteSpace(error) ? output : error);
        }

        return output;
    }

    private static string EncodeStates(Dictionary<int, bool> states)
    {
        if (states.Count == 0)
        {
            return "";
        }

        var json = JsonSerializer.Serialize(states);
        return Convert.ToBase64String(Encoding.UTF8.GetBytes(json));
    }

    private static string ExtractBackend()
    {
        var targetDir = Path.Combine(Path.GetTempPath(), "PDFLayerPrint", "1.1.1");
        var target = Path.Combine(targetDir, "pdflayer_backend.exe");
        Directory.CreateDirectory(targetDir);

        if (File.Exists(target))
        {
            return target;
        }

        var assembly = Assembly.GetExecutingAssembly();
        var resource = assembly.GetManifestResourceNames().FirstOrDefault(name => name.EndsWith("pdflayer_backend.exe", StringComparison.OrdinalIgnoreCase));
        if (resource is null)
        {
            var local = Path.Combine(AppContext.BaseDirectory, "Backend", "pdflayer_backend.exe");
            if (File.Exists(local))
            {
                return local;
            }

            throw new FileNotFoundException("Das eingebettete PDF-Backend wurde nicht gefunden.");
        }

        using var input = assembly.GetManifestResourceStream(resource) ?? throw new FileNotFoundException("Das PDF-Backend konnte nicht gelesen werden.");
        using var output = File.Create(target);
        input.CopyTo(output);
        return target;
    }
}
