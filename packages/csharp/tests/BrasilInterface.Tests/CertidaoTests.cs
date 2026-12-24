using Xunit;

namespace BrasilInterface.Tests;

/// <summary>certidao: the mask (DEC-292), the book, the check digits, and the kind, function and rule of each raise.</summary>
public class CertidaoTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("1234562000000188", "123456.2.0000001-88")]
    [InlineData("123456.2.0000001-88", "123456.2.0000001-88")]
    [InlineData("123456.3.0000001-88", "123456.3.0000001-88")]
    [InlineData(" 123456.2.0000001-88 ", "123456.2.0000001-88")]
    public void FormatBuildsTheMaskedForm(string value, string expected) =>
        Assert.Equal(expected, Certidao.Format(value));

    [Fact]
    public void ParseReturnsTheSixteenDigits()
    {
        Assert.Equal("1234562000000188", Certidao.Parse("123456.2.0000001-88"));
        Assert.Equal("1234562000000188", Certidao.Parse("1234562000000188"));
    }

    [Fact]
    public void FormatAndParseDoNotCheckTheCheckDigits()
    {
        Assert.Equal("123456.2.0000001-00", Certidao.Format("123456.2.0000001-00"));
        Assert.Equal("1234562000000100", Certidao.Parse("123456.2.0000001-00"));
    }

    [Theory]
    [InlineData("1234564000000188")] // book 4 in the plain form
    [InlineData("123456.4.0000001-88")] // book 4 in the masked form
    public void TheBookMustBeTwoOrThree(string value)
    {
        BrasilInterfaceException e = Thrown(() => Certidao.Format(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("certidao.format", e.Function);
        Assert.Equal("certidao.R3", e.Rule);
    }

    [Theory]
    [InlineData(".23456.2.0000001-88", "certidao.R2")] // a separator where a digit belongs
    [InlineData("123456-2.0000001-88", "certidao.R2")] // a separator in the wrong place
    [InlineData("123456.2.0000001/88", "certidao.R2")] // a slash
    [InlineData("123456 2.0000001-88", "certidao.R2")] // an inner space
    [InlineData("A23456.2.0000001-88", "certidao.R1")] // a letter in the mask
    [InlineData("123456220000018", "certidao.R1")] // 15 digits
    [InlineData("12345620000001889", "certidao.R1")] // 17 digits
    [InlineData("", "certidao.R1")]
    [InlineData(null, "certidao.R1")]
    public void FormatAndParseNameTheRuleTheValueBreaks(string? value, string rule)
    {
        Assert.Equal(rule, Thrown(() => Certidao.Format(value)).Rule);
        BrasilInterfaceException e = Thrown(() => Certidao.Parse(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("certidao.parse", e.Function);
        Assert.Equal(rule, e.Rule);
    }

    [Fact]
    public void AnOverLongValueIsInvalidInputWithTheLengthRule() =>
        Assert.Equal("certidao.R1", Thrown(() => Certidao.Parse(new string('1', 300))).Rule);

    [Fact]
    public void GetInfoGivesTheFourFields()
    {
        CertidaoInfo info = Certidao.GetInfo("123456.2.0000001-88");
        Assert.Equal("123456", info.Cns);
        Assert.Equal("2", info.Book);
        Assert.Equal("0000001", info.Number);
        Assert.Equal("88", info.CheckDigits);
    }

    [Fact]
    public void GetInfoAcceptsCheckDigitsNinetyEight()
    {
        Assert.Equal("98", Certidao.GetInfo("970000.2.0000042-98").CheckDigits);
    }

    [Fact]
    public void GetInfoRaisesInvalidCheckDigitForWrongDigits()
    {
        BrasilInterfaceException e = Thrown(() => Certidao.GetInfo("970000.2.0000042-01"));
        Assert.Equal(ErrorKind.InvalidCheckDigit, e.Kind);
        Assert.Equal("certidao.getInfo", e.Function);
        Assert.Equal("certidao.R4", e.Rule);
    }

    [Fact]
    public void GetInfoChecksTheShapeBeforeTheCheckDigits()
    {
        BrasilInterfaceException e = Thrown(() => Certidao.GetInfo("97000020000042"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("certidao.R1", e.Rule);
    }

    [Fact]
    public void GetInfoKeepsACheckDigitBelowTenWithItsZero() =>
        Assert.Equal("07", Certidao.GetInfo("1234562000002807").CheckDigits);

    [Fact]
    public void ALetterIsNotSkippedAsASeparator()
    {
        BrasilInterfaceException e = Assert.Throws<BrasilInterfaceException>(() => Certidao.Parse("123456e2000002807"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("certidao.R1", e.Rule);
    }
}
