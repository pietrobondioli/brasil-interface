namespace BrasilInterface;

/// <summary>
/// The card number (PAN): 12 to 19 digits, the last one a Luhn check digit (creditCard.R1 to R7). Checks format and
/// digit only, not brand or issuer (DEC-117).
/// </summary>
public static class CreditCard
{
    private static readonly Shape ShapeOf = new(" ", false, Digits.Decimal, [12, 13, 14, 15, 16, 17, 18, 19], "creditCard.R1");

    /// <summary>True when the value has 12 to 19 digits after normalisation and passes the Luhn check (creditCard.R1 to R4). Never throws.</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && LuhnSum(s) % 10 == 0;

    /// <summary>The Luhn sum S (creditCard.R4): from the right, every second digit is doubled, and 9 is taken off a double above 9.</summary>
    private static int LuhnSum(string s)
    {
        int sum = 0;
        for (int i = 0; i < s.Length; i++)
        {
            int d = Digits.Value(s[^(i + 1)]);
            if (i % 2 == 1)
            {
                d *= 2;
                if (d > 9)
                {
                    d -= 9;
                }
            }

            sum += d;
        }

        return sum;
    }
}
