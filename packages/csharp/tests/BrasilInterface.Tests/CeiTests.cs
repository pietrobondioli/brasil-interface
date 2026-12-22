using Xunit;

namespace BrasilInterface.Tests;

/// <summary>cei: the shape, the check digit, and the kind, function and rule of each raise.</summary>
public class CeiTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("212345678916")]
    [InlineData("21.234.56789/16")]
    [InlineData("  21 234 56789 16  ")]
    public void IsValidAcceptsSeparatorsAndSpaces(string value) => Assert.True(Cei.IsValid(value));

    [Theory]
    [InlineData("212345678917")] // check digit wrong
    [InlineData("21234567891")] // 11 digits
    [InlineData("21234567891a")] // a letter
    [InlineData("21234567891\uFF16")] // a full-width digit
    [InlineData(null)]
    public void IsValidIsFalseForBadValues(string? value) => Assert.False(Cei.IsValid(value));

    [Fact]
    public void FormatMasksAndParseReturnsTheDigitsWithoutCheckingTheCheckDigit()
    {
        Assert.Equal("21.234.56789/16", Cei.Format("212345678916"));
        Assert.Equal("21.234.56789/17", Cei.Format("212345678917"));
        Assert.Equal("212345678916", Cei.Parse("21.234.56789/16"));
    }

    [Theory]
    [InlineData("21234567891", "cei.R1")] // 11 digits
    [InlineData("2123456789161", "cei.R1")] // 13 digits
    [InlineData("", "cei.R1")]
    [InlineData("21234567891a", "cei.R2")]
    [InlineData("21234567891\uFF16", "cei.R2")]
    public void FormatAndParseNameTheRuleTheValueBreaks(string value, string rule)
    {
        Assert.Equal(rule, Thrown(() => Cei.Format(value)).Rule);
        BrasilInterfaceException e = Thrown(() => Cei.Parse(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cei.parse", e.Function);
        Assert.Equal(rule, e.Rule);
    }

    [Fact]
    public void NullAndOverLongValuesAreInvalidInputWithTheLengthRule()
    {
        Assert.False(Cei.IsValid(null));
        Assert.Equal("cei.R1", Thrown(() => Cei.Format(null)).Rule);
        Assert.Equal("cei.R1", Thrown(() => Cei.Parse(new string('1', 300))).Rule);
    }
}
