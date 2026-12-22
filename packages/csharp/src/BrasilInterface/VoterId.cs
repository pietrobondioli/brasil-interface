using System.Globalization;

namespace BrasilInterface;

/// <summary>Result of <see cref="VoterId.GetInfo"/>: the two-letter UF, or "Exterior" for code 28.</summary>
public sealed record VoterIdInfo(string Uf);

/// <summary>Voter registration number (12 digits: sequence, UF code, two check digits).</summary>
public static class VoterId
{
    private static readonly Shape ShapeOf = new(" ", false, Digits.Decimal, [12], "voterId.R1");
    private static readonly int[] W1 = [2, 3, 4, 5, 6, 7, 8, 9];
    private static readonly int[] W2 = [7, 8, 9];
    /// <summary>Options of <see cref="IsValid(string?, IsValidOptions?)"/>.</summary>
    public sealed record IsValidOptions
    {
        /// <summary>Permissive also accepts the SP and MG check-digit exception; strict does not.</summary>
        public Mode Mode { get; init; } = Mode.Permissive;
    }


    private static int UfCode(string s) => ((s[8] - '0') * 10) + (s[9] - '0');

    private static bool IsSpOrMg(int uf) => uf is 1 or 2;

    /// <summary>The strict digit for a remainder (voterId.R7): remainder 10 gives 0; remainder 0 gives 1 for SP and MG.</summary>
    private static int Strict(int sum, int uf)
    {
        int r = sum % 11;
        if (r == 10)
        {
            return 0;
        }

        return r == 0 && IsSpOrMg(uf) ? 1 : r;
    }

    /// <summary>Permissive also accepts 0 for remainder 0 in SP and MG.</summary>
    private static bool Accepts(int sum, int uf, Mode mode, int digit) =>
        digit == Strict(sum, uf)
        || (mode == Mode.Permissive && sum % 11 == 0 && IsSpOrMg(uf) && digit == 0);

    /// <summary>UF code is in the UF table, 01-28 (voterId.R4).</summary>
    private static bool UfOk(string s)
    {
        int uf = UfCode(s);
        return uf >= 1 && uf <= Data.VoterIdUfCodes.Count;
    }

    /// <summary>DV1 and DV2 match in the mode (voterId.R5, R6). DV2 uses DV1 as written.</summary>
    private static bool CheckDigitsOk(string s, Mode mode)
    {
        int uf = UfCode(s);
        int sum1 = Digits.WeightedSum(s, W1);
        int sum2 = Digits.WeightedSum(s.Substring(8, 3), W2);
        return Accepts(sum1, uf, mode, Digits.Value(s[10]))
            && Accepts(sum2, uf, mode, Digits.Value(s[11]));
    }

    /// <summary>True when the value is a valid voter registration with its check digits right.</summary>
    public static bool IsValid(string? value) => IsValid(value, new IsValidOptions());

    /// <summary>True when the value is a valid voter registration under the options.</summary>
    public static bool IsValid(string? value, IsValidOptions? options)
    {
        Options.Require(options, "voterId.isValid");
        if (!Enum.IsDefined(options.Mode))
        {
            throw BrasilInterfaceException.BadArgument("voterId.isValid", "mode", "C-OPT-2", "mode must be Permissive or Strict");
        }

        return Normalise.Canonical(value, ShapeOf) is { } s && UfOk(s) && CheckDigitsOk(s, options.Mode);
    }

    /// <summary>The UF of issue of a valid voter ID (voterId.R10). Checks the value in permissive mode (R11).</summary>
    public static VoterIdInfo GetInfo(string? value)
    {
        string s = Normalise.Require("voterId.getInfo", Normalise.Canonical(value, ShapeOf), ShapeOf);
        if (!UfOk(s))
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidInput,
                "voterId.getInfo",
                "voterId.R4",
                "voterId.getInfo: UF code outside 01-28");
        }

        if (!CheckDigitsOk(s, Mode.Permissive))
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidCheckDigit,
                "voterId.getInfo",
                "voterId.R8",
                "voterId.getInfo: check digits do not match");
        }

        return new VoterIdInfo(Data.VoterIdUfCodes[s.Substring(8, 2)]);
    }

    /// <summary>The voter registration digits without the punctuation; raises invalid_argument for a value that is not one.</summary>
    public static string Parse(string? value) =>
        Normalise.Require("voterId.parse", Normalise.Canonical(value, ShapeOf), ShapeOf);

    /// <summary>Strict-valid, so valid in every mode. Test data only.</summary>
    public static string Generate()
    {
        int uf = 1 + Digits.SystemRandom(Data.VoterIdUfCodes.Count);
        string head = Digits.RandomChars(8, Digits.Decimal, Digits.SystemRandom) + uf.ToString("00", CultureInfo.InvariantCulture);
        string withDv1 = head + Digits.Digit(Strict(Digits.WeightedSum(head, W1), uf));
        return withDv1 + Digits.Digit(Strict(Digits.WeightedSum(withDv1.Substring(8, 3), W2), uf));
    }
}
