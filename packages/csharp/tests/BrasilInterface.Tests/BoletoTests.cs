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
        Assert.Equal("boleto.R14", Assert.Throws<BrasilInterfaceException>(() => Boleto.GetInfo("abc")).Rule);

        string valid = Boleto.Generate();
        string bad = valid[..4] + (valid[4] == '0' ? '1' : '0') + valid[5..];
        var e = Assert.Throws<BrasilInterfaceException>(() => Boleto.GetInfo(bad));
        Assert.Equal(ErrorKind.InvalidCheckDigit, e.Kind);
        Assert.Equal("boleto.R14", e.Rule);
    }

    [Fact]
    public void GenerateAndGetInfoRefuseNullOptionsByFunction()
    {
        var generate = Assert.Throws<BrasilInterfaceException>(() => Boleto.Generate(null));
        Assert.Equal(ErrorKind.InvalidArgument, generate.Kind);
        Assert.Equal("boleto.generate", generate.Function);

        var info = Assert.Throws<BrasilInterfaceException>(() => Boleto.GetInfo(Boleto.Generate(), null));
        Assert.Equal("boleto.getInfo", info.Function);
    }

    [Fact]
    public void AnAsOfThatIsNotAnIsoDateNamesRuleR23()
    {
        // A barcode with factor 0000 has no due date and never reads asOf, so draw until one has a due date.
        string barcode = Boleto.Generate();
        for (int i = 0; i < 200 && Boleto.GetInfo(barcode).DueDate is null; i++)
        {
            barcode = Boleto.Generate();
        }

        var e = Assert.Throws<BrasilInterfaceException>(() => Boleto.GetInfo(barcode, new Boleto.GetInfoOptions { AsOf = "2026-02-30" }));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("boleto.R23", e.Rule);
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
}
