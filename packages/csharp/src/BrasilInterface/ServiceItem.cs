using System.Text.RegularExpressions;

namespace BrasilInterface;

/// <summary>Result of <see cref="ServiceItem.Get"/>: the subitem code in the N.NN form and its wording in force (serviceItem.R3).</summary>
public sealed record ServiceItemInfo(string Code, string Description);

/// <summary>Service list subitems, N.NN: the 200 subitems with a wording (serviceItem.R1 to R3).</summary>
public static class ServiceItem
{
    // C-NORM-3: the space is removed; the dot is part of the code.
    private static readonly Shape ShapeOf = new(" ", false, Digits.Decimal + ".", [], "serviceItem.R1");

    // R1: item 1 to 40 with no leading zero, a dot, then two digits.
    private static readonly Regex SubitemForm = new(@"\A(?:[1-9]|[1-3][0-9]|40)\.[0-9]{2}\z", RegexOptions.CultureInvariant);

    /// <summary>One row of the table; the cells are split from the raw text on first use.</summary>
    private sealed record Row(string Code, string Description);

    private static readonly Lazy<IReadOnlyList<Row>> Rows = new(() =>
        ServiceItemSubitemsData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(cells => new Row(cells[0], cells[1]))
            .ToList());

    /// <summary>True when the value is one of the 200 subitems with a wording (serviceItem.R2).</summary>
    public static bool IsValid(string? value) => Get(value) is not null;

    /// <summary>The record of a subitem, or null when the value is not one of the 200 subitems (C-NULL-1). Never throws.</summary>
    public static ServiceItemInfo? Get(string? value)
    {
        if (Normalise.Canonical(value, ShapeOf) is not { } code || !SubitemForm.IsMatch(code))
        {
            return null;
        }

        return Rows.Value.FirstOrDefault(row => row.Code == code) is { } row
            ? new ServiceItemInfo(row.Code, row.Description)
            : null;
    }
}
