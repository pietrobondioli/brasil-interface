using System.Globalization;

namespace BrasilInterface;

/// <summary>Result of <see cref="LegalProcess.GetInfo"/>. Every field is text, leading zeros kept (R11).</summary>
public sealed record LegalProcessInfo(string Sequence, string CheckDigits, string Year, string Branch, string Court, string Unit);

/// <summary>CNJ unified process number: NNNNNNN-DD.AAAA.J.TR.OOOO, 20 digits with two mod-97 check digits (Res. CNJ 65/2008).</summary>
public static class LegalProcess
{
    private static readonly Shape ShapeOf = new("-. ", false, Digits.Decimal, [20], "legalProcess.R1");
    private const string MaskPattern = "ddddddd-dd.dddd.d.dd.dddd";

    /// <summary>Options of <see cref="Generate(GenerateOptions?)"/>.</summary>
    public sealed record GenerateOptions
    {
        /// <summary>Mask the generated number as NNNNNNN-DD.AAAA.J.TR.OOOO.</summary>
        public bool Formatted { get; init; }
    }

    /// <summary>True when the value is a process number whose mod-97 check is 1 (R4, R5).</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && Valid(s);

    /// <summary>The number as NNNNNNN-DD.AAAA.J.TR.OOOO; checks the shape only, not the check digits (R8).</summary>
    public static string Format(string? value) =>
        Digits.Mask(MaskPattern, Normalise.Require("legalProcess.format", Normalise.Canonical(value, ShapeOf), ShapeOf));

    /// <summary>The canonical 20 digits; checks the shape only, not the check digits (R10).</summary>
    public static string Parse(string? value) =>
        Normalise.Require("legalProcess.parse", Normalise.Canonical(value, ShapeOf), ShapeOf);

    /// <summary>
    /// The parts of a valid number (R11). Throws for an invalid value and never returns partial info: invalid_input for
    /// the wrong shape, invalid_check_digit when the mod-97 check fails (R12).
    /// </summary>
    public static LegalProcessInfo GetInfo(string? value)
    {
        string s = Normalise.Require("legalProcess.getInfo", Normalise.Canonical(value, ShapeOf), ShapeOf);
        if (!Valid(s))
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidCheckDigit,
                "legalProcess.getInfo",
                "legalProcess.R4",
                "legalProcess.getInfo: check digits do not match");
        }

        return new LegalProcessInfo(s[..7], s[7..9], s[9..13], s[13..14], s[14..16], s[16..20]);
    }

    /// <summary>Test data only: a generated process number can match a real case. Its check digits are right (R3, R4).</summary>
    public static string Generate() => Generate(new GenerateOptions());

    /// <summary>Test data only: a generated process number can match a real case. Its check digits are right (R3, R4).</summary>
    public static string Generate(GenerateOptions? options)
    {
        Options.Require(options, "legalProcess.generate");
        string b = Digits.RandomChars(18, Digits.Decimal, Digits.SystemRandom);
        string dd = (98 - Mod97(b + "00")).ToString("00", CultureInfo.InvariantCulture);
        string s = b[..7] + dd + b[7..];
        return options.Formatted ? Digits.Mask(MaskPattern, s) : s;
    }

    /// <summary>The check (R4): NNNNNNN AAAA J TR OOOO DD read as one number, mod 97 equals 1.</summary>
    private static bool Valid(string s) => Mod97(s[..7] + s[9..] + s[7..9]) == 1;

    /// <summary>The number read as one integer, mod 97, one digit at a time so it never leaves int range.</summary>
    private static int Mod97(string digits)
    {
        int r = 0;
        foreach (char c in digits)
        {
            r = (r * 10 + Digits.Value(c)) % 97;
        }

        return r;
    }
}
