namespace BrasilInterface;

/// <summary>Result of <see cref="Municipality.GetByCode"/>.</summary>
public sealed record MunicipalityInfo(string Code, string Name, string Uf);

/// <summary>IBGE municipality table: lookup by the seven-digit code, and by name within a UF (municipality.R1 to R8).</summary>
public static class Municipality
{
    private static readonly Shape CodeShape = new("", false, Digits.Decimal, [7], "municipality.R1");
    private static readonly Shape DddShape = new("", false, Digits.Decimal, [2], "municipality.R11");

    /// <summary>One row of the table; the cells are split from the raw text on first use.</summary>
    private sealed record Row(string Code, string Name, string Uf);

    private static readonly Lazy<IReadOnlyList<Row>> Rows = new(() =>
        MunicipalityMunicipalitiesData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(cells => new Row(cells[0], cells[1], cells[2]))
            .ToList());

    /// <summary>One row of the area-code table: the municipality code, its DDD and its UF.</summary>
    private sealed record AreaRow(string Code, string Ddd, string Uf);

    private static readonly Lazy<IReadOnlyList<AreaRow>> AreaRows = new(() =>
        MunicipalityAreaCodesData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(cells => new AreaRow(cells[0], cells[1], cells[2]))
            .ToList());

    /// <summary>The municipality with this seven-digit IBGE code, or null when there is none.</summary>
    public static MunicipalityInfo? GetByCode(string? code)
    {
        if (Normalise.Canonical(code, CodeShape) is not { } s)
        {
            return null;
        }

        return Rows.Value.FirstOrDefault(row => row.Code == s) is { } row ? new MunicipalityInfo(row.Code, row.Name, row.Uf) : null;
    }

    /// <summary>Every municipality, in code order (municipality.R10).</summary>
    public static IReadOnlyList<MunicipalityInfo> List() =>
        Rows.Value.Select(row => new MunicipalityInfo(row.Code, row.Name, row.Uf)).ToList();

    /// <summary>The current municipalities of one DDD, in code order (municipality.R11). A value that is not 2 digits is invalid_input, and so is a 2-digit value that is not one of the 67 DDDs.</summary>
    public static IReadOnlyList<MunicipalityInfo> ListByAreaCode(string? ddd)
    {
        string code = Normalise.Require("municipality.listByAreaCode", Normalise.Canonical(ddd, DddShape), DddShape);
        HashSet<string> codes = AreaRows.Value.Where(row => row.Ddd == code).Select(row => row.Code).ToHashSet();
        if (codes.Count == 0)
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, "municipality.listByAreaCode", "municipality.R11", "municipality.listByAreaCode: not one of the 67 DDDs");
        }

        return Rows.Value
            .Where(row => codes.Contains(row.Code))
            .Select(row => new MunicipalityInfo(row.Code, row.Name, row.Uf))
            .ToList();
    }

    /// <summary>The IBGE code of a municipality by name, within the UF when one is given; null when none matches.</summary>
    public static string? GetCodeByName(string? name, string? uf)
    {
        string state = Uf.Of("municipality.getCodeByName", uf);
        if (Normalise.Bounded(name) is not { Length: > 0 } wanted)
        {
            return null;
        }

        string key = Normalise.Fold(wanted);
        return Rows.Value.FirstOrDefault(row => row.Uf == state && Normalise.Fold(row.Name) == key)?.Code;
    }
}
