namespace PDFLayerPrint;

public sealed class PdfInfo
{
    public int PageCount { get; set; }
    public List<LayerInfo> Layers { get; set; } = [];
}

public sealed class LayerInfo
{
    public int Number { get; set; }
    public string Text { get; set; } = "";
    public bool On { get; set; }
    public bool Locked { get; set; }
    public string Type { get; set; } = "checkbox";
    public int Depth { get; set; }
}

public sealed class PrinterInfo
{
    public string Default { get; set; } = "";
    public List<string> Printers { get; set; } = [];
}

public sealed class ReleaseInfo
{
    public string TagName { get; set; } = "";
    public string HtmlUrl { get; set; } = "";
}
