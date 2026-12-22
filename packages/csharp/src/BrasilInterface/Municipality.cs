using System.Text;

namespace BrasilInterface;

/// <summary>Result of <see cref="Municipality.GetByCode"/>.</summary>
public sealed record MunicipalityInfo(string Code, string Name, string Uf);

/// <summary>IBGE municipality table: lookup by the seven-digit code, and by name within a UF (municipality.R1 to R8).</summary>
public static class Municipality
{
    private static readonly Shape CodeShape = new("", false, Digits.Decimal, [7], "municipality.R1");

    /// <summary>One row of the table; the cells are split from the raw text on first use.</summary>
    private sealed record Row(string Code, string Name, string Uf);

    private static readonly Lazy<IReadOnlyList<Row>> Rows = new(() =>
        MunicipalityMunicipalitiesData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(cells => new Row(cells[0], cells[1], cells[2]))
            .ToList());

    /// <summary>The accented letters that fold, and the base letter of each group (C-NORM-10).</summary>
    private static readonly string[] Accents = ["áàâãäÁÀÂÃÄ", "çÇ", "éêÉÊ", "íÍ", "óôõÓÔÕ", "úüÚÜ"];
    private const string Bases = "aceiou";

    /// <summary>The form two names are compared in: one space between words, no accents, ASCII lower case (R3).</summary>
    private static string Fold(string name)
    {
        var sb = new StringBuilder();
        foreach (char c in Normalise.Collapse(name))
        {
            char lower = c is >= 'A' and <= 'Z' ? (char)(c + 32) : c;
            sb.Append(BaseOf(lower));
        }

        return sb.ToString();
    }

    private static char BaseOf(char c)
    {
        for (int i = 0; i < Accents.Length; i++)
        {
            if (Accents[i].Contains(c, StringComparison.Ordinal))
            {
                return Bases[i];
            }
        }

        return c;
    }

    /// <summary>The municipality with this seven-digit IBGE code, or null when there is none.</summary>
    public static MunicipalityInfo? GetByCode(string? code)
    {
        if (Normalise.Canonical(code, CodeShape) is not { } s)
        {
            return null;
        }

        return Rows.Value.FirstOrDefault(row => row.Code == s) is { } row ? new MunicipalityInfo(row.Code, row.Name, row.Uf) : null;
    }

    /// <summary>The IBGE code of a municipality by name, within the UF when one is given; null when none matches.</summary>
    public static string? GetCodeByName(string? name, string? uf)
    {
        string state = Uf.Of("municipality.getCodeByName", uf);
        if (Normalise.Bounded(name) is not { Length: > 0 } wanted)
        {
            return null;
        }

        string key = Fold(wanted);
        return Rows.Value.FirstOrDefault(row => row.Uf == state && Fold(row.Name) == key)?.Code;
    }
}
