namespace BrasilInterface;

/// <summary>Result of <see cref="Iban.GetInfo"/>.</summary>
public sealed record IbanInfo(string Ispb, string Branch, string Account, string AccountType, string Holder);

/// <summary>The Brazilian IBAN: BR, 25 digits, the account type and the holder, 29 characters (iban.R1 to iban.R7).</summary>
public static class Iban
{
    private static readonly Shape ShapeOf = new(" ", true, Digits.AlnumUpper, [29], "iban.R1");
    private const string MaskPattern = "dddd dddd dddd dddd dddd dddd dddd d";

    /// <summary>True when the value is a Brazilian IBAN with the right check pair and mod-97 check (iban.R1, R3, R4).</summary>
    public static bool IsValid(string? value) => Canonical(value) is { } s && CheckOk(s);

    /// <summary>The canonical form in groups of four, separated by a space.</summary>
    public static string Format(string? value) => Digits.Mask(MaskPattern, Require("iban.format", value));

    /// <summary>The 29-character canonical form. No check digits.</summary>
    public static string Parse(string? value) => Require("iban.parse", value);

    /// <summary>The ISPB, branch, account, account type and holder of a valid IBAN.</summary>
    public static IbanInfo GetInfo(string? value)
    {
        string s = Require("iban.getInfo", value);
        if (!CheckOk(s))
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidCheckDigit,
                "iban.getInfo",
                PairInRange(s) ? "iban.R4" : "iban.R3",
                "iban.getInfo: wrong check digits");
        }

        return new IbanInfo(s[4..12], s[12..17], s[17..27], s[27..28], s[28..]);
    }

    /// <summary>The canonical IBAN: BR, then 25 digits, then two characters (the alphabet and length are checked by the shape).</summary>
    private static string? Canonical(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && s.StartsWith("BR", StringComparison.Ordinal) && s.AsSpan(2, 25).IndexOfAnyExcept(Digits.DecimalChars) < 0
            ? s
            : null;

    private static string Require(string function, string? value) =>
        Canonical(value) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, RuleOf(value), $"{function}: value has the wrong shape");

    /// <summary>
    /// The rule a wrong value breaks, part by part: a length other than 29 is R1; then BR is R2, positions 3-4 digits R3,
    /// 5-12 R5, 13-17 R6, 18-27 R7, position 28 R8 and position 29 R9 (each a letter or digit).
    /// </summary>
    private static string RuleOf(string? value)
    {
        if (Normalise.Bounded(value) is not { } trimmed || Normalise.Folded(trimmed, ShapeOf) is var s && Normalise.CodePoints(s) != 29)
        {
            return "iban.R1";
        }

        if (!s.StartsWith("BR", StringComparison.Ordinal))
        {
            return "iban.R2";
        }

        if (!DigitsAt(s, 2, 2))
        {
            return "iban.R3";
        }

        if (!DigitsAt(s, 4, 8))
        {
            return "iban.R5";
        }

        if (!DigitsAt(s, 12, 5))
        {
            return "iban.R6";
        }

        if (!DigitsAt(s, 17, 10))
        {
            return "iban.R7";
        }

        return char.IsAsciiLetterOrDigit(s[27]) ? "iban.R9" : "iban.R8";
    }

    private static bool DigitsAt(string s, int start, int count) => s.AsSpan(start, count).IndexOfAnyExcept(Digits.DecimalChars) < 0;

    private static bool PairInRange(string s)
    {
        int pair = Digits.Value(s[2]) * 10 + Digits.Value(s[3]);
        return pair is >= 2 and <= 98;
    }

    private static bool CheckOk(string s) => PairInRange(s) && Mod97(s) == 1;

    /// <summary>The number mod 97 of the IBAN moved to the end, each letter as A=10 to Z=35 (R4). Digit by digit, so no overflow.</summary>
    private static int Mod97(string s)
    {
        string rotated = s[4..] + "BR" + s[2..4];
        int r = 0;
        foreach (char c in rotated)
        {
            string digits = char.IsAsciiLetter(c) ? (c - 55).ToString(System.Globalization.CultureInfo.InvariantCulture) : c.ToString();
            foreach (char d in digits)
            {
                r = (r * 10 + Digits.Value(d)) % 97;
            }
        }

        return r;
    }
}
