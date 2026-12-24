using System.Globalization;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

namespace BrasilInterface;

/// <summary>The word for 14 in <see cref="Currency.ConvertToWords(string?, Currency.ConvertToWordsOptions?)"/>.</summary>
public enum Fourteen
{
    /// <summary>The spelling "quatorze".</summary>
    Quatorze,
    /// <summary>The spelling "catorze".</summary>
    Catorze,
}

/// <summary>Brazilian money: the R$ form, and the amount in words (currency.R1 to R23).</summary>
public static class Currency
{
    private const int MaxDigits = 12; // R16: below one trillion
    private static readonly Regex Amount = new(@"\A0*(?<whole>[0-9]+)(?:\.(?<cents>[0-9]{1,2}))?\z", RegexOptions.CultureInvariant);
    private static readonly Regex Display = new(@"\A(?:R\$ )?(?<whole>[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+),(?<cents>[0-9]{2})\z", RegexOptions.CultureInvariant);
    private static readonly Regex Grouped = new(@"\A(?:R\$ )?[0-9.]+,[0-9]{2}\z", RegexOptions.CultureInvariant);
    private static readonly Regex LeadingZeros = new(@"\A0+(?=[0-9])", RegexOptions.CultureInvariant);

    private static readonly string[] Units =
        ["", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze", "treze",
            "quatorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove"];
    private static readonly string[] Tens = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"];
    private static readonly string[] Hundreds = ["", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos", "setecentos", "oitocentos", "novecentos"];

    /// <summary>Options of <see cref="ConvertToWords(string?, ConvertToWordsOptions?)"/>.</summary>
    public sealed record ConvertToWordsOptions
    {
        /// <summary>Which spelling of fourteen the words use.</summary>
        public Fourteen Fourteen { get; init; }
    }

    /// <summary>An amount: whole reais with no leading zeros, and two digits of centavos.</summary>
    private sealed record Parts(string Whole, string Cents);

    private static Parts AmountOf(string function, string? value)
    {
        Match match = Amount.Match(Normalise.Bounded(value) ?? "");
        if (!match.Success)
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidInput,
                function,
                "currency.R1",
                $"{function}: value is not an amount like 1234.5");
        }

        return new Parts(match.Groups["whole"].Value, match.Groups["cents"].Value.PadRight(2, '0'));
    }

    /// <summary>The canonical amount of the display form (R20 to R23): R$ 1.234,56 is 1234.56.</summary>
    public static string Parse(string? value)
    {
        const string fn = "currency.parse";
        if (Normalise.Bounded(value) is not { } s)
        {
            string rule = value is null ? "currency.R20" : "currency.R23";
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, fn, rule, $"{fn}: value is null or over 256 code points");
        }

        Match match = Display.Match(s);
        if (!match.Success)
        {
            string rule = "currency.R20";
            if (Grouped.IsMatch(s))
            {
                rule = "currency.R21";
            }

            if (s.Contains('-', StringComparison.Ordinal))
            {
                rule = "currency.R23";
            }

            throw new BrasilInterfaceException(ErrorKind.InvalidInput, fn, rule, $"{fn}: value is not an amount like R$ 1.234,56");
        }

        string whole = LeadingZeros.Replace(match.Groups["whole"].Value.Replace(".", "", StringComparison.Ordinal), "");
        return $"{whole}.{match.Groups["cents"].Value}";
    }

    /// <summary>1 to 999 in words, `fourteen` being the word for 14.</summary>
    private static string SmallWords(int n, Fourteen fourteen)
    {
        if (n == 100)
        {
            return "cem";
        }

        var words = new List<string>();
        if (n >= 100)
        {
            words.Add(Hundreds[n / 100]);
        }

        int rest = n % 100;
        if (rest == 14)
        {
            words.Add(fourteen == Fourteen.Catorze ? "catorze" : "quatorze");
        }
        else if (rest >= 20)
        {
            words.Add(Tens[rest / 10]);
            words.Add(Units[rest % 10]);
        }
        else
        {
            words.Add(Units[rest]);
        }

        return string.Join(" e ", words.Where(w => w.Length > 0));
    }

    /// <summary>A whole number of reais in words, from 1 (R9 to R13).</summary>
    private static string WholeWords(string whole, Fourteen fourteen)
    {
        string padded = whole.PadLeft(MaxDigits, '0');
        var words = new StringBuilder();
        for (int i = 0; i < 4; i++)
        {
            int end = 3 * i + 3;
            int n = int.Parse(padded.AsSpan(end - 3, 3), CultureInfo.InvariantCulture);
            if (n == 0)
            {
                continue;
            }

            bool isLast = padded[end..].All(c => c == '0');
            string joiner = isLast && (n < 100 || n % 100 == 0) ? " e " : " ";
            if (words.Length > 0)
            {
                words.Append(joiner);
            }

            words.Append(i switch
            {
                0 => n == 1 ? "um bilhão" : SmallWords(n, fourteen) + " bilhões",
                1 => n == 1 ? "um milhão" : SmallWords(n, fourteen) + " milhões",
                2 => n == 1 ? "mil" : SmallWords(n, fourteen) + " mil",
                _ => n == 1 ? "um" : SmallWords(n, fourteen),
            });
        }

        return padded.EndsWith("000000", StringComparison.Ordinal) ? $"{words} de" : words.ToString();
    }

    /// <summary>The amount as Brazilian money, with R$ and a comma before the cents.</summary>
    public static string Format(string? value)
    {
        Parts amount = AmountOf("currency.format", value);
        var sb = new StringBuilder();
        for (int i = 0; i < amount.Whole.Length; i++)
        {
            if (i > 0 && (amount.Whole.Length - i) % 3 == 0)
            {
                sb.Append('.');
            }

            sb.Append(amount.Whole[i]);
        }

        return $"R$ {sb},{amount.Cents}";
    }

    /// <summary>The amount written out in Portuguese words, with the default options.</summary>
    public static string ConvertToWords(string? value) => ConvertToWords(value, new ConvertToWordsOptions());

    /// <summary>The amount written out in Portuguese words.</summary>
    public static string ConvertToWords(string? value, ConvertToWordsOptions? options)
    {
        const string fn = "currency.convertToWords";
        options ??= new ConvertToWordsOptions();
        Parts amount = AmountOf(fn, value);
        if (amount.Whole.Length > MaxDigits)
        {
            throw new BrasilInterfaceException(ErrorKind.OutOfRange, fn, "currency.R16", $"{fn}: value is one trillion or more");
        }

        var parts = new List<string>();
        if (amount.Whole != "0")
        {
            parts.Add($"{WholeWords(amount.Whole, options.Fourteen)} {(amount.Whole == "1" ? "real" : "reais")}");
        }

        if (amount.Cents != "00")
        {
            parts.Add($"{SmallWords(int.Parse(amount.Cents, CultureInfo.InvariantCulture), options.Fourteen)} {(amount.Cents == "01" ? "centavo" : "centavos")}");
        }

        return parts.Count == 0 ? "zero reais" : string.Join(" e ", parts);
    }
}
