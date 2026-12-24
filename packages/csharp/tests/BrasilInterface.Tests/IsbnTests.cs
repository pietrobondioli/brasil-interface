using Xunit;

namespace BrasilInterface.Tests;

/// <summary>isbn: the 13 digits, the 978 and 979 prefixes, the check digit, the separators, and the rule of each raise.</summary>
public class IsbnTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("978-92-95055-12-4")]
    [InlineData("9780306406157")]
    [InlineData("9791032305690")] // prefix 979
    [InlineData("9780000000040")] // weighted sum 40, check digit 0
    [InlineData("978-0-306-40615-7")]
    [InlineData("978 0306406157")]
    [InlineData("9780306406157 ")]
    public void IsValidAcceptsTheValidIsbnsWithHyphensAndSpaces(string value) => Assert.True(Isbn.IsValid(value));

    [Theory]
    [InlineData("9780306406158")] // check digit wrong
    [InlineData("9780000000041")]
    [InlineData("9770306406157")] // prefix 977
    [InlineData("1234567890123")]
    [InlineData("0306406152")] // ISBN-10
    [InlineData("030640615X")]
    [InlineData("978030640615")] // 12 digits
    [InlineData("97803064061577")] // 14 digits
    [InlineData("978.0306406157")]
    [InlineData("\uFF19\uFF17\uFF18\uFF10\uFF13\uFF10\uFF16\uFF14\uFF10\uFF16\uFF11\uFF15\uFF17")]
    [InlineData("")]
    [InlineData("   ")]
    [InlineData(null)]
    public void IsValidIsFalseForBadValues(string? value) => Assert.False(Isbn.IsValid(value));

    [Fact]
    public void IsValidIsFalseForAValueOverTheCap() => Assert.False(Isbn.IsValid(new string('9', 257)));

    [Fact]
    public void FormatAndParseGiveTheThirteenDigitsWithoutHyphens()
    {
        Assert.Equal("9789295055124", Isbn.Format("978-92-95055-12-4"));
        Assert.Equal("9789295055124", Isbn.Parse("978 92 95055 12 4"));
        Assert.Equal("9789295055124", Isbn.Parse("978-92-95055-12-4"));
    }

    [Fact]
    public void FormatAndParseCheckThePrefixButNotTheCheckDigit()
    {
        Assert.Equal("9780306406158", Isbn.Format("9780306406158"));
        foreach (Func<string?, string> call in new Func<string?, string>[] { Isbn.Format, Isbn.Parse })
        {
            BrasilInterfaceException e = Thrown(() => call("9770306406157"));
            Assert.Equal(ErrorKind.InvalidInput, e.Kind);
            Assert.Equal("isbn.R3", e.Rule);
        }
    }

    [Theory]
    [InlineData("0306406152")]
    [InlineData("")]
    [InlineData(null)]
    public void FormatAndParseRaiseInvalidInputNamingIsbnR1(string? value)
    {
        foreach (Func<string?, string> call in new Func<string?, string>[] { Isbn.Format, Isbn.Parse })
        {
            BrasilInterfaceException e = Thrown(() => call(value));
            Assert.Equal(ErrorKind.InvalidInput, e.Kind);
            Assert.Equal("isbn.R1", e.Rule);
        }
    }

    [Theory]
    [InlineData("030640615X")]
    [InlineData("97803064061X7")]
    public void FormatAndParseRaiseInvalidInputNamingIsbnR2ForAnotherCharacter(string value)
    {
        foreach (Func<string?, string> call in new Func<string?, string>[] { Isbn.Format, Isbn.Parse })
        {
            BrasilInterfaceException e = Thrown(() => call(value));
            Assert.Equal(ErrorKind.InvalidInput, e.Kind);
            Assert.Equal("isbn.R2", e.Rule);
        }
    }

    [Fact]
    public void GetInfoGivesTheCanonicalFormPrefixAndCheckDigit()
    {
        Assert.Equal(new IsbnInfo("9780306406157", "978", "7"), Isbn.GetInfo("9780306406157"));
        Assert.Equal(new IsbnInfo("9791032305690", "979", "0"), Isbn.GetInfo("9791032305690"));
        Assert.Equal(new IsbnInfo("9789295055124", "978", "4"), Isbn.GetInfo("978-92-95055-12-4"));
    }

    [Fact]
    public void GetInfoGivesCheckDigitZeroForAZeroSum() => Assert.Equal("0", Isbn.GetInfo("9780000000040").CheckDigit);

    [Fact]
    public void GetInfoRaisesInvalidInputForAWrongPrefix()
    {
        BrasilInterfaceException e = Thrown(() => Isbn.GetInfo("9770306406157"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("isbn.getInfo", e.Function);
        Assert.Equal("isbn.R3", e.Rule);
    }

    [Fact]
    public void GetInfoRaisesInvalidCheckDigitForAWrongDigit()
    {
        BrasilInterfaceException e = Thrown(() => Isbn.GetInfo("9780306406158"));
        Assert.Equal(ErrorKind.InvalidCheckDigit, e.Kind);
        Assert.Equal("isbn.getInfo", e.Function);
        Assert.Equal("isbn.R4", e.Rule);
    }

    [Theory]
    [InlineData("")]
    [InlineData("0306406152")]
    public void GetInfoRaisesInvalidInputNamingIsbnR1ForAWrongShape(string value)
    {
        BrasilInterfaceException e = Thrown(() => Isbn.GetInfo(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("isbn.R1", e.Rule);
    }

    [Theory]
    [InlineData("978-0-8044-29")]
    [InlineData("978 0 8044 29")]
    public void ParseNamesTheLengthRuleWhenTheSeparatorsAreFine(string value) =>
        Assert.Equal("isbn.R1", Assert.Throws<BrasilInterfaceException>(() => Isbn.Parse(value)).Rule);
}
