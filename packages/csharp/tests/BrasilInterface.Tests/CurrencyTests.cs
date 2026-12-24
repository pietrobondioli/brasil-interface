using Xunit;

namespace BrasilInterface.Tests;

/// <summary>currency.parse: the display form to the canonical amount, and the rule each wrong shape breaks.</summary>
public class CurrencyTests
{
    [Theory]
    [InlineData("100", "cem reais")]
    [InlineData("1", "um real")]
    public void AWholeAmountIsWrittenWithTheRealAndTheSingularAndTheHundredForm(string value, string words) =>
        Assert.Equal(words, Currency.ConvertToWords(value));

    [Fact]
    public void AnIntegerPartOfOneTrillionIsOutOfRangeAndAMalformedFormatNamesRuleR1()
    {
        var over = Assert.Throws<BrasilInterfaceException>(() => Currency.ConvertToWords("1000000000000"));
        Assert.Equal(ErrorKind.OutOfRange, over.Kind);
        Assert.Equal("currency.R16", over.Rule);
        Assert.Equal("currency.R1", Assert.Throws<BrasilInterfaceException>(() => Currency.Format("1,5")).Rule);
    }

    [Theory]
    [InlineData("R$ 1.234,56", "1234.56")]
    [InlineData("1.234,56", "1234.56")]
    [InlineData("1234,56", "1234.56")]
    [InlineData("0,50", "0.50")]
    [InlineData("01,00", "1.00")]
    [InlineData("000,01", "0.01")]
    [InlineData("0.100,00", "100.00")]
    [InlineData("12.345.678,90", "12345678.90")]
    [InlineData("R$ 1.234.567.890.123,45", "1234567890123.45")]
    [InlineData("  R$ 1,00 \t", "1.00")]
    public void ParsesTheDisplayFormToTheCanonicalAmount(string value, string canonical) => Assert.Equal(canonical, Currency.Parse(value));

    [Theory]
    [InlineData("1234.56", "currency.R20")]
    [InlineData("R$1,00", "currency.R20")]
    [InlineData("1,234.56", "currency.R20")]
    [InlineData("", "currency.R20")]
    [InlineData("1.23,45", "currency.R21")]
    [InlineData("1.234.56,00", "currency.R21")]
    [InlineData("-1,00", "currency.R23")]
    [InlineData("R$ -1,00", "currency.R23")]
    public void NamesTheRuleOfTheShapeItBreaks(string value, string rule)
    {
        BrasilInterfaceException error = Assert.Throws<BrasilInterfaceException>(() => Currency.Parse(value));
        Assert.Equal(ErrorKind.InvalidInput, error.Kind);
        Assert.Equal("currency.parse", error.Function);
        Assert.Equal(rule, error.Rule);
    }

    [Fact]
    public void NullIsNotTextAndALongValueIsOverTheCap()
    {
        Assert.Equal("currency.R20", Assert.Throws<BrasilInterfaceException>(() => Currency.Parse(null)).Rule);
        Assert.Equal("currency.R23", Assert.Throws<BrasilInterfaceException>(() => Currency.Parse(new string('1', 257))).Rule);
    }
}
