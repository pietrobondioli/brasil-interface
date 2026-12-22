using System.Buffers;
using System.Security.Cryptography;
using System.Text;

namespace BrasilInterface;

/// <summary>Digit helpers shared by every domain: weighted sums, mod-11, masks, random characters.</summary>
internal static class Digits
{
    internal const string Decimal = "0123456789";
    internal const string AlnumUpper = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    internal static readonly SearchValues<char> DecimalChars = SearchValues.Create(Decimal);

    /// <summary>Character value: its code minus 48, so 0-9 give 0-9 and A-Z give 17-42 (CNPJ R4).</summary>
    internal static int Value(char c) => c - '0';

    /// <summary>Sum of character values times weights, over the first weights.Length characters.</summary>
    internal static int WeightedSum(string s, int[] weights)
    {
        int sum = 0;
        for (int i = 0; i < weights.Length; i++)
        {
            sum += Value(s[i]) * weights[i];
        }

        return sum;
    }

    /// <summary>Mod-11 check digit (CPF R3, CNPJ R5, PIS R4): 0 for remainder 0 or 1, else 11 minus it.</summary>
    internal static int Mod11(int sum)
    {
        int r = sum % 11;
        return r < 2 ? 0 : 11 - r;
    }

    /// <summary>Weights 2 to 9 cycling from the right, as NF-e and NFS-e keys use (R5, R8): the last character gets 2.</summary>
    internal static int[] WeightsFromRight(int n)
    {
        var weights = new int[n];
        for (int i = 0; i < n; i++)
        {
            weights[i] = (n - 1 - i) % 8 + 2;
        }

        return weights;
    }

    /// <summary>The check digit of a key body (NF-e R5, NFS-e R8): mod 11 of the weighted sum, as a digit.</summary>
    internal static char KeyCheckDigit(string body) => Digit(Mod11(WeightedSum(body, WeightsFromRight(body.Length))));

    internal static bool AllSame(string s) => s.AsSpan().IndexOfAnyExcept(s[0]) < 0;

    internal static char Digit(int value) => (char)('0' + value);

    /// <summary>The system random source, uniform with no modulo bias. Generators take one, so tests can inject theirs.</summary>
    internal static readonly Func<int, int> SystemRandom = RandomNumberGenerator.GetInt32;

    /// <summary>Random characters from the alphabet, one <paramref name="random"/> draw per character.</summary>
    internal static string RandomChars(int n, string alphabet, Func<int, int> random)
    {
        var chars = new char[n];
        for (int i = 0; i < n; i++)
        {
            chars[i] = alphabet[random(alphabet.Length)];
        }

        return new string(chars);
    }

    /// <summary>Writes chars into pattern: each `d` takes the next character, other pattern characters stay.</summary>
    internal static string Mask(string pattern, string chars)
    {
        var sb = new StringBuilder(pattern.Length);
        int next = 0;
        foreach (char c in pattern)
        {
            sb.Append(c == 'd' ? chars[next++] : c);
        }

        return sb.ToString();
    }
}
