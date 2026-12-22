using Xunit;

namespace BrasilInterface.Tests;

/// <summary>cns: the type by first digit, the definitive and provisional checks, the shape, and the rule of each raise.</summary>
public class CnsTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("123456789010000")] // definitive, remainder other than 0 or 1
    [InlineData("200055910360003")] // definitive, first digit 2
    [InlineData("111111111110000")]
    [InlineData("100700000000000")] // definitive, remainder 0 (check digit 0)
    [InlineData("100000000060018")] // definitive, remainder 1 (001, then check digit 8)
    [InlineData("700000000000005")] // provisional
    [InlineData("898001161218361")]
    [InlineData("900012345678906")]
    [InlineData("123 456 789 010 000")]
    [InlineData("  123456789010000\t")]
    public void IsValidAcceptsTheValidNumbersAndSpaces(string value) => Assert.True(Cns.IsValid(value));

    [Theory]
    [InlineData("123456789010001")] // check digit wrong
    [InlineData("111111111111111")]
    [InlineData("100700000000001")] // remainder 0, check digit not 0
    [InlineData("100700000001000")] // remainder 0, 000 not there
    [InlineData("100000000060010")] // remainder 1, check digit not 8
    [InlineData("100000000060008")] // remainder 1, 001 not there
    [InlineData("123456789011000")] // other remainder, 000 not there
    [InlineData("700000000000006")] // provisional, weighted sum not a multiple of 11
    [InlineData("000000000000000")] // no type
    [InlineData("300000000000000")]
    [InlineData("123.456.789-010000")]
    [InlineData("\uFF11\uFF12\uFF13\uFF14\uFF15\uFF16\uFF17\uFF18\uFF19\uFF10\uFF11\uFF10\uFF10\uFF10\uFF10")]
    [InlineData("12345678901000")] // 14 digits
    [InlineData("")]
    [InlineData(null)]
    public void IsValidIsFalseForBadValues(string? value) => Assert.False(Cns.IsValid(value));

    [Fact]
    public void IsValidIsFalseForAValueOverTheCap() => Assert.False(Cns.IsValid(new string('1', 257)));

    [Fact]
    public void FormatAndParseReturnTheDigitsWithoutCheckingThem()
    {
        Assert.Equal("123456789010000", Cns.Format("123 456 789 010 000"));
        Assert.Equal("123456789010001", Cns.Format("123456789010001"));
        Assert.Equal("100000000060010", Cns.Parse("  100000000060010  "));
        Assert.Equal("700000000000006", Cns.Parse("700000000000006"));
    }

    [Theory]
    [InlineData("12345", "cns.R1")]
    [InlineData("", "cns.R1")]
    [InlineData("123.456.789-010000", "cns.R2")]
    [InlineData("\uFF11\uFF12\uFF13\uFF14\uFF15\uFF16\uFF17\uFF18\uFF19\uFF10\uFF11\uFF10\uFF10\uFF10\uFF10", "cns.R2")]
    public void FormatAndParseNameTheRuleTheValueBreaks(string value, string rule)
    {
        Assert.Equal(rule, Thrown(() => Cns.Format(value)).Rule);
        BrasilInterfaceException e = Thrown(() => Cns.Parse(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cns.parse", e.Function);
        Assert.Equal(rule, e.Rule);
    }

    [Fact]
    public void NullAndOverLongValuesAreInvalidInputWithTheLengthRule()
    {
        Assert.Equal("cns.R1", Thrown(() => Cns.Format(null)).Rule);
        Assert.Equal("cns.R1", Thrown(() => Cns.Parse(new string('1', 300))).Rule);
    }
}
