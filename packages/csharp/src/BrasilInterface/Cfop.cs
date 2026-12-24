using System.Text;

namespace BrasilInterface;

/// <summary>Result of <see cref="Cfop.Get"/>: the fields of a CFOP code in the table (cfop.R4, R5).</summary>
public sealed record CfopInfo(string Code, string Description, string Direction, string Destination);

/// <summary>CFOP codes: the 619 codes of the table, the X.XXX mask and the wording in force (cfop.R1 to R7).</summary>
public static class Cfop
{
    private static readonly Shape ShapeOf = new(". ", false, Digits.Decimal, [4], "cfop.R1", new Steps("cfop.R2", "cfop.R1", "cfop.R1"));

    /// <summary>One row of the table; the cells are split from the raw text on first use.</summary>
    private sealed record Row(string Code, string Description, string Direction, string Destination);

    private static readonly Lazy<IReadOnlyList<Row>> Rows = new(() =>
        CfopCfopData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(cells => new Row(cells[0], cells[1], cells[2], cells[3]))
            .ToList());

    /// <summary>True when the value is one of the 619 codes of the table, after R1 and R2 (cfop.R3).</summary>
    public static bool IsValid(string? value) => Get(value) is not null;

    /// <summary>The record of a code, or null when the value is not one of the 619 codes (C-NULL-1). Never throws.</summary>
    public static CfopInfo? Get(string? value)
    {
        if (Normalise.Canonical(value, ShapeOf) is not { } s)
        {
            return null;
        }

        string code = Digits.Mask("d.ddd", s);
        return Rows.Value.FirstOrDefault(row => row.Code == code) is { } row
            ? new CfopInfo(row.Code, row.Description, row.Direction, row.Destination)
            : null;
    }

    /// <summary>The code as X.XXX (cfop.R6). Raises invalid_input for a value of the wrong shape.</summary>
    public static string Format(string? value) => Digits.Mask("d.ddd", Normalise.Require("cfop.format", value, ShapeOf));

    /// <summary>The 4-digit canonical form (cfop.R7). Does not check the table. Raises invalid_input for a value of the wrong shape.</summary>
    public static string Parse(string? value) => Normalise.Require("cfop.parse", value, ShapeOf);
}
