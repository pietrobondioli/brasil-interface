using Xunit;

namespace BrasilInterface.Tests;

/// <summary>nbs: the table lookup, the mask, the nine-digit canonical form, and the kind, function and rule of each raise.</summary>
public class NbsTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("1.0101.11.00")]
    [InlineData("101011100")]
    [InlineData(" 1 0101.11.00\n")]
    [InlineData("1.0101..11.00")]
    public void IsValidAcceptsTheCodesOfTheTable(string value) => Assert.True(Nbs.IsValid(value));

    [Theory]
    [InlineData("1.0101.2")] // a heading row, not a code
    [InlineData("1.0101.99.00")]
    [InlineData("1.0402.11.10")] // disputed, only in the Receita copy
    [InlineData("1.0402.11.11")]
    [InlineData("2.0101.11.00")] // the first digit is not 1
    [InlineData("1.0101.11")]
    [InlineData("1-0101-11-00")]
    [InlineData("\uFF11.0101.11.00")] // fullwidth digits
    [InlineData("")]
    public void IsValidIsFalseForAnyKeyOutsideTheTable(string value) => Assert.False(Nbs.IsValid(value));

    [Fact]
    public void IsValidIsFalseForANullOrAnOverLongValue()
    {
        Assert.False(Nbs.IsValid(null));
        Assert.False(Nbs.IsValid(new string('1', 257)));
    }

    [Fact]
    public void GetReturnsTheCodeAndTheTitle()
    {
        Assert.Equal(
            new NbsInfo("101011100", "Serviços de construção de edificações residenciais de um e dois pavimentos"),
            Nbs.Get("1.0101.11.00"));
        Assert.Equal(
            "Serviços de instalação de maquinários, equipamentos, instrumentos e aparelhos médico-hospitalares, óticos e de precisão",
            Nbs.Get("1.2003.24.00")?.Title);
    }

    [Theory]
    [InlineData("1.0101.2")]
    [InlineData("1.0402.11.90")]
    [InlineData("2.0101.11.00")]
    [InlineData("")]
    public void GetGivesNullForAKeyWithNoRow(string value) => Assert.Null(Nbs.Get(value));

    [Fact]
    public void GetGivesNullForANullOrAnOverLongValue()
    {
        Assert.Null(Nbs.Get(null));
        Assert.Null(Nbs.Get(new string('1', 257)));
    }

    [Fact]
    public void FormatWritesTheMaskAndNamesTheRuleOfEachRaise()
    {
        Assert.Equal("1.0101.11.00", Nbs.Format("101011100"));
        Assert.Equal("1.0101.11.00", Nbs.Format(" 1.0101.11.00 "));
        Assert.Equal("1.0402.11.10", Nbs.Format("1.0402.11.10"));

        Assert.Equal("nbs.R4", Thrown(() => Nbs.Format("1.0101.11")).Rule);
        Assert.Equal("nbs.R4", Thrown(() => Nbs.Format("2.0101.11.00")).Rule);
        Assert.Equal("nbs.R4", Thrown(() => Nbs.Format(null)).Rule);
    }

    [Fact]
    public void FormatRaisesInvalidInputWithTheFunctionName()
    {
        BrasilInterfaceException e = Thrown(() => Nbs.Format("1.0101.11"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("nbs.format", e.Function);
        Assert.Null(e.Field);
    }

    [Fact]
    public void ParseReturnsTheNineDigitFormWithoutCheckingTheTable()
    {
        Assert.Equal("101011100", Nbs.Parse("1.0101.11.00"));
        Assert.Equal("104021110", Nbs.Parse("1.0402.11.10"));

        BrasilInterfaceException e = Thrown(() => Nbs.Parse("2.0101.11.00"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("nbs.parse", e.Function);
        Assert.Equal("nbs.R4", e.Rule);
    }
}
