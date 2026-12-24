using Xunit;

namespace BrasilInterface.Tests;

/// <summary>boleto: format of a barcode, and generate with and without options.</summary>
public class BoletoTests
{
    [Fact]
    public void ParseNamesTheBarcodeRuleForA47DigitLine()
    {
        var e = Assert.Throws<BrasilInterfaceException>(() => Boleto.Parse(new string('1', 47)));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("boleto.R15", e.Rule);
        Assert.Equal("boleto.R15", Assert.Throws<BrasilInterfaceException>(() => Boleto.Format(new string('1', 47))).Rule);
    }

    [Fact]
    public void FormatNamesTheArrecadacaoIdentifierRule()
    {
        var e = Assert.Throws<BrasilInterfaceException>(() => Boleto.Format("81" + "0" + new string('0', 41)));
        Assert.Equal("boleto.R8", e.Rule);
        Assert.Equal("boleto.format", e.Function);
    }

    [Fact]
    public void GetInfoNamesTheRulesOfANonBarcodeAndOfABadCheckDigit()
    {
        Assert.Equal("boleto.R2", Assert.Throws<BrasilInterfaceException>(() => Boleto.GetInfo("abc")).Rule);

        string valid = Boleto.Generate();
        string bad = valid[..4] + (valid[4] == '0' ? '1' : '0') + valid[5..];
        var e = Assert.Throws<BrasilInterfaceException>(() => Boleto.GetInfo(bad));
        Assert.Equal(ErrorKind.InvalidCheckDigit, e.Kind);
        Assert.Equal("boleto.R4", e.Rule);
    }

    [Fact]
    public void GenerateAndGetInfoTreatNullOptionsAsAbsent()
    {
        Assert.NotNull(Boleto.Generate(null));
        Assert.NotNull(Boleto.GetInfo(Boleto.Generate(), null));
    }

    [Fact]
    public void AnAsOfThatIsNotAnIsoDateNamesItsRule()
    {
        // A barcode with factor 0000 has no due date and never reads asOf, so draw until one has a due date.
        string barcode = Boleto.Generate();
        for (int i = 0; i < 200 && Boleto.GetInfo(barcode).DueDate is null; i++)
        {
            barcode = Boleto.Generate();
        }

        var e = Assert.Throws<BrasilInterfaceException>(() => Boleto.GetInfo(barcode, new Boleto.GetInfoOptions { AsOf = "2026-02-30" }));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("C-OPT-2", e.Rule);
    }

    [Fact]
    public void GenerateWithoutOptionsGivesAValidBarcode()
    {
        string barcode = Boleto.Generate();
        Assert.Equal(44, barcode.Length);
        Assert.True(Boleto.IsValid(barcode));
    }

    [Fact]
    public void GenerateFormattedGivesAValidLine() =>
        Assert.True(Boleto.IsValid(Boleto.Generate(new Boleto.GenerateOptions { Formatted = true })));

    [Fact]
    public void GeneratedValuesPassIsValidAndGetInfo()
    {
        for (int i = 0; i < 200; i++)
        {
            string barcode = Boleto.Generate();
            Assert.True(Boleto.IsValid(barcode));
            Boleto.GetInfo(barcode);
            string line = Boleto.Generate(new Boleto.GenerateOptions { Formatted = true });
            Assert.True(Boleto.IsValid(line));
            Boleto.GetInfo(line);
        }
    }

    [Fact]
    public void FormatMasksABancarioBarcode() =>
        Assert.Equal(
            "00190.00009 01234.567897 01234.567897 6 10000000012345",
            Boleto.Format("00196100000000123450000001234567890123456789"));

    [Theory]
    [InlineData("80190123465678901234356789012343616660000012345", "boleto.R3")]
    [InlineData("00190000080123456789701234567897610000000012345", "boleto.R5")]
    [InlineData("88888888888888888888888888888888888888888888", "boleto.R9")]
    [InlineData("85880000002-4 50000064202-0 61220000000-6 00000123456-1", "boleto.R10")]
    public void GetInfoNamesTheRuleOfTheLayoutOrCheckDigitThatFails(string value, string rule) =>
        Assert.Equal(rule, Assert.Throws<BrasilInterfaceException>(() => Boleto.GetInfo(value)).Rule);

    [Fact]
    public void GetInfoNamesTheRuleOfTheUnsupportedSituation() =>
        Assert.Equal("boleto.R17", Assert.Throws<BrasilInterfaceException>(() => Boleto.GetInfo("98802000000123456781234567890123456789012345")).Rule);

    [Fact]
    public void GetInfoNamesTheRuleOfAFactorBelowOneThousand() =>
        Assert.Equal("boleto.R20", Assert.Throws<BrasilInterfaceException>(() => Boleto.GetInfo("00199050000000123450123456789012345678901234")).Rule);

    [Fact]
    public void GetInfoNamesTheRuleOfAnAsOfOutsideTheYears() =>
        Assert.Equal("boleto.R19", Assert.Throws<BrasilInterfaceException>(() => Boleto.GetInfo("00197600000000123450123456789012345678901234", new Boleto.GetInfoOptions { AsOf = "0001-01-01" })).Rule);

    [Fact]
    public void GetInfoGivesADueDateOnTheFirstDayOfTheYears() =>
        Assert.Equal("0001-01-01", Boleto.GetInfo("00198869700000000000000000000000000000000000", new Boleto.GetInfoOptions { AsOf = "0013-04-27" }).DueDate);
}
