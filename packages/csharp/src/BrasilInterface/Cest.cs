using System.Text;

namespace BrasilInterface;

/// <summary>CEST codes: seven digits, shown as SS.III.SS (cest.R1 to R3). The segment list and the items are not checked.</summary>
public static class Cest
{
    private static readonly Shape ShapeOf = new(". ", false, Digits.Decimal, [7], "cest.R1");

    /// <summary>The code as SS.III.SS (cest.R7). Raises invalid_input for a value of the wrong shape.</summary>
    public static string Format(string? value) => Digits.Mask("dd.ddd.dd", Require("cest.format", value));

    /// <summary>The 7-digit canonical form (cest.R8). Raises invalid_input for a value of the wrong shape.</summary>
    public static string Parse(string? value) => Require("cest.parse", value);

    private static string Require(string function, string? value) =>
        Normalise.Canonical(value, ShapeOf) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, RuleOf(value), $"{function}: value has the wrong shape");

    /// <summary>The rule a wrong value breaks: a symbol gives R3, a letter, a wrong length or a missing value gives R1.</summary>
    private static string RuleOf(string? value) =>
        Normalise.Bounded(value) is { } t
        && t.EnumerateRunes().Any(r => r.Value is not ('.' or ' ') && !Rune.IsLetter(r) && !Rune.IsNumber(r))
            ? "cest.R3"
            : "cest.R1";
}
