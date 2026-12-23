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

    /// <summary>Options of <see cref="Generate(GenerateOptions?)"/>.</summary>
    public sealed record GenerateOptions
    {
        /// <summary>Returns the digitable line, 47 digits masked, instead of the 44-digit barcode (R25).</summary>
        public bool Formatted { get; init; }
    }

    // A barcode (44 digits) or a payment line (47 or 48); a line is R15 where only a barcode is taken.
    private static readonly Shape ShapeOf = new(".- ", false, Digits.Decimal, [44, 47, 48], "boleto.R1", new Steps("boleto.R2", "boleto.R2", "boleto.R1"));
    private const int BankLine = 47;
    private const int SlipLine = 48;
    private static readonly int[][] BankFields = [[0, 10], [10, 21], [21, 32]]; // R6
    private static readonly int[] SlipBlocks = [0, 12, 24, 36];
    private static readonly int[] BarcodeBlocks = [0, 11, 22, 33]; // the 44-digit arrecadacao barcode
    private static readonly long Base = IsoDate.DayOf(1997, 10, 7); // factor 0 (R13)
    private static readonly long Restart = IsoDate.DayOf(2025, 2, 22); // factor 1000 again (R19)
    private const long Cycle = 9000;
    private const string BankFirst = "01234567"; // R26: a bancario barcode does not start with 8; no 9, so never bank 988 (R17)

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

    /// <summary>The DAC of a bancario barcode: 1 where mod 11 gives 0 (R4).</summary>
    private static int BankDac(string s)
    {
        int dac = Digits.Mod11(CyclicSum(s));
        return dac == 0 ? 1 : dac;
    }

    /// <summary>The check of the arrecadacao blocks: mod 10 for identifiers 6 and 7, mod 11 otherwise (R8, R10).</summary>
    private static Func<string, int> BlockCheck(string s) =>
        "67".Contains(s[2], StringComparison.Ordinal) ? Mod10 : part => Digits.Mod11(CyclicSum(part));

    /// <summary>Every part ends in the digit that `check` gives for the rest of it.</summary>
    private static bool PartsOk(IEnumerable<string> parts, Func<string, int> check) =>
        parts.All(p => check(p[..^1]) == Digits.Value(p[^1]));

    /// <summary>The 44 digits of the barcode behind a line, or the barcode itself (R6, R10).</summary>
    private static string LineBarcode(string s)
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

    /// <summary>The rule of the layout (R3, R8), or null: a line whose length does not fit its first digit, or an arrecadacao identifier outside 6 to 9.</summary>
    private static string? KindRule(string s)
    {
        bool slip = s[0] == '8';
        if (s.Length == (slip ? BankLine : SlipLine))
        {
            return "boleto.R3";
        }

        return slip && !"6789".Contains(s[2], StringComparison.Ordinal) ? "boleto.R8" : null;
    }

    /// <summary>The rule of the first check digit that is wrong (R4, R5 for a bancario; R9, R10 for an arrecadacao), or null.</summary>
    private static string? WrongDigitRule(string s)
    {
        string barcode = LineBarcode(s);
        bool bank = s[0] != '8';
        int dvAt = bank ? 4 : 3;
        string rest = barcode[..dvAt] + barcode[(dvAt + 1)..];
        int dv = Digits.Value(barcode[dvAt]);
        if (bank)
        {
            if (BankDac(rest) != dv)
            {
                return "boleto.R4";
            }

            string[] fields = s.Length == BankLine ? BankFields.Select(f => s[f[0]..f[1]]).ToArray() : [];
            return PartsOk(fields, Mod10) ? null : "boleto.R5";
        }

        Func<string, int> check = BlockCheck(s);
        if (check(rest) != dv)
        {
            return "boleto.R9";
        }

        string[] blocks = s.Length == SlipLine ? SlipBlocks.Select(at => s.Substring(at, 12)).ToArray() : [];
        return PartsOk(blocks, check) ? null : "boleto.R10";
    }

    /// <summary>The 44-digit barcode of a value, or invalid_input naming R15 for a payment line (R1 and R2 come first).</summary>
    private static string BarcodeOf(string function, string? value)
    {
        string s = Normalise.Require(function, value, ShapeOf);
        return s.Length == 44 ? s : throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, "boleto.R15", $"{function}: value is a payment line, not a barcode");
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
            : throw BrasilInterfaceException.BadArgument("boleto.getInfo", "asOf", "C-OPT-2", "asOf is not an ISO date");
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

    /// <summary>The digitable line of a 44-digit barcode (R24, R25). Checks the shape only, not the check digits.</summary>
    public static string Format(string? value)
    {
        string s = BarcodeOf("boleto.format", value);
        if (KindRule(s) is { } rule)
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, "boleto.format", rule, "boleto.format: the identifier of an arrecadacao barcode is not 6 to 9");
        }

        return LineOf(s);
    }

    /// <summary>A random bancario barcode of 44 digits. Test data only (R4, R26).</summary>
    public static string Generate() => Generate(new GenerateOptions());

    /// <summary>A random bancario barcode, or its digitable line when <c>Formatted</c> is set. Test data only (R4, R26).</summary>
    public static string Generate(GenerateOptions? options)
    {
        options ??= new GenerateOptions();
        string body = Digits.RandomChars(1, BankFirst, Digits.SystemRandom)
            + Digits.RandomChars(2, Digits.Decimal, Digits.SystemRandom)
            + "9"
            + Digits.RandomChars(1, "123456789", Digits.SystemRandom)
            + Digits.RandomChars(38, Digits.Decimal, Digits.SystemRandom);
        string s = body[..4] + BankDac(body) + body[4..];
        return options.Formatted ? LineOf(s) : s;
    }

    /// <summary>The digitable line of a canonical 44-digit barcode: four arrecadacao blocks with their check digits (R24), or the bancario layout (R25).</summary>
    private static string LineOf(string s)
    {
        if (s[0] == '8')
        {
            Func<string, int> check = BlockCheck(s);
            return string.Join(" ", BarcodeBlocks.Select(at => s.Substring(at, 11)).Select(block => $"{block}-{check(block)}"));
        }

        string a = s[..4] + s[19..24];
        string b = s[24..34];
        string c = s[34..44];
        return $"{Digits.Mask("ddddd.ddddd", a + Mod10(a))} {Digits.Mask("ddddd.dddddd", b + Mod10(b))} {Digits.Mask("ddddd.dddddd", c + Mod10(c))} {s[4]} {s[5..19]}";
    }

    /// <summary>True when the value is a valid boleto: a barcode or digitable line with its check digits right.</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && KindRule(s) is null && WrongDigitRule(s) is null;

    /// <summary>The barcode only, 44 digits; no check digit is checked (R15).</summary>
    public static string Parse(string? value) => BarcodeOf("boleto.parse", value);

    /// <summary>The parts of a boleto, with the default options.</summary>
    public static BoletoInfo GetInfo(string? value) => GetInfo(value, new GetInfoOptions());

    /// <summary>The parts of a boleto, the due date read against the reference date of the options.</summary>
    public static BoletoInfo GetInfo(string? value, GetInfoOptions? options)
    {
        options ??= new GetInfoOptions();
        long from = WindowStart(options.AsOf);
        string s = Normalise.Require("boleto.getInfo", value, ShapeOf);
        if (KindRule(s) is { } kind)
        {
            throw Fail(ErrorKind.InvalidInput, kind, "value is not a barcode or a payment line");
        }

        if (WrongDigitRule(s) is { } digit)
        {
            throw Fail(ErrorKind.InvalidCheckDigit, digit, "check digits do not match");
        }

        string barcode = LineBarcode(s);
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
