namespace BrasilInterface;

/// <summary>
/// The VIN (chassi): 17 characters, with a model year code in position 10 (vin.R1 to R4). Strict mode also checks the
/// position 9 check digit (vin.R6 to R8). Permissive, the default, does not (vin.R5, R9).
/// </summary>
public static class Vin
{
    private const string Alphabet = "ABCDEFGHJKLMNPRSTUVWXYZ0123456789";
    private const string Years = "ABCDEFGHJKLMNPRSTVWXY123456789";
    private const string Letters = "ABCDEFGHJKLMNPRSTUVWXYZ";
    private const string LetterValues = "12345678123457923456789"; // vin.R8, one value per letter in Letters
    private static readonly Shape ShapeOf = new(" ", true, Alphabet, [17], "vin.R1");
    private static readonly int[] Weights = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2];

    /// <summary>Options of <see cref="IsValid(string?, IsValidOptions?)"/>.</summary>
    public sealed record IsValidOptions
    {
        /// <summary>Strict also checks the position 9 check digit (vin.R6); permissive does not.</summary>
        public Mode Mode { get; init; } = Mode.Permissive;
    }

    /// <summary>True when the value is a valid VIN in permissive mode (vin.R1 to R5). Never throws for the value.</summary>
    public static bool IsValid(string? value) => IsValid(value, new IsValidOptions());

    /// <summary>True when the value is a valid VIN under the options. Raises invalid_argument for a mode that is not a Mode (C-OPT-2).</summary>
    public static bool IsValid(string? value, IsValidOptions? options)
    {
        Options.Require(options, "vin.isValid");
        if (!Enum.IsDefined(options.Mode))
        {
            throw BrasilInterfaceException.BadArgument("vin.isValid", "mode", "C-OPT-2", "mode must be Permissive or Strict");
        }

        return Normalise.Canonical(value, ShapeOf) is { } s
            && Years.AsSpan().Contains(s[9])
            && (options.Mode == Mode.Permissive || CheckDigitOk(s));
    }

    /// <summary>The position 9 check digit (vin.R6 to R8): the weighted sum mod 11, with 10 written as X.</summary>
    private static bool CheckDigitOk(string s)
    {
        int sum = 0;
        for (int i = 0; i < Weights.Length; i++)
        {
            sum += Transliterate(s[i]) * Weights[i];
        }

        int r = sum % 11;
        return s[8] == (r == 10 ? 'X' : Digits.Digit(r));
    }

    /// <summary>The value of a character (vin.R8): a digit is its own value, a letter its transliteration.</summary>
    private static int Transliterate(char c) =>
        char.IsAsciiDigit(c) ? Digits.Value(c) : Digits.Value(LetterValues[Letters.AsSpan().IndexOf(c)]);
}
