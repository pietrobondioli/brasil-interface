using System.Text.RegularExpressions;

namespace BrasilInterface.Apis;

/// <summary>Argument checks shared by the clients: the UF (C-NORM-9) and the seven-digit IBGE code (ibge.R2).</summary>
internal static class Text
{
    private static readonly string[] Ufs =
        ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI",
            "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"];

    /// <summary>Unicode White_Space (C-NORM-2), written out so no platform trim is used.</summary>
    private static readonly char[] WhiteSpace =
        ['\t', '\n', '\v', '\f', '\r', ' ', '\u0085', '\u00A0', '\u1680', '\u2000', '\u2001', '\u2002', '\u2003',
            '\u2004', '\u2005', '\u2006', '\u2007', '\u2008', '\u2009', '\u200A', '\u2028', '\u2029', '\u202F', '\u205F', '\u3000'];

    /// <summary>The argument without its C-NORM-2 spaces. Not a string is empty.</summary>
    internal static string Trimmed(string? value) => value is null ? "" : value.Trim(WhiteSpace);

    /// <summary>C-NORM-8: at most 256 code points, counted before trim. Not a string is left to the caller.</summary>
    internal static bool WithinCap(string? value) => value is null || value.EnumerateRunes().Count() <= 256;

    /// <summary>False when a surrogate has no pair, which is not Unicode text (C-NORM-1). Callers check null first.</summary>
    internal static bool WellFormed(string value)
    {
        for (int i = 0; i < value.Length; i++)
        {
            if (!char.IsSurrogate(value[i]))
            {
                continue;
            }

            if (!char.IsHighSurrogate(value[i]) || i + 1 == value.Length || !char.IsLowSurrogate(value[i + 1]))
            {
                return false;
            }

            i++;
        }

        return true;
    }

    /// <summary>The canonical UF, or invalid_argument (C-NORM-9). Two ASCII letters are checked before folding.</summary>
    internal static string UfOf(string fn, string? value)
    {
        string code = Trimmed(value);
        string uf = code.ToUpperInvariant();
        if (code.Length != 2 || !char.IsAsciiLetter(code[0]) || !char.IsAsciiLetter(code[1]) || Array.IndexOf(Ufs, uf) < 0)
        {
            throw BrasilInterfaceApiException.BadArgument(fn, "uf", "C-NORM-9", "uf is not one of the 27 codes");
        }

        return uf;
    }

    /// <summary>A code of seven ASCII digits, or invalid_argument (ibge.R2). Over 256 code points is invalid_argument; null or not text is invalid_input (DEC-342, DEC-345).</summary>
    internal static string CodeOf(string fn, string? value)
    {
        if (!WithinCap(value))
        {
            throw BrasilInterfaceApiException.BadArgument(fn, "code", "ibge.R2", "code is over 256 code points");
        }

        if (value is null || !WellFormed(value))
        {
            throw BrasilInterfaceApiException.BadInput(fn, "code", "C-NORM-1", "code is not valid text");
        }

        string code = Trimmed(value).Replace(" ", "", StringComparison.Ordinal);
        if (code.Length != 7 || code.AsSpan().IndexOfAnyExceptInRange('0', '9') >= 0)
        {
            throw BrasilInterfaceApiException.BadArgument(fn, "code", "ibge.R2", "code is not 7 digits");
        }

        return code;
    }
}
