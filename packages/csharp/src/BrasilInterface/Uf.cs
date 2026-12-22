namespace BrasilInterface;

/// <summary>The 27 UF codes (C-NORM-9).</summary>
internal static class Uf
{
    private static readonly HashSet<string> Codes = new(StringComparer.Ordinal)
    {
        "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI",
        "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
    };

    /// <summary>The canonical UF of an argument or option, or invalid_argument naming <paramref name="rule"/>. Two ASCII letters only, checked before folding.</summary>
    internal static string Of(string function, string? value, string rule = "C-NORM-9")
    {
        string code = Normalise.Trim(value ?? "");
        string upper = code.ToUpperInvariant();
        if (code.Length != 2 || !char.IsAsciiLetter(code[0]) || !char.IsAsciiLetter(code[1]) || !Codes.Contains(upper))
        {
            throw BrasilInterfaceException.BadArgument(function, "uf", rule, "uf is not one of the 27 codes");
        }

        return upper;
    }
}
