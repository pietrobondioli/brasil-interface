using Xunit;

namespace BrasilInterface.Tests;

/// <summary>cno: the shape, the check digit, and the kind, function and rule of each raise.</summary>
public class CnoTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("212345678916")]
    [InlineData("21.234.56789/16")]
    [InlineData("  21-234-56789 16  ")]
    public void IsValidAcceptsSeparatorsAndSpaces(string value) => Assert.True(Cno.IsValid(value));

    [Theory]
    [InlineData("212345678917")] // check digit wrong
    [InlineData("21234567891")] // 11 digits
    [InlineData("21234567891a")] // a letter
    [InlineData("21234567891\uFF16")] // a full-width digit
    [InlineData(null)]
    public void IsValidIsFalseForBadValues(string? value) => Assert.False(Cno.IsValid(value));

    [Fact]
    public void FormatMasksAndParseReturnsTheDigitsWithoutCheckingTheCheckDigit()
    {
        Assert.Equal("21.234.56789/16", Cno.Format("212345678916"));
        Assert.Equal("21.234.56789/17", Cno.Format("212345678917"));
        Assert.Equal("212345678916", Cno.Parse("21.234.56789/16"));
    }

    [Theory]
    [InlineData("21234567891", "cno.R1")] // 11 digits
    [InlineData("2123456789161", "cno.R1")] // 13 digits
    [InlineData("", "cno.R1")]
    [InlineData("21234567891a", "cno.R2")]
    [InlineData("21234567891\uFF16", "cno.R2")]
    public void FormatAndParseNameTheRuleTheValueBreaks(string value, string rule)
    {
        Assert.Equal(rule, Thrown(() => Cno.Format(value)).Rule);
        BrasilInterfaceException e = Thrown(() => Cno.Parse(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cno.parse", e.Function);
        Assert.Equal(rule, e.Rule);
    }

    [Fact]
    public void NullAndOverLongValuesAreInvalidInputWithTheLengthRule()
    {
        Assert.False(Cno.IsValid(null));
        Assert.Equal("cno.R1", Thrown(() => Cno.Format(null)).Rule);
        Assert.Equal("cno.R1", Thrown(() => Cno.Parse(new string('1', 300))).Rule);
    }
}
