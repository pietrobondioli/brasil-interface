using Xunit;

namespace BrasilInterface.Tests;

/// <summary>boleto: format of a barcode, and generate with and without options.</summary>
public class BoletoTests
{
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
