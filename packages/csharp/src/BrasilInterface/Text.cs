using System.Linq;
using System.Text;

namespace BrasilInterface;

/// <summary>Text helpers: the first letter in upper case, and accents removed (text.R1 to R5).</summary>
public static class Text
{
    private const int MaxCodePoints = 256; // C-NORM-8, counted as given (DEC-271)

    // C-NORM-10: the letters of the table with their upper-case pairs. Nothing else changes case.
    private const string Lower = "abcdefghijklmnopqrstuvwxyzáàâãäçéêíóôõúü";
    private const string Upper = "ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÂÃÄÇÉÊÍÓÔÕÚÜ";

    // C-NORM-10: accents fold to the base letter, the same case. No Unicode normalisation (DEC-77).
    private const string Accented = "áàâãäçéêíóôõúüÁÀÂÃÄÇÉÊÍÓÔÕÚÜ";
    private const string Base = "aaaaaceeiooouuAAAAACEEIOOOUU";

    /// <summary>The first letter in upper case, the rest unchanged: "josé da silva" is "José da silva".</summary>
    public static string Capitalize(string? value)
    {
        string s = TextOf("text.capitalize", value);
        if (s.Length == 0)
        {
            return s;
        }

        // TextOf has rejected lone surrogates, so a high surrogate here starts a pair.
        int width = char.IsHighSurrogate(s[0]) ? 2 : 1;
        int at = Lower.IndexOf(s[..width], StringComparison.Ordinal);
        return at < 0 ? s : Upper[at] + s[width..];
    }

    /// <summary>The value with the accents of Portuguese letters removed: "ação" is "acao".</summary>
    public static string RemoveAccents(string? value)
    {
        string s = TextOf("text.removeAccents", value);
        var sb = new StringBuilder(s.Length);
        foreach (char c in s)
        {
            int at = Accented.IndexOf(c, StringComparison.Ordinal);
            sb.Append(at < 0 ? c : Base[at]);
        }

        return sb.ToString();
    }

    /// <summary>The value itself when it is text of at most 256 code points (text.R5).</summary>
    private static string TextOf(string function, string? value)
    {
        if (value is null)
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, "text.R5", $"{function}: value is not a string");
        }

        if (value.Length > MaxCodePoints && value.EnumerateRunes().Count() > MaxCodePoints)
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, "text.R5", $"{function}: value is over 256 code points");
        }

        if (!IsWellFormed(value))
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, "text.R5", $"{function}: value has a lone surrogate");
        }

        return value;
    }

    // C-NORM-1: a lone surrogate is not text. A high surrogate followed by a low one is one code point.
    private static bool IsWellFormed(string value)
    {
        for (int i = 0; i < value.Length; i++)
        {
            if (char.IsHighSurrogate(value[i]) && i + 1 < value.Length && char.IsLowSurrogate(value[i + 1]))
            {
                i++;
            }
            else if (char.IsSurrogate(value[i]))
            {
                return false;
            }
        }

        return true;
    }
}
