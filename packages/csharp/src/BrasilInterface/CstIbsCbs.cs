namespace BrasilInterface;

/// <summary>Result of <see cref="CstIbsCbs.Get"/>: the fields of a CST IBS/CBS code in the table (cstIbsCbs.R2, R3).</summary>
public sealed record CstIbsCbsInfo(string Code, string Description);

/// <summary>CST IBS/CBS codes: the 18 codes of the table and their wording (cstIbsCbs.R1 to R3).</summary>
public static class CstIbsCbs
{
    private static readonly Shape ShapeOf = new(" ", false, Digits.Decimal, [3], "cstIbsCbs.R1");

    /// <summary>One row of the table; the cells are split from the raw text on first use.</summary>
    private sealed record Row(string Code, string Description);

    private static readonly Lazy<IReadOnlyList<Row>> Rows = new(() =>
        CstIbsCbsCstIbsCbsData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(cells => new Row(cells[0], cells[1]))
            .ToList());

    /// <summary>True when the value is one of the 18 codes of the table, after the shape check (cstIbsCbs.R2).</summary>
    public static bool IsValid(string? value) => Get(value) is not null;

    /// <summary>The record of a code, or null when the value is not one of the 18 codes (C-NULL-1). Never throws.</summary>
    public static CstIbsCbsInfo? Get(string? value)
    {
        if (Normalise.Canonical(value, ShapeOf) is not { } code)
        {
            return null;
        }

        return Rows.Value.FirstOrDefault(row => row.Code == code) is { } row
            ? new CstIbsCbsInfo(row.Code, row.Description)
            : null;
    }
}
