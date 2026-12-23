namespace BrasilInterface;

/// <summary>Result of <see cref="Nbs.Get"/>: the nine-digit code and the title printed on its row (nbs.R3).</summary>
public sealed record NbsInfo(string Code, string Title);

/// <summary>NBS codes: the 915 codes of the table, the N.NNNN.NN.NN mask (nbs.R1 to R4).</summary>
public static class Nbs
{
    // C-NORM-3: the dot and the space are removed. Nine digits, the first of them 1 (R1, R4).
    private static readonly Shape ShapeOf = new(". ", false, Digits.Decimal, [9], "nbs.R4");

    /// <summary>One row of the table; the cells are split from the raw text on first use.</summary>
    private sealed record Row(string Code, string Title);

    private static readonly Lazy<IReadOnlyList<Row>> Rows = new(() =>
        NbsCodesData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(cells => new Row(cells[0], cells[1]))
            .ToList());

    /// <summary>True when the value is one of the 915 codes of the table (nbs.R2).</summary>
    public static bool IsValid(string? value) => Get(value) is not null;

    /// <summary>The record of a code, or null when the value is not one of the 915 codes (C-NULL-1). Never throws.</summary>
    public static NbsInfo? Get(string? value)
    {
        if (Key(value) is not { } code)
        {
            return null;
        }

        return Rows.Value.FirstOrDefault(row => row.Code == code) is { } row
            ? new NbsInfo(row.Code, row.Title)
            : null;
    }

    /// <summary>The code as N.NNNN.NN.NN (nbs.R4). Raises invalid_input for a value of the wrong shape.</summary>
    public static string Format(string? value) => Digits.Mask("d.dddd.dd.dd", Normalise.Require("nbs.format", Key(value), ShapeOf));

    /// <summary>The nine-digit canonical form (nbs.R4). Does not check the table. Raises invalid_input for a value of the wrong shape.</summary>
    public static string Parse(string? value) => Normalise.Require("nbs.parse", Key(value), ShapeOf);

    /// <summary>The nine-digit form, or null when the value is not nine digits with the first of them 1.</summary>
    private static string? Key(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && s[0] == '1' ? s : null;
}
