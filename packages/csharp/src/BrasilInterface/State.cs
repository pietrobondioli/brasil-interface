namespace BrasilInterface;

/// <summary>One UF, as <see cref="State"/> returns it. <see cref="Region"/> is N, NE, SE, S or CO (state.R1 to R3).</summary>
public sealed record StateInfo(string IbgeCode, string Uf, string Name, string Region);

/// <summary>One region: its code and its name (state.R3).</summary>
public sealed record RegionInfo(string Code, string Name);

/// <summary>The 26 states and the Federal District: lookups by IBGE code and name, time zones, capitals, and lists (state.R1 to R13).</summary>
public static class State
{
    private const string Letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    private static readonly Shape CodeShape = new("", false, Digits.Decimal, [2], "state.R4");
    private static readonly Shape RegionShape = new("", true, Letters, [], "state.R6");

    /// <summary>One row of the table. <see cref="Timezone"/> is null for AM.</summary>
    private sealed record Row(StateInfo Info, string? Timezone, string Capital);

    private static readonly Lazy<IReadOnlyList<Row>> Rows = new(() =>
        StateStatesData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(c => new Row(new StateInfo(c[0], c[1], c[2], c[3]), c[4].Length == 0 ? null : c[4], c[5]))
            .ToList());

    /// <summary>The UF with this 2-digit IBGE code, or null when there is none (C-NULL-1).</summary>
    public static StateInfo? GetByIbgeCode(string? code) =>
        Normalise.Canonical(code, CodeShape) is { } s ? Rows.Value.FirstOrDefault(r => r.Info.IbgeCode == s)?.Info : null;

    /// <summary>The name of the UF with this 2-digit IBGE code, or null when there is none (C-NULL-1).</summary>
    public static string? GetNameByCode(string? code) => GetByIbgeCode(code)?.Name;

    /// <summary>The IBGE code of the UF with this name, accents and case ignored and spaces collapsed; null when none matches (state.R7).</summary>
    public static string? GetCodeByName(string? name)
    {
        if (Normalise.Bounded(name) is not { Length: > 0 } wanted)
        {
            return null;
        }

        string key = Normalise.Fold(wanted);
        return Rows.Value.FirstOrDefault(r => Normalise.Fold(r.Info.Name) == key)?.Info.IbgeCode;
    }

    /// <summary>The UTC offset of the UF as -HH:MM (state.R8 to R10, R12). Raises invalid_argument for a bad UF and unsupported for AM (state.R11).</summary>
    public static string GetTimezone(string? uf)
    {
        string code = Uf.Of("state.getTimezone", uf, "state.R5");
        return Rows.Value.First(r => r.Info.Uf == code).Timezone
            ?? throw new BrasilInterfaceException(ErrorKind.Unsupported, "state.getTimezone", "state.R11", "state.getTimezone: AM has two time zones and no municipality table (DEC-118)");
    }

    /// <summary>The capital of the UF as a municipality name (state.R13). Raises invalid_argument for a bad UF (state.R5); AM has a capital, so it never raises unsupported.</summary>
    public static string GetCapital(string? uf)
    {
        string code = Uf.Of("state.getCapital", uf, "state.R5");
        return Rows.Value.First(r => r.Info.Uf == code).Capital;
    }

    /// <summary>The 27 UFs in ascending IBGE code order (state.R1, R2, R3).</summary>
    public static IReadOnlyList<StateInfo> List() => Rows.Value.Select(r => r.Info).ToList();

    /// <summary>The UFs of one region in ascending IBGE code order. Raises invalid_argument for a region that is not N, NE, SE, S or CO (state.R6).</summary>
    public static IReadOnlyList<StateInfo> ListByRegion(string? region)
    {
        // Trimmed first: Canonical applies the C-NORM-8 cap, which a region must not have. A region is 1 or 2 letters, so the cap never changes the answer.
        if (Normalise.Canonical(Normalise.Trim(region ?? ""), RegionShape) is not { } key || !Data.StateRegions.ContainsKey(key))
        {
            throw BrasilInterfaceException.BadArgument("state.listByRegion", "region", RegionShape.Rule, "state.listByRegion: region is not N, NE, SE, S or CO");
        }

        return Rows.Value.Where(r => r.Info.Region == key).Select(r => r.Info).ToList();
    }

    /// <summary>The five regions in ascending code order (state.R3).</summary>
    public static IReadOnlyList<RegionInfo> GetRegions() =>
        Data.StateRegions.OrderBy(r => r.Key, StringComparer.Ordinal).Select(r => new RegionInfo(r.Key, r.Value)).ToList();
}
