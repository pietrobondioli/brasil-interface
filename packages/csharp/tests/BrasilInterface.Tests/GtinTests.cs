using Xunit;

namespace BrasilInterface.Tests;

/// <summary>gtin: the lengths 8, 12, 13 and 14, the weighted check digit, the spaces, and the rule of each raise.</summary>
public class GtinTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("73513537")] // GTIN-8
    [InlineData("036000291452")] // GTIN-12
    [InlineData("6291041500213")] // GTIN-13
    [InlineData("10614141000415")] // GTIN-14
    [InlineData("04006381333931")]
    [InlineData("4 006 381 333 931")]
    [InlineData("  4006381333931\t")]
    [InlineData("50000050")] // weighted sum 30, check digit 0
    [InlineData("00000000")]
    public void IsValidAcceptsTheValidGtinsAndSpaces(string value) => Assert.True(Gtin.IsValid(value));

    [Theory]
    [InlineData("6291041500214")] // check digit wrong
    [InlineData("73513538")]
    [InlineData("6291041500210")]
    [InlineData("50000058")] // check digit 8, not 0
    [InlineData("1234567")] // 7 digits
    [InlineData("123456789")] // 9 digits
    [InlineData("1234567890")] // 10 digits
    [InlineData("36000291452")] // 11 digits
    [InlineData("123456789012345")] // 15 digits
    [InlineData("4006-381-333931")]
    [InlineData("4006.381.333931")]
    [InlineData("\uFF14\uFF10\uFF10\uFF16\uFF13\uFF18\uFF11\uFF13\uFF13\uFF13\uFF19\uFF13\uFF11")]
    [InlineData("")]
    [InlineData("   ")]
    [InlineData(null)]
    public void IsValidIsFalseForBadValues(string? value) => Assert.False(Gtin.IsValid(value));

    [Fact]
    public void IsValidIsFalseForAValueOverTheCap() => Assert.False(Gtin.IsValid(new string('0', 257)));

    [Fact]
    public void GetInfoGivesTheTypeFromTheLength()
    {
        Assert.Equal(new GtinInfo("GTIN-8", "73513537", "7"), Gtin.GetInfo("73513537"));
        Assert.Equal(new GtinInfo("GTIN-12", "036000291452", "2"), Gtin.GetInfo("036000291452"));
        Assert.Equal(new GtinInfo("GTIN-13", "6291041500213", "3"), Gtin.GetInfo("6291041500213"));
        Assert.Equal(new GtinInfo("GTIN-14", "04006381333931", "1"), Gtin.GetInfo("04006381333931"));
    }

    [Fact]
    public void GetInfoGivesTheCanonicalValueAndCheckDigitOfAValueWithSpaces() =>
        Assert.Equal(new GtinInfo("GTIN-13", "4006381333931", "1"), Gtin.GetInfo("4 006 381 333 931"));

    [Fact]
    public void GetInfoGivesCheckDigitZeroForAZeroSum() => Assert.Equal("0", Gtin.GetInfo("50000050").CheckDigit);

    [Theory]
    [InlineData("1234567")]
    [InlineData("")]
    [InlineData("1234567890")]
    public void GetInfoRaisesInvalidInputForAWrongLength(string value)
    {
        BrasilInterfaceException e = Thrown(() => Gtin.GetInfo(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("gtin.getInfo", e.Function);
        Assert.Equal("gtin.R1", e.Rule);
    }

    [Fact]
    public void GetInfoRaisesInvalidCheckDigitForAWrongDigit()
    {
        BrasilInterfaceException e = Thrown(() => Gtin.GetInfo("6291041500214"));
        Assert.Equal(ErrorKind.InvalidCheckDigit, e.Kind);
        Assert.Equal("gtin.getInfo", e.Function);
        Assert.Equal("gtin.R3", e.Rule);
    }
}
