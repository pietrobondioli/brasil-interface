namespace BrasilInterface;

/// <summary>Result of <see cref="AreaCode.GetInfo"/>: a DDD and its UFs, sorted, one or two of them (areaCode.R6).</summary>
public sealed record AreaCodeInfo(string Ddd, IReadOnlyList<string> States);

/// <summary>DDD: the area code of each municipality, and the UFs and DDDs of the table (areaCode.R1 to R6).</summary>
public static class AreaCode
{
    private static readonly Shape CodeShape = new(" ", false, Digits.Decimal, [7], "areaCode.R3");
    private static readonly Shape DddShape = new(" ", false, Digits.Decimal, [2], "areaCode.R4");

    /// <summary>One row of the table: the 7-digit code, its DDD and its UF. The cells are split from the raw text on first use.</summary>
    private sealed record Row(string Code, string Ddd, string Uf);

    private static readonly Lazy<IReadOnlyList<Row>> Rows = new(() =>
        AreaCodeAreaCodesData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(cells => new Row(cells[0], cells[1], cells[2]))
            .ToList());

    /// <summary>The DDD of the current municipality with this seven-digit code, or null when the code is absent, malformed or not current. Never throws (C-NULL-1).</summary>
    public static string? GetByMunicipalityCode(string? code)
    {
        if (Normalise.Canonical(code, CodeShape) is not { } s)
        {
            return null;
        }

        return Rows.Value.FirstOrDefault(row => row.Code == s)?.Ddd;
    }

    /// <summary>The DDD with its UFs. A value that is not 2 digits is invalid_input (areaCode.R4); a 2-digit value that is not one of the 67 DDDs is invalid_input (areaCode.R1).</summary>
    public static AreaCodeInfo GetInfo(string? ddd)
    {
        string code = Normalise.Require("areaCode.getInfo", Normalise.Canonical(ddd, DddShape), DddShape);
        List<string> states = Rows.Value
            .Where(row => row.Ddd == code)
            .Select(row => row.Uf)
            .Distinct()
            .Order(StringComparer.Ordinal)
            .ToList();
        if (states.Count == 0)
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, "areaCode.getInfo", "areaCode.R1", "areaCode.getInfo: not one of the 67 DDDs");
        }

        return new AreaCodeInfo(code, states);
    }

    /// <summary>The DDDs with a current municipality in the UF, sorted. An unknown UF is invalid_argument (C-NORM-9).</summary>
    public static IReadOnlyList<string> ListByState(string? uf)
    {
        string state = Uf.Of("areaCode.listByState", uf);
        return Rows.Value
            .Where(row => row.Uf == state)
            .Select(row => row.Ddd)
            .Distinct()
            .Order(StringComparer.Ordinal)
            .ToList();
    }
}
