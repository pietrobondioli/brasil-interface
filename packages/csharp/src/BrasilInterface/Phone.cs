namespace BrasilInterface;

/// <summary>Brazilian phone number under the Anatel plan: a DDD and a fixed (8 digits) or mobile (9 digits) subscriber.</summary>
public static class Phone
{
    private static readonly Shape ShapeOf = new("()- ", false, Digits.Decimal, [10, 11], "phone.R1");
    private static readonly string[] Ddds = [.. Data.PhoneAreaCodes.Keys];
    private const string FixedMask = "dd dddd-dddd";
    private const string MobileMask = "dd ddddd-dddd";

    /// <summary>Options of <see cref="Generate(GenerateOptions?)"/>.</summary>
    public sealed record GenerateOptions
    {
        /// <summary>Mask the generated number as DD 9NNNN-NNNN.</summary>
        public bool Formatted { get; init; }
    }

    /// <summary>True when the value is a phone number: a DDD from the table and a subscriber of the right shape (R1-R6).</summary>
    public static bool IsValid(string? value) => ValidDigits(value) is not null;

    /// <summary>True when the value is a valid fixed number: IsValid with 10 digits (R13).</summary>
    public static bool IsValidLandline(string? value) => ValidDigits(value) is { Length: 10 };

    /// <summary>True when the value is a valid mobile number: IsValid with 11 digits (R14).</summary>
    public static bool IsValidMobile(string? value) => ValidDigits(value) is { Length: 11 };

    /// <summary>True when the value is a CNG service number: 10 digits after trim and separators, series 300, 303, 500, 800 or 900 (R15). No DDD check (R16).</summary>
    public static bool IsValidService(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { Length: 10 } s && s[..3] is "300" or "303" or "500" or "800" or "900";

    /// <summary>The number as DD NNNN-NNNN (fixed) or DD NNNNN-NNNN (mobile); checks the shape and the subscriber, not the DDD (R10).</summary>
    public static string Format(string? value)
    {
        string s = ShapeOk("phone.format", value);
        return Digits.Mask(s.Length == 10 ? FixedMask : MobileMask, s);
    }

    /// <summary>The canonical form (digits only, DDD and subscriber) of a value that passes the shape and subscriber checks of Format, without the DDD check (R11).</summary>
    public static string Parse(string? value) => ShapeOk("phone.parse", value);

    /// <summary>Removes a leading +55 and the blanks after it (R9). Any other value comes back trimmed and unchanged.</summary>
    public static string RemoveInternationalDialingCode(string? value)
    {
        string? t = Normalise.Bounded(value);
        if (t is null or "")
        {
            throw Nine("phone.removeInternationalDialingCode", "value is empty, not a string, or over 256 code points");
        }

        if (!t.StartsWith("+55", StringComparison.Ordinal))
        {
            return t;
        }

        string rest = Normalise.Trim(t[3..]);
        return rest.Length == 0 ? throw Nine("phone.removeInternationalDialingCode", "nothing after +55") : rest;
    }

    /// <summary>Test data only: a generated phone number can belong to a real person.</summary>
    public static string Generate() => Generate(new GenerateOptions());

    /// <summary>Test data only: a generated phone number can belong to a real person. A random DDD, then a mobile subscriber starting with 9.</summary>
    public static string Generate(GenerateOptions? options)
    {
        Options.Require(options, "phone.generate");
        string s = Ddds[Digits.SystemRandom(Ddds.Length)] + "9" + Digits.RandomChars(8, Digits.Decimal, Digits.SystemRandom);
        return options.Formatted ? Digits.Mask(MobileMask, s) : s;
    }

    /// <summary>The subscriber rule of the canonical form: 9 digits starting 7-9 (R4), or 8 digits starting 2-6 (R5).</summary>
    private static bool SubscriberOk(string s) =>
        s.Length == 11 ? s[2] is '7' or '8' or '9' : s[2] is >= '2' and <= '6';

    /// <summary>The canonical form of a valid number (a DDD from the table and a subscriber of the right shape), or null.</summary>
    private static string? ValidDigits(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && Data.PhoneAreaCodes.ContainsKey(s[..2]) && SubscriberOk(s) ? s : null;

    /// <summary>The canonical form of a value that passes the shape and the subscriber rule (R4, R5). Throws invalid_input otherwise.</summary>
    private static string ShapeOk(string function, string? value)
    {
        string s = Shaped(function, value);
        if (!SubscriberOk(s))
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidInput,
                function,
                s.Length == 11 ? "phone.R4" : "phone.R5",
                $"{function}: subscriber shape is wrong");
        }

        return s;
    }

    /// <summary>The canonical form, or invalid_input naming R2 for a plus sign and R1 for any other shape error.</summary>
    private static string Shaped(string function, string? value) =>
        Normalise.Canonical(value, ShapeOf) ?? throw new BrasilInterfaceException(
            ErrorKind.InvalidInput,
            function,
            Normalise.Bounded(value)?.Contains('+', StringComparison.Ordinal) == true ? "phone.R2" : "phone.R1",
            $"{function}: value has the wrong shape");

    private static BrasilInterfaceException Nine(string function, string reason) =>
        new(ErrorKind.InvalidInput, function, "phone.R9", $"{function}: {reason}");
}
