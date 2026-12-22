using System.Text;

namespace BrasilInterface;

/// <summary>Result of <see cref="NfeKey.GetInfo"/>: the fields of an NF-e access key (nfeKey.R6, R7).</summary>
public sealed record NfeKeyInfo(
    string Uf,
    string YearMonth,
    string Issuer,
    string Model,
    string Series,
    string Number,
    string EmissionType,
    string NumericCode,
    string CheckDigit);

/// <summary>NF-e access key: 44 characters, letters allowed in positions 7-18 (nfeKey.R1 to R5).</summary>
public static class NfeKey
{
    private static readonly Shape ShapeOf = new(" ", true, Digits.AlnumUpper, [44], "nfeKey.R1");
    private const string MaskPattern = "dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd";

    /// <summary>True when the value has 44 characters, the layout of R4 and the check digit of R5 right.</summary>
    public static bool IsValid(string? value) =>
        Canonical(value) is { } s && s[43] == Digits.KeyCheckDigit(s[..43]);

    /// <summary>The 44 characters in groups of four, separated by spaces (nfeKey.R8). The check digit is not checked.</summary>
    public static string Format(string? value) => Digits.Mask(MaskPattern, Require("nfeKey.format", value));

    /// <summary>The 44-character canonical form (nfeKey.R9). The check digit is not checked.</summary>
    public static string Parse(string? value) => Require("nfeKey.parse", value);

    /// <summary>The fields of a valid key (nfeKey.R6, R7). Raises invalid_check_digit when R5 fails.</summary>
    public static NfeKeyInfo GetInfo(string? value)
    {
        string s = Require("nfeKey.getInfo", value);
        if (s[43] != Digits.KeyCheckDigit(s[..43]))
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidCheckDigit,
                "nfeKey.getInfo",
                "nfeKey.R5",
                "nfeKey.getInfo: check digit does not match");
        }

        return new NfeKeyInfo(
            s[..2],
            $"20{s[2..4]}-{s[4..6]}",
            s[6..20],
            s[20..22],
            s[22..25],
            s[25..34],
            s[34..35],
            s[35..43],
            s[43..]);
    }

    /// <summary>The canonical form when it has 44 characters and the R4 layout, else null. Never throws.</summary>
    private static string? Canonical(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && LayoutOk(s) ? s : null;

    /// <summary>Positions 1-6 and 19-44 are digits (R4). Positions 7-18 may be letters, folded by the shape (R3).</summary>
    private static bool LayoutOk(string s) =>
        s.AsSpan(0, 6).IndexOfAnyExcept(Digits.DecimalChars) < 0 && s.AsSpan(18).IndexOfAnyExcept(Digits.DecimalChars) < 0;

    private static string Require(string function, string? value) =>
        Canonical(value) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, RuleOf(value), $"{function}: value has the wrong shape");

    /// <summary>
    /// The rule a wrong value breaks, in the order of the TS reference: a symbol gives R2, then a letter or digit that is
    /// not ASCII gives R4, then the length gives R1. A value of 44 characters that fails the layout gives R4.
    /// </summary>
    private static string RuleOf(string? value)
    {
        if (Normalise.Bounded(value) is not { } t)
        {
            return "nfeKey.R1";
        }

        List<Rune> runes = t.EnumerateRunes().Where(r => r.Value != ' ').ToList();
        if (runes.Any(r => !Rune.IsLetter(r) && !Rune.IsNumber(r)))
        {
            return "nfeKey.R2";
        }

        if (runes.Any(r => !r.IsAscii))
        {
            return "nfeKey.R4";
        }

        return runes.Count == 44 ? "nfeKey.R4" : "nfeKey.R1";
    }
}
