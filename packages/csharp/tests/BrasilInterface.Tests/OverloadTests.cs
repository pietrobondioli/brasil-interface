using Xunit;

namespace BrasilInterface.Tests;

/// <summary>Each function with options also has the overload without them: the same call with the default options.</summary>
public class OverloadTests
{
    private const string BoletoLine = "23797000000000010009999999999999999999999999";

    [Fact]
    public void IeIsValidWithoutOptionsIsTheDefaultOptions()
    {
        Assert.Equal(Ie.IsValid("110.042.490.114", "SP", new Ie.IsValidOptions()), Ie.IsValid("110.042.490.114", "SP"));
    }

    [Fact]
    public void IeIsValidWithoutOptionsRaisesUnsupportedForAnotherUf()
    {
        BrasilInterfaceException error = Assert.Throws<BrasilInterfaceException>(() => Ie.IsValid("110.042.490.114", "MG"));
        Assert.Equal(ErrorKind.Unsupported, error.Kind);
    }

    [Fact]
    public void DateHolidayWithoutOptionsIsTheNationalCalendar()
    {
        Assert.True(BrDate.IsHoliday("2026-12-25"));
        Assert.Equal(BrDate.GetHolidays(2026, new BrDate.GetHolidaysOptions()), BrDate.GetHolidays(2026));
        Assert.Contains(BrDate.GetHolidays(2026), h => h.Date == "2026-12-25");
    }

    [Fact]
    public void CurrencyConvertToWordsWithoutOptionsIsTheDefaultOptions()
    {
        Assert.Equal(Currency.ConvertToWords("1.00", new Currency.ConvertToWordsOptions()), Currency.ConvertToWords("1.00"));
    }

    [Fact]
    public void BoletoGetInfoWithoutOptionsIsTheDefaultOptions()
    {
        Assert.Equal(Boleto.GetInfo(BoletoLine, new Boleto.GetInfoOptions()), Boleto.GetInfo(BoletoLine));
    }
}
