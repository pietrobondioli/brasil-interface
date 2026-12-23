namespace BrasilInterface;

/// <summary>
/// Result of <see cref="ClassTrib.Get"/>: the fields of a cClassTrib code in the table and its validity dates. ValidUntil is
/// null while the code is in force (classTrib.R2, R3, DEC-245).
/// </summary>
public sealed record ClassTribInfo(string Code, string Description, string Cst, string ValidFrom, string? ValidUntil);

/// <summary>cClassTrib codes: the 173 codes of the table and the CST each one belongs to (classTrib.R1 to R3).</summary>
public static class ClassTrib
{
    private static readonly Shape ShapeOf = new(" ", false, Digits.Decimal, [6], "classTrib.R1");

    /// <summary>One row of the table; the cells are split from the raw text on first use.</summary>
    private sealed record Row(string Code, string Description, string Cst, string ValidFrom, string? ValidUntil);

    private static readonly Lazy<IReadOnlyList<Row>> Rows = new(() =>
        ClassTribClassTribData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(cells => new Row(cells[0], cells[1], cells[2], cells[3], string.IsNullOrEmpty(cells[4]) ? null : cells[4]))
            .ToList());

    /// <summary>True when the value is one of the 173 codes of the table, after the shape check (classTrib.R2).</summary>
    public static bool IsValid(string? value) => Get(value) is not null;

    /// <summary>The record of a code, or null when the value is not one of the 173 codes (C-NULL-1). Never throws.</summary>
    public static ClassTribInfo? Get(string? value)
    {
        if (Normalise.Canonical(value, ShapeOf) is not { } code)
        {
            return null;
        }

        return Rows.Value.FirstOrDefault(row => row.Code == code) is { } row
            ? new ClassTribInfo(row.Code, row.Description, row.Cst, row.ValidFrom, row.ValidUntil)
            : null;
    }
}
