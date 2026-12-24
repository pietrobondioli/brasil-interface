namespace BrasilInterface;

/// <summary>Simples Nacional CSOSN: the 10 codes of Annex III-A (csosn.R1 to R3).</summary>
public static class Csosn
{
    private static readonly Shape ShapeOf = new(" ", false, Digits.Decimal, [3], "csosn.R3");

    private static readonly string[] Codes = ["101", "102", "103", "201", "202", "203", "300", "400", "500", "900"];

    /// <summary>True when the value is one of the 10 CSOSN codes of Annex III-A (csosn.R5). Never throws because of the value.</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && Array.IndexOf(Codes, s) >= 0;
}
