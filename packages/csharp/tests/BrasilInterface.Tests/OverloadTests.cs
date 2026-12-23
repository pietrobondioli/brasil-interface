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
    public void DateBusinessDaysWithoutOptionsIsTheNationalCalendar()
    {
        Assert.False(BrDate.IsBusinessDay("2026-12-25"));
        Assert.Equal(BrDate.IsBusinessDay("2026-12-24", new BrDate.IsBusinessDayOptions()), BrDate.IsBusinessDay("2026-12-24"));
        Assert.Equal(BrDate.AddBusinessDays("2026-12-24", 1, new BrDate.AddBusinessDaysOptions()), BrDate.AddBusinessDays("2026-12-24", 1));
        Assert.Equal(BrDate.SubBusinessDays("2026-12-28", 1, new BrDate.SubBusinessDaysOptions()), BrDate.SubBusinessDays("2026-12-28", 1));
        Assert.Equal(
            BrDate.DifferenceInBusinessDays("2026-12-24", "2026-12-28", new BrDate.DifferenceInBusinessDaysOptions()),
            BrDate.DifferenceInBusinessDays("2026-12-24", "2026-12-28"));
    }

    [Fact]
    public void DateBusinessDaysWithNullOptionsIsTheNationalCalendar()
    {
        Assert.False(BrDate.IsBusinessDay("2026-12-25", null));
        Assert.Equal("2026-12-28", BrDate.AddBusinessDays("2026-12-24", 1, null));
        Assert.Equal("2026-12-24", BrDate.SubBusinessDays("2026-12-28", 1, null));
        Assert.Equal(1, BrDate.DifferenceInBusinessDays("2026-12-24", "2026-12-28", null));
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
