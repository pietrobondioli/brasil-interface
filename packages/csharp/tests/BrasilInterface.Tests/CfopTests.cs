using Xunit;

namespace BrasilInterface.Tests;

/// <summary>cfop: the table lookup, the mask, the canonical form, and the kind, function and rule of each raise.</summary>
public class CfopTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("5.102")]
    [InlineData("5102")]
    [InlineData(" 5 102 ")]
    [InlineData("1.255")]
    [InlineData("5.949")]
    public void IsValidAcceptsTheCodesOfTheTable(string value) => Assert.True(Cfop.IsValid(value));

    [Theory]
    [InlineData("1.100")] // a group row, not a code
    [InlineData("5.900")]
    [InlineData("4.102")] // a group with no rows
    [InlineData("9.102")]
    [InlineData("5.99")]
    [InlineData("5.9999")]
    [InlineData("5,102")]
    [InlineData("\uFF15.\uFF11\uFF10\uFF12")] // fullwidth digits
    [InlineData("")]
    public void IsValidIsFalseForAnyKeyOutsideTheTable(string value) => Assert.False(Cfop.IsValid(value));

    [Fact]
    public void IsValidIsFalseForANullOrAnOverLongValue()
    {
        Assert.False(Cfop.IsValid(null));
        Assert.False(Cfop.IsValid(new string('5', 257)));
    }

    [Fact]
    public void GetReturnsTheRecordOfACode()
    {
        Assert.Equal(
            new CfopInfo("1.101", "Compra para industrialização ou produção rural.", "inbound", "state"),
            Cfop.Get("1.101"));
        Assert.Equal("5.102", Cfop.Get("5102")?.Code);
        Assert.Equal("inbound", Cfop.Get("2.101")?.Direction);
        Assert.Equal("otherStates", Cfop.Get("2.101")?.Destination);
        Assert.Equal("abroad", Cfop.Get("3.101")?.Destination);
        Assert.Equal("otherStates", Cfop.Get("6.101")?.Destination);
    }

    [Fact]
    public void GetGivesTheWordingInForceOf7667()
    {
        Assert.Equal(
            new CfopInfo("7.667", "Saída de combustíveis ou lubrificantes a consumidor ou usuário final.", "outbound", "abroad"),
            Cfop.Get("7.667"));
    }

    [Theory]
    [InlineData("1.100")]
    [InlineData("4.102")]
    [InlineData("5.9999")]
    [InlineData("")]
    public void GetGivesNullForAKeyWithNoRow(string value) => Assert.Null(Cfop.Get(value));

    [Fact]
    public void GetGivesNullForANullOrAnOverLongValue()
    {
        Assert.Null(Cfop.Get(null));
        Assert.Null(Cfop.Get(new string('5', 257)));
    }

    [Fact]
    public void FormatWritesTheMaskAndNamesTheRuleOfEachRaise()
    {
        Assert.Equal("5.102", Cfop.Format("5102"));
        Assert.Equal("5.102", Cfop.Format(" 5 102 "));
        Assert.Equal("9.102", Cfop.Format("9102"));

        Assert.Equal("cfop.R1", Thrown(() => Cfop.Format("510")).Rule);
        Assert.Equal("cfop.R1", Thrown(() => Cfop.Format("5x02")).Rule);
        Assert.Equal("cfop.R1", Thrown(() => Cfop.Format("5 x")).Rule);
        Assert.Equal("cfop.R2", Thrown(() => Cfop.Format("5,102")).Rule);
        Assert.Equal("cfop.R1", Thrown(() => Cfop.Format(null)).Rule);
    }

    [Fact]
    public void FormatRaisesInvalidInputWithTheFunctionName()
    {
        BrasilInterfaceException e = Thrown(() => Cfop.Format("510"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cfop.format", e.Function);
        Assert.Null(e.Field);
    }

    [Fact]
    public void ParseReturnsTheFourDigitFormWithoutCheckingTheTable()
    {
        Assert.Equal("5102", Cfop.Parse("5.102"));
        Assert.Equal("9102", Cfop.Parse("9.102"));

        BrasilInterfaceException e = Thrown(() => Cfop.Parse("5.9999"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cfop.parse", e.Function);
        Assert.Equal("cfop.R1", e.Rule);
    }
}
