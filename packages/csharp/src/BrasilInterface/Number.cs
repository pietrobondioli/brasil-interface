using System.Collections.Generic;
using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;

namespace BrasilInterface;

/// <summary>The gender of the words in <see cref="Number.ConvertToWords(string?, Number.ConvertToWordsOptions?)"/>.</summary>
public enum Gender
{
    /// <summary>The masculine words, "um" and "dois" (the default).</summary>
    Masculine,
    /// <summary>The feminine words, "uma" and "duas", in the units and the mil class.</summary>
    Feminine,
}

/// <summary>Whole numbers in Brazilian Portuguese words (number.R1 to R11).</summary>
public static class Number
{
    private const int MaxDigits = 12; // number.R10: below 10^12
    private static readonly Regex WholeNumber = new(@"\A[0-9]+\z", RegexOptions.CultureInvariant);
    private static readonly Regex LeadingZeros = new(@"\A0+(?=[0-9])", RegexOptions.CultureInvariant);

    private static readonly string[] Units =
        ["", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze", "treze",
            "", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove"];
    private static readonly string[] Tens = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"];
    private static readonly string[] Hundreds = ["", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos", "setecentos", "oitocentos", "novecentos"];
    private static readonly string[] HundredsFeminine = ["", "cento", "duzentas", "trezentas", "quatrocentas", "quinhentas", "seiscentas", "setecentas", "oitocentas", "novecentas"];

    // The classes from the largest: each power of ten and its scale words (number.R4, R7).
    private static readonly long[] Powers = [1_000_000_000L, 1_000_000L, 1_000L, 1L];
    private static readonly string[] One = ["um bilhão", "um milhão", "mil", ""];
    private static readonly string[] Many = [" bilhões", " milhões", " mil", ""];

    /// <summary>Options of <see cref="ConvertToWords(string?, ConvertToWordsOptions?)"/>.</summary>
    public sealed record ConvertToWordsOptions
    {
        /// <summary>Which gender the words use (number.R8).</summary>
        public Gender Gender { get; init; }

        /// <summary>Which spelling of fourteen the words use (number.R9).</summary>
        public Fourteen Fourteen { get; init; }
    }

    /// <summary>The whole number in words, with the default options.</summary>
    public static string ConvertToWords(string? value) => ConvertToWords(value, new ConvertToWordsOptions());

    /// <summary>The whole number in words, in lower case: 1205 is "mil duzentos e cinco".</summary>
    public static string ConvertToWords(string? value, ConvertToWordsOptions? options)
    {
        const string fn = "number.convertToWords";
        options ??= new ConvertToWordsOptions();
        if (Normalise.Bounded(value) is not { } trimmed)
        {
            string rule = value is null ? "number.R1" : "number.R2";
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, fn, rule, $"{fn}: value is null or over 256 code points");
        }

        if (!WholeNumber.IsMatch(trimmed))
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, fn, "number.R1", $"{fn}: value is not digits");
        }

        string digits = LeadingZeros.Replace(trimmed, "");
        if (digits.Length > MaxDigits)
        {
            throw new BrasilInterfaceException(ErrorKind.OutOfRange, fn, "number.R10", $"{fn}: value is ten to the twelfth or more");
        }

        if (digits == "0")
        {
            return "zero";
        }

        bool feminine = options.Gender == Gender.Feminine;
        string fourteen = options.Fourteen == Fourteen.Catorze ? "catorze" : "quatorze";
        return WordsOf(long.Parse(digits, CultureInfo.InvariantCulture), feminine, fourteen);
    }

    /// <summary>The words of a whole number from 1 to 10^12 - 1, with the joins of number.R6.</summary>
    private static string WordsOf(long n, bool feminine, string fourteen)
    {
        var values = new List<int>();
        var texts = new List<string>();
        for (int i = 0; i < Powers.Length; i++)
        {
            int value = (int)(n / Powers[i] % 1000);
            if (value > 0)
            {
                values.Add(value);
                texts.Add(value == 1 && One[i].Length > 0 ? One[i] : ClassWords(value, feminine && i >= 2, fourteen) + Many[i]);
            }
        }

        var words = new StringBuilder(texts[0]);
        for (int k = 1; k < texts.Count; k++)
        {
            bool last = k == texts.Count - 1;
            words.Append(last && (values[k] < 100 || values[k] % 100 == 0) ? " e " : " ").Append(texts[k]);
        }

        return words.ToString();
    }

    /// <summary>A class of value 1 to 999 in words (number.R5).</summary>
    private static string ClassWords(int value, bool feminine, string fourteen)
    {
        if (value == 100)
        {
            return "cem";
        }

        var parts = new List<string>();
        int hundreds = value / 100;
        int rest = value % 100;
        if (hundreds > 0)
        {
            parts.Add((feminine ? HundredsFeminine : Hundreds)[hundreds]);
        }

        if (rest >= 20)
        {
            parts.Add(Tens[rest / 10]);
            if (rest % 10 > 0)
            {
                parts.Add(UnitWord(rest % 10, feminine, fourteen));
            }
        }
        else if (rest > 0)
        {
            parts.Add(UnitWord(rest, feminine, fourteen));
        }

        return string.Join(" e ", parts);
    }

    /// <summary>One word for 1 to 19, with fourteen the word for 14 (number.R5, R8, R9).</summary>
    private static string UnitWord(int n, bool feminine, string fourteen) => n switch
    {
        14 => fourteen,
        1 when feminine => "uma",
        2 when feminine => "duas",
        _ => Units[n],
    };
}
