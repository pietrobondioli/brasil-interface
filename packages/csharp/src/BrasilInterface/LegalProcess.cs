using System.Globalization;

namespace BrasilInterface;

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
        Normalise.Canonical(value, ShapeOf) is { } s && Mod97(s[..7] + s[9..] + s[7..9]) == 1;

    /// <summary>The number as NNNNNNN-DD.AAAA.J.TR.OOOO; checks the shape only, not the check digits (R8).</summary>
    public static string Format(string? value) =>
        Digits.Mask(MaskPattern, Normalise.Require("legalProcess.format", Normalise.Canonical(value, ShapeOf), ShapeOf));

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
