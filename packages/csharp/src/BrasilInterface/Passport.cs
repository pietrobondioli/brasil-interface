using System.Text;

namespace BrasilInterface;

/// <summary>The Brazilian passport number: two letters, then six digits, no check digit (passport.R1 to R7).</summary>
public static class Passport
{
    private const string Letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    private static readonly Shape ShapeOf = new(" ", true, Digits.AlnumUpper, [8], "passport.R1");

    /// <summary>True when the value is two letters and six digits after normalisation (passport.R1, R2, R6). Never throws for the value.</summary>
    public static bool IsValid(string? value) => Canonical(value) is not null;

    /// <summary>The canonical 8-character form: upper case, no spaces (passport.R5). Raises invalid_input for a bad value.</summary>
    public static string Format(string? value) => Require("passport.format", value);

    /// <summary>The canonical 8-character form, as <see cref="Format"/> (passport.R5). Raises invalid_input for a bad value.</summary>
    public static string Parse(string? value) => Require("passport.parse", value);

    /// <summary>Test data only: two random letters and six random digits, which always pass <see cref="IsValid"/> (passport.R7).</summary>
    public static string Generate() =>
        Digits.RandomChars(2, Letters, Digits.SystemRandom) + Digits.RandomChars(6, Digits.Decimal, Digits.SystemRandom);

    /// <summary>The canonical form when the value has two ASCII letters and then six digits, else null.</summary>
    private static string? Canonical(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && s[..2].All(char.IsAsciiLetter) && s[2..].All(char.IsAsciiDigit) ? s : null;

    private static string Require(string function, string? value) =>
        Canonical(value) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, RuleOf(value), $"{function}: value has the wrong shape");

    /// <summary>R1 when the length is not 8 code points or the last six are not ASCII digits, else R2 (the two letters). R1 is checked first.</summary>
    private static string RuleOf(string? value)
    {
        if (Normalise.Bounded(value) is not { } t)
        {
            return ShapeOf.Rule;
        }

        Rune[] runes = t.Replace(" ", string.Empty, StringComparison.Ordinal).EnumerateRunes().ToArray();
        bool digits = runes.Length == 8 && runes[2..].All(r => r.Value is >= '0' and <= '9');
        return digits ? "passport.R2" : ShapeOf.Rule;
    }
}
