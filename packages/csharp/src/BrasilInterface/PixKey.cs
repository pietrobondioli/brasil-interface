using System.Text.RegularExpressions;

namespace BrasilInterface;

/// <summary>Result of <see cref="PixKey.GetInfo(string?)"/>: phone, email, cpf, cnpj or random.</summary>
public sealed record PixKeyInfo(string Type);

/// <summary>Pix keys: phone, e-mail, CPF, CNPJ and random key formats (pixKey.R1 to R9). Checks the format only, not the DICT registration. A CPF or CNPJ key has its check digits checked here (DEC-303).</summary>
public static class PixKey
{
    private const int EmailMax = 77; // pixKey.R3
    // pixKey.R2: the DDD must be one of the 67 codes of the table (strict mode, DEC-65).
    private static readonly HashSet<string> Ddds = new(PixKeyAreaCodesData.Rows.Split('\n', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries));
    private static readonly Regex PhoneKey = new(@"^\+55[1-9]{2}9[0-9]{8}\z", RegexOptions.CultureInvariant);
    // DEC-304: printable ASCII with no space; the "@" is checked by R9 on its own.
    private static readonly Regex EmailKey = new(@"^[!-~]+\z", RegexOptions.CultureInvariant);
    private static readonly Regex CpfKey = new(@"^[0-9]{11}\z", RegexOptions.CultureInvariant);
    private static readonly Regex CnpjKey = new(@"^[0-9A-Z]{14}\z", RegexOptions.CultureInvariant);
    private static readonly Regex RandomKey = new(@"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\z", RegexOptions.CultureInvariant);
    private static readonly int[] CpfDv1 = [10, 9, 8, 7, 6, 5, 4, 3, 2];
    private static readonly int[] CpfDv2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2];
    private static readonly int[] CnpjDv1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    private static readonly int[] CnpjDv2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

    /// <summary>Whether the value is a Pix key of one of the five types. Never throws for a bad value.</summary>
    public static bool IsValid(string? value) => Reading(value).Type is not null;

    /// <summary>The type of a key that is valid by format. Throws for any other value, with the rule it fails.</summary>
    public static PixKeyInfo GetInfo(string? value)
    {
        (string? type, string rule) = Reading(value);
        if (type is null)
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, "pixKey.getInfo", rule, "pixKey.getInfo: the value is not a Pix key");
        }

        return new PixKeyInfo(type);
    }

    /// <summary>The type of a value that passes its format, or no type and the rule it fails (R1 to R6, R9).</summary>
    private static (string? Type, string Rule) Reading(string? value)
    {
        string? s = Normalise.Bounded(value);
        if (s is null)
        {
            return (null, "pixKey.R1");
        }

        if (s.StartsWith('+'))
        {
            return PhoneKey.IsMatch(s) && Ddds.Contains(s.Substring(3, 2)) ? ("phone", "") : (null, "pixKey.R2");
        }

        if (s.Contains('@', StringComparison.Ordinal))
        {
            return EmailReading(s);
        }

        return s.EnumerateRunes().Count() switch
        {
            11 => CpfOk(s) ? ("cpf", "") : (null, "pixKey.R4"),
            14 => CnpjOk(s) ? ("cnpj", "") : (null, "pixKey.R5"),
            36 => RandomKey.IsMatch(s) ? ("random", "") : (null, "pixKey.R6"),
            _ => (null, "pixKey.R1"),
        };
    }

    /// <summary>A key with exactly one "@", both sides not empty (R9), printable and at most 77 characters (R3).</summary>
    private static (string? Type, string Rule) EmailReading(string s)
    {
        string[] parts = s.Split('@');
        if (parts.Length != 2 || parts.Any(part => part.Length == 0))
        {
            return (null, "pixKey.R9");
        }

        return EmailKey.IsMatch(s) && s.Length <= EmailMax ? ("email", "") : (null, "pixKey.R3");
    }

    /// <summary>Eleven digits, not all the same, with the two check digits of a CPF (R4). DEC-303.</summary>
    private static bool CpfOk(string s) =>
        CpfKey.IsMatch(s) && !Digits.AllSame(s) && CheckDigitOk(s, 9, CpfDv1) && CheckDigitOk(s, 10, CpfDv2);

    /// <summary>Fourteen characters 0-9 and A-Z, with the two check digits of a CNPJ (R5). DEC-303.</summary>
    private static bool CnpjOk(string s) =>
        CnpjKey.IsMatch(s) && CheckDigitOk(s, 12, CnpjDv1) && CheckDigitOk(s, 13, CnpjDv2);

    /// <summary>Whether the character at <paramref name="at"/> is the mod-11 check of the weighted characters before it.</summary>
    private static bool CheckDigitOk(string s, int at, int[] weights) =>
        Digits.Mod11(Digits.WeightedSum(s, weights)) == Digits.Value(s[at]);
}
