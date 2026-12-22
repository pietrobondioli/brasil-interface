using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;

namespace BrasilInterface;

/// <summary>Result of <see cref="Boleto.GetInfo(string?, Boleto.GetInfoOptions?)"/>.</summary>
public sealed record BoletoInfo(
    string Type,
    string? BankCode,
    string? Currency,
    string? DueDate,
    string? Amount,
    string FreeField,
    string? Segment,
    string? ValueType,
    string? Reference,
    string? CompanyId);

/// <summary>Boleto bancario and arrecadacao: barcode or payment line, check digits, and the fields (boleto.R1 to R22).</summary>
public static class Boleto
{
    /// <summary>Options of <see cref="GetInfo(string?, GetInfoOptions?)"/>.</summary>
    public sealed record GetInfoOptions
    {
        /// <summary>The reference date for the due date, as yyyy-MM-dd; the default reference date when null.</summary>
        public string? AsOf { get; init; }
    }

    /// <summary>A value of the right shape, as its 44-digit barcode, and whether its check digits match.</summary>
    private sealed record Reading(string Barcode, bool DigitsOk);

    // R1, R3, R8: a barcode or a bancario line, or an arrecadacao barcode or line (first digit 8, third 6 to 9).
    private static readonly Shape ShapeOf = new(".- ", false, Digits.Decimal, [44, 47, 48], "boleto.R1");
    private static readonly Shape BarcodeShape = new(".- ", false, Digits.Decimal, [44], "boleto.R15");
    private const int BankLine = 47;
    private const int SlipLine = 48;
    private static readonly int[][] BankFields = [[0, 10], [10, 21], [21, 32]]; // R6
    private static readonly int[] SlipBlocks = [0, 12, 24, 36];
    private static readonly long Base = IsoDate.DayOf(1997, 10, 7); // factor 0 (R13)
    private static readonly long Restart = IsoDate.DayOf(2025, 2, 22); // factor 1000 again (R19)
    private const long Cycle = 9000;

    /// <summary>Mod-10 digit, weights 2 and 1 from the right, products above 9 summed by their digits (R5, R9).</summary>
    private static int Mod10(string s)
    {
        int sum = 0;
        for (int i = 0; i < s.Length; i++)
        {
            int product = Digits.Value(s[s.Length - 1 - i]) * (i % 2 == 0 ? 2 : 1);
            sum += product > 9 ? product - 9 : product;
        }

        return (10 - sum % 10) % 10;
    }

    /// <summary>Weighted sum with weights 2 to 9 from the right, repeated (R4, R9).</summary>
    private static int CyclicSum(string s)
    {
        int sum = 0;
        for (int i = 0; i < s.Length; i++)
        {
            sum += Digits.Value(s[i]) * (2 + (s.Length - 1 - i) % 8);
        }

        return sum;
    }

    /// <summary>Every part ends in the digit that `check` gives for the rest of it.</summary>
    private static bool PartsOk(IEnumerable<string> parts, Func<string, int> check) =>
        parts.All(p => check(p[..^1]) == Digits.Value(p[^1]));

    /// <summary>The 44 digits of the barcode behind a line, or the barcode itself (R6, R10).</summary>
    private static string BarcodeOf(string s)
    {
        if (s.Length == SlipLine)
        {
            return string.Concat(SlipBlocks.Select(at => s.Substring(at, 11)));
        }

        if (s.Length == BankLine)
        {
            return s[..4] + s[32..] + s[4..9] + s[10..20] + s[21..31];
        }

        return s;
    }

    /// <summary>Whether the first digit and the length of a value fit the layouts of R1, R3 and R8.</summary>
    private static bool LayoutOk(string s) =>
        s[0] == '8'
            ? s.Length is 44 or SlipLine && "6789".Contains(s[2], StringComparison.Ordinal)
            : s.Length is 44 or BankLine;

    private static Reading? Read(string? value)
    {
        if (Normalise.Canonical(value, ShapeOf) is not { } s || !LayoutOk(s))
        {
            return null;
        }

        string barcode = BarcodeOf(s);
        bool bank = s[0] != '8';
        int dvAt = bank ? 4 : 3;
        string rest = barcode[..dvAt] + barcode[(dvAt + 1)..];
        int dv = Digits.Value(barcode[dvAt]);
        if (bank)
        {
            // R4: where mod 11 gives 0 for the other digits, a bancario DAC is 1.
            int dac = Digits.Mod11(CyclicSum(rest));
            if (dac == 0)
            {
                dac = 1;
            }

            string[] fields = s.Length == BankLine ? BankFields.Select(f => s[f[0]..f[1]]).ToArray() : [];
            return new Reading(barcode, dac == dv && PartsOk(fields, Mod10));
        }

        string[] blocks = s.Length == SlipLine ? SlipBlocks.Select(at => s.Substring(at, 12)).ToArray() : [];
        Func<string, int> check = "67".Contains(s[2], StringComparison.Ordinal) ? Mod10 : part => Digits.Mod11(CyclicSum(part));
        return new Reading(barcode, check(rest) == dv && PartsOk(blocks, check));
    }

    /// <summary>Digits of centavos as an amount with two decimal places (R16, R22).</summary>
    private static string AmountOf(string cents)
    {
        string whole = cents[..^2].TrimStart('0');
        return $"{(whole.Length == 0 ? "0" : whole)}.{cents[^2..]}";
    }

    private static BrasilInterfaceException Fail(ErrorKind kind, string rule, string message) =>
        new(kind, "boleto.getInfo", rule, $"boleto.getInfo: {message}");

    /// <summary>The due date of a factor (R13, R18 to R20): the one in the 9000 days that start at `from`.</summary>
    private static string? DueDate(long factor, long from)
    {
        if (factor == 0)
        {
            return null;
        }

        if (factor < 1000)
        {
            throw Fail(ErrorKind.InvalidInput, "boleto.R20", "the due-date factor is not 0000 or 1000 to 9999");
        }

        long first = from - Base;
        long day = from + (((factor - first) % Cycle) + Cycle) % Cycle;
        if (!IsoDate.InRange(day))
        {
            throw BrasilInterfaceException.BadArgument("boleto.getInfo", "asOf", "boleto.R19", "asOf puts the due date outside years 0001 to 9999");
        }

        return IsoDate.Of(day);
    }

    /// <summary>The first day of the window a due date is in: around asOf, or the last known cycle (R19).</summary>
    private static long WindowStart(string? asOf)
    {
        if (asOf is null)
        {
            return Restart;
        }

        return IsoDate.ParseDay(asOf) is { } day
            ? day - Cycle / 2 + 1
            : throw BrasilInterfaceException.BadArgument("boleto.getInfo", "asOf", "boleto.R23", "asOf is not an ISO date");
    }

    /// <summary>Fields of an arrecadacao barcode (R21, R22).</summary>
    private static BoletoInfo SlipInfo(string barcode)
    {
        string segment = barcode[1..2];
        string valueType = barcode[2..3];
        string value = barcode[4..15];
        bool isAmount = "68".Contains(valueType, StringComparison.Ordinal);
        int companyEnd = segment == "6" ? 23 : 19;
        return new BoletoInfo(
            "arrecadacao",
            null,
            null,
            null,
            isAmount ? AmountOf(value) : null,
            barcode[companyEnd..],
            segment,
            valueType,
            isAmount ? null : value,
            barcode[15..companyEnd]);
    }

    /// <summary>True when the value is a valid boleto: a barcode or digitable line with its check digits right.</summary>
    public static bool IsValid(string? value) => Read(value)?.DigitsOk == true;

    /// <summary>The barcode only, 44 digits; no check digit is checked (R15).</summary>
    public static string Parse(string? value) =>
        Normalise.Require("boleto.parse", Normalise.Canonical(value, BarcodeShape), BarcodeShape);

    /// <summary>The parts of a boleto, with the default options.</summary>
    public static BoletoInfo GetInfo(string? value) => GetInfo(value, new GetInfoOptions());

    /// <summary>The parts of a boleto, the due date read against the reference date of the options.</summary>
    public static BoletoInfo GetInfo(string? value, GetInfoOptions? options)
    {
        Options.Require(options, "boleto.getInfo");
        long from = WindowStart(options.AsOf);
        Reading reading = Read(value) ?? throw Fail(ErrorKind.InvalidInput, "boleto.R14", "value is not a barcode or a payment line");
        if (!reading.DigitsOk)
        {
            throw Fail(ErrorKind.InvalidCheckDigit, "boleto.R14", "check digits do not match");
        }

        string barcode = reading.Barcode;
        if (barcode[0] == '8')
        {
            return SlipInfo(barcode);
        }

        string bankCode = barcode[..3];
        if (bankCode == "988")
        {
            throw Fail(ErrorKind.Unsupported, "boleto.R17", "the fields of bank 988 are on hold");
        }

        return new BoletoInfo(
            "bancario",
            bankCode,
            barcode[3..4],
            DueDate(long.Parse(barcode[5..9], CultureInfo.InvariantCulture), from),
            AmountOf(barcode[9..19]),
            barcode[19..],
            null,
            null,
            null,
            null);
    }
}
