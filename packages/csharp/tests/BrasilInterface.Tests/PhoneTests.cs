using Xunit;

namespace BrasilInterface.Tests;

/// <summary>Phone rules the spec cases do not reach: null values, each rule id on its error, and generated values.</summary>
public class PhoneTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Fact]
    public void IsValidIsFalseForNull() => Assert.False(Phone.IsValid(null));

    [Fact]
    public void IsValidAcceptsTheCanonicalRangesOnly()
    {
        Assert.True(Phone.IsValid("1133333333")); // fixed, 2-6 first digit
        Assert.True(Phone.IsValid("11999999999")); // mobile, 7-9 first digit
        Assert.True(Phone.IsValid("11799999999")); // mobile, 7 first digit
        Assert.False(Phone.IsValid("1173333333")); // fixed starting 7
        Assert.False(Phone.IsValid("11199999999")); // mobile starting 1
    }

    [Theory]
    [InlineData("+55 11 99999-9999", "phone.R2")]
    [InlineData("1133333", "phone.R1")]
    [InlineData("11 66666-6666", "phone.R4")]
    [InlineData("1199999999", "phone.R5")]
    public void FormatNamesTheRuleThatFailed(string value, string rule)
    {
        BrasilInterfaceException error = Thrown(() => Phone.Format(value));
        Assert.Equal(ErrorKind.InvalidInput, error.Kind);
        Assert.Equal("phone.format", error.Function);
        Assert.Equal(rule, error.Rule);
        Assert.StartsWith("phone.format: ", error.Message, StringComparison.Ordinal);
    }

    [Fact]
    public void FormatRejectsNullAsRuleR1()
    {
        BrasilInterfaceException error = Thrown(() => Phone.Format(null));
        Assert.Equal(ErrorKind.InvalidInput, error.Kind);
        Assert.Equal("phone.R1", error.Rule);
    }

    [Fact]
    public void FormatMasksFixedAndMobileNumbers()
    {
        Assert.Equal("11 3333-3333", Phone.Format("1133333333"));
        Assert.Equal("11 99999-9999", Phone.Format("11999999999"));
    }

    [Theory]
    [InlineData("+55")]
    [InlineData("+55   ")]
    [InlineData("")]
    [InlineData("   ")]
    public void RemoveInternationalDialingCodeRaisesR9WhenNothingIsLeft(string value)
    {
        BrasilInterfaceException error = Thrown(() => Phone.RemoveInternationalDialingCode(value));
        Assert.Equal(ErrorKind.InvalidInput, error.Kind);
        Assert.Equal("phone.removeInternationalDialingCode", error.Function);
        Assert.Equal("phone.R9", error.Rule);
    }

    [Fact]
    public void RemoveInternationalDialingCodeRaisesR9ForNullAndForTooLongValues()
    {
        Assert.Equal("phone.R9", Thrown(() => Phone.RemoveInternationalDialingCode(null)).Rule);
        Assert.Equal("phone.R9", Thrown(() => Phone.RemoveInternationalDialingCode(new string('1', 257))).Rule);
    }

    [Theory]
    [InlineData("+55 11 99999-9999", "11 99999-9999")]
    [InlineData("+5511999999999", "11999999999")]
    [InlineData("55 3333-3333", "55 3333-3333")] // 55 without + is the RS area code
    [InlineData("+1 (2)99999-9999", "+1 (2)99999-9999")] // + that is not +55 stays
    [InlineData("  +55  11 99999-9999  ", "11 99999-9999")]
    public void RemoveInternationalDialingCodeKeepsTheRest(string value, string expected) =>
        Assert.Equal(expected, Phone.RemoveInternationalDialingCode(value));

    [Fact]
    public void GenerateRejectsNullOptionsAsInvalidArgument()
    {
        BrasilInterfaceException error = Thrown(() => Phone.Generate(null));
        Assert.Equal(ErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("options", error.Field);
        Assert.Equal("phone.generate", error.Function);
    }

    [Fact]
    public void GenerateOnlyMakesNumbersThatPassIsValid()
    {
        for (int i = 0; i < 100; i++)
        {
            Assert.True(Phone.IsValid(Phone.Generate()));
            Assert.True(Phone.IsValid(Phone.Generate(new Phone.GenerateOptions { Formatted = true })));
        }
    }

    [Fact]
    public void GenerateWithoutOptionsIsTheDefaultOptions()
    {
        string plain = Phone.Generate();
        Assert.Equal(11, plain.Length);
        Assert.Equal('9', plain[2]);
        Assert.Equal(11, Phone.Generate(new Phone.GenerateOptions()).Length);
    }
}
