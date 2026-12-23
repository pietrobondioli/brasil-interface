namespace BrasilInterface;

/// <summary>NCM item codes: the 10,516 items of the Siscomex file, the NNNN.NN.NN mask (ncm.R1 to R3).</summary>
public static class Ncm
{
    private static readonly Shape ShapeOf = new(". ", false, Digits.Decimal, [8], "ncm.R1");

    private static readonly HashSet<string> Items = new(
        NcmNcmData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Replace(".", "", StringComparison.Ordinal)));

    private static readonly int[] PrintedDots = [4, 7];

    /// <summary>True when the value is one of the 10,516 items of the table, after the shape check (ncm.R2).</summary>
    public static bool IsValid(string? value) =>
        !DotOutOfPlace(value) && Normalise.Canonical(value, ShapeOf) is { } digits && Items.Contains(digits);

    /// <summary>The item as NNNN.NN.NN (ncm.R3). Raises invalid_input for a value of the wrong shape. Does not check the table.</summary>
    public static string Format(string? value) => Digits.Mask("dddd.dd.dd", Checked("ncm.format", value));

    /// <summary>The 8-digit canonical form (ncm.R3). Raises invalid_input for a value of the wrong shape. Does not check the table.</summary>
    public static string Parse(string? value) => Checked("ncm.parse", value);

    /// <summary>The canonical form, or invalid_input under ncm.R3 when a dot is out of place (DEC-244).</summary>
    private static string Checked(string function, string? value)
    {
        if (DotOutOfPlace(value))
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, "ncm.R3", $"{function}: a dot is not in NNNN.NN.NN");
        }

        return Normalise.Require(function, Normalise.Canonical(value, ShapeOf), ShapeOf);
    }

    /// <summary>
    /// A dot counts only in the printed form NNNN.NN.NN, and only on a complete code: 8 characters once the spaces and dots
    /// are removed (DEC-244). Never throws.
    /// </summary>
    private static bool DotOutOfPlace(string? value)
    {
        if (Normalise.Bounded(value) is not { } text)
        {
            return false;
        }

        string chars = text.Replace(" ", "", StringComparison.Ordinal);
        int[] dots = [.. Enumerable.Range(0, chars.Length).Where(i => chars[i] == '.')];
        return chars.Length - dots.Length == 8 && dots.Length > 0 && !dots.SequenceEqual(PrintedDots);
    }
}
