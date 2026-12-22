using Xunit;

namespace BrasilInterface.Tests;

/// <summary>caepf: the shape, both check digits, and the kind, function and rule of each raise.</summary>
public class CaepfTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("12345678900100")]
    [InlineData("123.456.789/001-00")]
    [InlineData("  12 345 678 900 100  ")]
    public void IsValidAcceptsSeparatorsAndSpaces(string value) => Assert.True(Caepf.IsValid(value));

    [Theory]
    [InlineData("12345678900101")] // dv2 pair wrong
    [InlineData("12345678900200")] // base digit changed, so dv1 no longer matches
    [InlineData("1234567890010")] // 13 digits
    [InlineData("1234567890010a")] // a letter
    [InlineData("\uFF11234567890010")] // a full-width digit
    [InlineData(null)]
    public void IsValidIsFalseForBadValues(string? value) => Assert.False(Caepf.IsValid(value));

    [Fact]
    public void FormatMasksAndParseReturnsTheDigitsWithoutCheckingThem()
    {
        Assert.Equal("123.456.789/001-00", Caepf.Format("12345678900100"));
        Assert.Equal("123.456.789/001-01", Caepf.Format("12345678900101"));
        Assert.Equal("12345678900100", Caepf.Parse("123.456.789/001-00"));
    }

    [Theory]
    [InlineData("1234567890010", "caepf.R1")] // 13 digits
    [InlineData("123456789001000", "caepf.R1")] // 15 digits
    [InlineData("", "caepf.R1")]
    [InlineData("   ", "caepf.R1")]
    [InlineData("1234567890010a", "caepf.R2")]
    [InlineData("\uFF11234567890010", "caepf.R2")]
    public void FormatAndParseNameTheRuleTheValueBreaks(string value, string rule)
    {
        Assert.Equal(rule, Thrown(() => Caepf.Format(value)).Rule);
        BrasilInterfaceException e = Thrown(() => Caepf.Parse(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("caepf.parse", e.Function);
        Assert.Equal(rule, e.Rule);
    }

    [Fact]
    public void NullAndOverLongValuesAreInvalidInputWithTheLengthRule()
    {
        Assert.False(Caepf.IsValid(null));
        Assert.Equal("caepf.R1", Thrown(() => Caepf.Format(null)).Rule);
        Assert.Equal("caepf.R1", Thrown(() => Caepf.Parse(new string('1', 300))).Rule);
    }
}
