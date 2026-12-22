using System.Text;

namespace BrasilInterface;

/// <summary>Result of <see cref="NfseKey.GetInfo"/>: the fields of an NFS-e access key (nfseKey.R9, R10).</summary>
public sealed record NfseKeyInfo(
    string MunicipalityCode,
    string Environment,
    string FederalIdKind,
    string FederalId,
    string Number,
    string YearMonth,
    string Series,
    string RandomCode,
    string CheckDigit);

/// <summary>NFS-e access key: 50 characters with a federal identifier that is a CPF or a CNPJ (nfseKey.R1 to R8).</summary>
public static class NfseKey
{
    private static readonly Shape ShapeOf = new(" ", true, Digits.AlnumUpper, [50], "nfseKey.R1");

    /// <summary>True when the value has the shape, the federal identifier of R5 and the check digit of R8 right.</summary>
    public static bool IsValid(string? value) =>
        Canonical(value) is { } s && FederalIdOk(s) && s[49] == Digits.KeyCheckDigit(s[..49]);

    /// <summary>The 50-character canonical form (nfseKey.R11). The check digit is not checked.</summary>
    public static string Parse(string? value) => Require("nfseKey.parse", value);

    /// <summary>The fields of a valid key (nfseKey.R9, R10). Raises invalid_check_digit when R8 fails.</summary>
    public static NfseKeyInfo GetInfo(string? value)
    {
        string s = Require("nfseKey.getInfo", value);
        if (s[49] != Digits.KeyCheckDigit(s[..49]))
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidCheckDigit,
                "nfseKey.getInfo",
                "nfseKey.R8",
                "nfseKey.getInfo: check digit does not match");
        }

        return new NfseKeyInfo(
            s[..7],
            s[7..8],
            s[8..9],
            s[9..23],
            s[23..36],
            $"20{s[36..38]}-{s[38..40]}",
            s[40..45],
            s[45..49],
            s[49..]);
    }

    /// <summary>The canonical form when it has 50 characters and the R4 layout, else null. Never throws.</summary>
    private static string? Canonical(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && LayoutOk(s) ? s : null;

    /// <summary>Positions 1-9, 22-40 and 50 are digits (R4). Positions 10-21 and 41-49 may be letters, folded by the shape (R3).</summary>
    private static bool LayoutOk(string s) =>
        s.AsSpan(0, 9).IndexOfAnyExcept(Digits.DecimalChars) < 0
        && s.AsSpan(21, 19).IndexOfAnyExcept(Digits.DecimalChars) < 0
        && char.IsAsciiDigit(s[49]);

    /// <summary>
    /// The federal identifier (R5): position 9 is 1 (CPF), with 000 at 10-12 and digits at 13-23; or 2 (CNPJ), with nothing
    /// more. Any other position 9 is wrong.
    /// </summary>
    private static bool FederalIdOk(string s) => s[8] switch
    {
        '1' => s[9..12] == "000" && s.AsSpan(12, 11).IndexOfAnyExcept(Digits.DecimalChars) < 0,
        '2' => true,
        _ => false,
    };

    /// <summary>The shape (R1 to R4), then the federal identifier (R5). Throws invalid_input naming the rule that fails.</summary>
    private static string Require(string function, string? value)
    {
        string s = Canonical(value) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, RuleOf(value), $"{function}: value has the wrong shape");
        return FederalIdOk(s) ? s : throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, "nfseKey.R5", $"{function}: the federal identifier has the wrong shape");
    }

    /// <summary>
    /// The rule a wrong value breaks, in the order of the TS reference: a symbol gives R2, then a letter or digit that is
    /// not ASCII gives R4, then the length gives R1. A value of 50 characters that fails the layout gives R4.
    /// </summary>
    private static string RuleOf(string? value)
    {
        if (Normalise.Bounded(value) is not { } t)
        {
            return "nfseKey.R1";
        }

        List<Rune> runes = t.EnumerateRunes().Where(r => r.Value != ' ').ToList();
        if (runes.Any(r => !Rune.IsLetter(r) && !Rune.IsNumber(r)))
        {
            return "nfseKey.R2";
        }

        if (runes.Any(r => !r.IsAscii))
        {
            return "nfseKey.R4";
        }

        return runes.Count == 50 ? "nfseKey.R4" : "nfseKey.R1";
    }
}
