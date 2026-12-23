using System.Globalization;
using System.Linq;
using System.Text;

namespace BrasilInterface;

/// <summary>The four fields of a CNM (certidao.R8).</summary>
public sealed record CertidaoInfo(string Cns, string Book, string Number, string CheckDigits);

/// <summary>
/// Codigo Nacional de Matricula (CNM): 16 digits shown CCCCCC.L.NNNNNNN-DD (certidao.R1 to R4). There is no IsValid: it is on
/// hold (DEC-2).
/// </summary>
public static class Certidao
{
    private static readonly Shape ShapeOf = new("", false, Digits.Decimal, [16], "certidao.R1");
    private const string MaskPattern = "dddddd.d.ddddddd-dd";

    /// <summary>Formats as CCCCCC.L.NNNNNNN-DD (certidao.R1 to R3). Does not check the check digits.</summary>
    public static string Format(string? value) => Digits.Mask(MaskPattern, Require("certidao.format", value));

    /// <summary>The 16 digits without the mask (certidao.R1 to R3). Does not check the check digits.</summary>
    public static string Parse(string? value) => Require("certidao.parse", value);

    /// <summary>The four fields of a valid CNM. Throws invalid_input for a wrong shape or book, and invalid_check_digit when DD is wrong (R4).</summary>
    public static CertidaoInfo GetInfo(string? value)
    {
        string s = Require("certidao.getInfo", value);
        if (CheckDigits(s[..14]) != s[14..])
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidCheckDigit,
                "certidao.getInfo",
                "certidao.R4",
                "certidao.getInfo: wrong check digits");
        }

        return new CertidaoInfo(s[..6], s[6..7], s[7..14], s[14..]);
    }

    /// <summary>The 16 digits, with the book (certidao.R3) checked.</summary>
    private static string Require(string function, string? value)
    {
        string? text = Unmask(value);
        string s = Normalise.Canonical(text, ShapeOf) ?? throw new BrasilInterfaceException(
            ErrorKind.InvalidInput,
            function,
            RuleOf(text),
            $"{function}: value has the wrong shape");
        if (s[6] is not ('2' or '3'))
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidInput,
                function,
                "certidao.R3",
                $"{function}: the book is not 2 or 3");
        }

        return s;
    }

    /// <summary>The value without its three separators when it is exactly the masked form (DEC-292). Otherwise the value itself.</summary>
    private static string? Unmask(string? value)
    {
        if (Normalise.Bounded(value) is not { } text)
        {
            return value;
        }

        Rune[] runes = text.EnumerateRunes().ToArray();
        if (runes.Length != MaskPattern.Length)
        {
            return value;
        }

        var sb = new StringBuilder(16);
        for (int i = 0; i < runes.Length; i++)
        {
            if (MaskPattern[i] == 'd')
            {
                sb.Append(runes[i].ToString());
            }
            else if (runes[i].Value != MaskPattern[i])
            {
                return value;
            }
        }

        return sb.ToString();
    }

    /// <summary>R2 when a character is neither a letter nor a digit, else R1 (letters, non-ASCII digits, length, a null value).</summary>
    private static string RuleOf(string? text) =>
        Normalise.Bounded(text) is { } t && t.EnumerateRunes().Any(r => !IsLetterOrNumber(r))
            ? "certidao.R2"
            : "certidao.R1";

    /// <summary>A letter or a number, as TS checks it with \p{L}\p{N}.</summary>
    private static bool IsLetterOrNumber(Rune r) =>
        Rune.GetUnicodeCategory(r) is <= UnicodeCategory.OtherLetter
            or >= UnicodeCategory.DecimalDigitNumber and <= UnicodeCategory.OtherNumber;

    /// <summary>The check digits DD of the 14-digit number N: 98 - ((N * 100) mod 97), as two digits (R4).</summary>
    private static string CheckDigits(string n14)
    {
        int r = 0;
        foreach (char c in n14)
        {
            r = (r * 10 + Digits.Value(c)) % 97;
        }

        return (98 - r * 3 % 97).ToString("00", CultureInfo.InvariantCulture);
    }
}
