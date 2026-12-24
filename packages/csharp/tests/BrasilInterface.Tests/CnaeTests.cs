using Xunit;

namespace BrasilInterface.Tests;

/// <summary>cnae: the table lookup, the mask, the canonical form, and the kind, function and rule of each raise.</summary>
public class CnaeTests
{
    [Fact]
    public void ACharacterThatIsNotAllowedNamesRuleR1EvenWithADash()
    {
        Assert.Equal("cnae.R1", Assert.Throws<BrasilInterfaceException>(() => Cnae.Format("12a4-5/67")).Rule);
    }

    private static readonly string CapOk = "4929902" + new string(' ', 249);

    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("4929902")]
    [InlineData("4929-9/02")]
    [InlineData(" 4929902 ")]
    [InlineData("49 29902")]
    [InlineData("4929 -9/ 02")]
    [InlineData("9700500")]
    public void IsValidAcceptsSevenDigitsOrThePrintedFormWithSpaces(string value) => Assert.True(Cnae.IsValid(value));

    [Theory]
    [InlineData("0111300")]
    [InlineData("0000000")]
    [InlineData("")]
    [InlineData("492990")]
    [InlineData("49.29902")]
    [InlineData("49.29-9-02")]
    [InlineData("4929-9-02")]
    [InlineData("492990/02")]
    [InlineData("4929-9/0")]
    [InlineData("4929x02")]
    [InlineData("\uFF14\uFF19\uFF12\uFF19\uFF19\uFF10\uFF12")]
    [InlineData("4929\n902")]
    [InlineData("4929.9x2")]
    public void IsValidIsFalseForACodeOutsideTheTableAndForAMalformedValue(string value) => Assert.False(Cnae.IsValid(value));

    [Fact]
    public void IsValidIsFalseForANullOrOverTheCap()
    {
        Assert.False(Cnae.IsValid(null));
        Assert.True(Cnae.IsValid(CapOk));
        Assert.False(Cnae.IsValid(CapOk + " "));
    }

    [Fact]
    public void GetReturnsTheRecordAsTheSourceServesIt()
    {
        Assert.Equal(
            new CnaeInfo("4929902", "TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE FRETAMENTO, INTERMUNICIPAL, INTERESTADUAL E INTERNACIONAL"),
            Cnae.Get("4929-9/02"));
        Assert.Equal("4929902", Cnae.Get(CapOk)?.Code);
    }

    [Fact]
    public void GetKeepsTheTrailingSpaceOfADescriptionAsServed()
    {
        Assert.Equal(
            "BARES E OUTROS ESTABELECIMENTOS ESPECIALIZADOS EM SERVIR BEBIDAS, COM ENTRETENIMENTO ",
            Cnae.Get("5611205")?.Description);
    }

    [Theory]
    [InlineData("0111300")]
    [InlineData("49.29902")]
    [InlineData("4929x02")]
    [InlineData("")]
    public void GetIsNullForACodeOutsideTheTableAndForAMalformedValue(string value) => Assert.Null(Cnae.Get(value));

    [Fact]
    public void GetIsNullForANull() => Assert.Null(Cnae.Get(null));

    [Fact]
    public void FormatGivesThePrintedForm()
    {
        Assert.Equal("4929-9/02", Cnae.Format("4929902"));
        Assert.Equal("4929-9/02", Cnae.Format("4929-9/02"));
        Assert.Equal("0000-0/00", Cnae.Format("0000000"));
        Assert.Equal("4929-9/02", Cnae.Format(CapOk));
    }

    [Fact]
    public void ParseGivesTheSevenDigits()
    {
        Assert.Equal("4929902", Cnae.Parse("4929-9/02"));
        Assert.Equal("4929902", Cnae.Parse("\u00A04929 902\u00A0"));
        Assert.Equal("4929902", Cnae.Parse(CapOk));
    }

    [Theory]
    [InlineData("49.29902", "cnae.R3")]
    [InlineData("49.29-9-02", "cnae.R3")]
    [InlineData("4929-9-02", "cnae.R3")]
    [InlineData("4929-9/0", "cnae.R3")]
    [InlineData("492990/02", "cnae.R3")]
    [InlineData("4929_902", "cnae.R3")]
    [InlineData("4929x02", "cnae.R1")]
    [InlineData("4929É02", "cnae.R3")]
    [InlineData("\uFF14\uFF19\uFF12\uFF19\uFF19\uFF10\uFF12", "cnae.R3")]
    [InlineData("4929\n902", "cnae.R3")]
    [InlineData("492990", "cnae.R1")]
    [InlineData("", "cnae.R1")]
    public void ANamedRuleIsGivenForEachWrongShape(string value, string rule)
    {
        Assert.Equal(rule, Thrown(() => Cnae.Parse(value)).Rule);
        Assert.Equal(rule, Thrown(() => Cnae.Format(value)).Rule);
    }

    [Fact]
    public void AnErrorNamesItsFunctionAndKind()
    {
        var error = Thrown(() => Cnae.Format("492990"));
        Assert.Equal(ErrorKind.InvalidInput, error.Kind);
        Assert.Equal("cnae.format", error.Function);
        Assert.Equal("cnae.R1", Thrown(() => Cnae.Parse(CapOk + " ")).Rule);
        var parseNull = Thrown(() => Cnae.Parse(null));
        Assert.Equal(ErrorKind.InvalidInput, parseNull.Kind);
        Assert.Equal("cnae.R1", parseNull.Rule);
        Assert.Equal("cnae.R1", Thrown(() => Cnae.Format(null)).Rule);
    }
}
