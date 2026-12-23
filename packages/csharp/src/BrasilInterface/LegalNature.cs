namespace BrasilInterface;

/// <summary>Result of <see cref="LegalNature.Get"/>: a code of the table with its name and category (legalNature.R9, R10).</summary>
public sealed record LegalNatureInfo(string Code, string Description, string Category);

/// <summary>Legal nature codes (natureza jurídica): the 92 codes of the table, shown as NNN-D (legalNature.R1 to R14).</summary>
public static class LegalNature
{
    // Every shape failure, a value over the cap or not text included, breaks legalNature.R8 (DEC-223, DEC-225).
    private static readonly Shape ShapeOf = new("- ", false, Digits.Decimal, [4], "legalNature.R8");

    private static readonly Lazy<IReadOnlyList<LegalNatureInfo>> Rows = new(() =>
        LegalNatureLegalNatureData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(cells => new LegalNatureInfo(cells[0], cells[1], cells[2]))
            .ToList());

    /// <summary>True when the value is one of the 92 codes of the table (legalNature.R3). Never throws.</summary>
    public static bool IsValid(string? value) => Get(value) is not null;

    /// <summary>The record of a code, or null when the value is not one of the 92 codes (C-NULL-1). Never throws.</summary>
    public static LegalNatureInfo? Get(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } code
            ? Rows.Value.FirstOrDefault(row => row.Code == code)
            : null;

    /// <summary>The name of a code, or null when the value is not one of the 92 codes (C-NULL-1). Never throws.</summary>
    public static string? GetDescription(string? value) => Get(value)?.Description;

    /// <summary>The code as NNN-D (legalNature.R12). Checks the shape only, not the table (C-SIG-2).</summary>
    public static string Format(string? value) => Digits.Mask("ddd-d", Require("legalNature.format", value));

    /// <summary>The 4-digit canonical form (legalNature.R13). Checks the shape only, not the table (C-SIG-2).</summary>
    public static string Parse(string? value) => Require("legalNature.parse", value);

    /// <summary>A code of the table, for test data only (C-SIG-5): never use it as a real code.</summary>
    public static string Generate() => Rows.Value[Digits.SystemRandom(Rows.Value.Count)].Code;

    /// <summary>The 92 records, in ascending code order (legalNature.R5, R14).</summary>
    public static IReadOnlyList<LegalNatureInfo> List() => Rows.Value;

    /// <summary>
    /// The records of one category, in ascending code order (legalNature.R10, R14). The category is trimmed (R6).
    /// Raises invalid_argument, field <c>category</c>, for anything that is not 1 to 5.
    /// </summary>
    public static IReadOnlyList<LegalNatureInfo> ListByCategory(string? category)
    {
        string? digit = category is null ? null : Normalise.Trim(category);
        if (digit is null || !Data.LegalNatureCategories.ContainsKey(digit))
        {
            throw BrasilInterfaceException.BadArgument(
                "legalNature.listByCategory", "category", "legalNature.R10", "category must be 1, 2, 3, 4 or 5");
        }

        return Rows.Value.Where(row => row.Category == digit).ToList();
    }

    private static string Require(string function, string? value) =>
        Normalise.Require(function, Normalise.Canonical(value, ShapeOf), ShapeOf);
}
