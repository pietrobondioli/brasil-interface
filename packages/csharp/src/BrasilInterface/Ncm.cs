namespace BrasilInterface;

/// <summary>NCM item codes: the 10,516 items of the Siscomex file, the NNNN.NN.NN mask (ncm.R1 to R3).</summary>
public static class Ncm
{
    private static readonly Shape ShapeOf = new(". ", false, Digits.Decimal, [8], "ncm.R1");

    private static readonly HashSet<string> Items = new(
        NcmNcmData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Replace(".", "", StringComparison.Ordinal)));

    /// <summary>True when the value is one of the 10,516 items of the table, after the shape check (ncm.R2).</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } digits && Items.Contains(digits);

    /// <summary>The item as NNNN.NN.NN (ncm.R3). Raises invalid_input for a value of the wrong shape. Does not check the table.</summary>
    public static string Format(string? value) =>
        Digits.Mask("dddd.dd.dd", Normalise.Require("ncm.format", Normalise.Canonical(value, ShapeOf), ShapeOf));

    /// <summary>The 8-digit canonical form (ncm.R3). Raises invalid_input for a value of the wrong shape. Does not check the table.</summary>
    public static string Parse(string? value) =>
        Normalise.Require("ncm.parse", Normalise.Canonical(value, ShapeOf), ShapeOf);
}
