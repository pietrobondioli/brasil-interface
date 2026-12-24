using Xunit;

namespace BrasilInterface.Tests;

/// <summary>The branches the spec cases do not reach: null inputs, bad layouts, and rules the table does not use yet.</summary>
public class PilotDomainTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Fact]
    public void CurrencyRejectsNullValues()
    {
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => Currency.Format(null)).Kind);
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => Currency.ConvertToWords(null, new Currency.ConvertToWordsOptions())).Kind);
    }

    [Fact]
    public void CurrencyTakesNullOptionsAsNotGiven() =>
        Assert.Equal(Currency.ConvertToWords("1", new Currency.ConvertToWordsOptions()), Currency.ConvertToWords("1", null));

    [Fact]
    public void IeFormatsRuralForms()
    {
        Assert.Equal("P-12345678.9/012", Ie.Format("p123456789012", "SP"));
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => Ie.Parse("1P0042490114", "SP")).Kind);
    }

    [Fact]
    public void IeRejectsNullValuesAndOtherUfs()
    {
        Assert.False(Ie.IsValid(null, "SP", new Ie.IsValidOptions()));
        Assert.Equal(ErrorKind.Unsupported, Thrown(() => Ie.Parse("110042490114", "MG")).Kind);
        Assert.True(Ie.IsValid("110042490114", "SP", null));
    }

    [Theory]
    [InlineData("S")]
    [InlineData("S1")]
    [InlineData("1S")]
    [InlineData("ſP")]
    [InlineData("XX")]
    [InlineData(null)]
    public void UfRejectsAnythingButTheTwentySevenCodes(string? uf) =>
        Assert.Equal(ErrorKind.InvalidArgument, Thrown(() => Municipality.GetCodeByName("São Paulo", uf)).Kind);

    [Fact]
    public void MunicipalityNamesCollapseSpacesAndMissingNamesGiveNone()
    {
        Assert.Equal("3550308", Municipality.GetCodeByName("  São   Paulo  ", "SP"));
        Assert.Null(Municipality.GetCodeByName(null, "SP"));
        Assert.Null(Municipality.GetCodeByName("   ", "SP"));
    }

    [Fact]
    public void MunicipalityLookupByCodeNeverRaises()
    {
        Assert.Null(Municipality.GetByCode(null));
        Assert.Null(Municipality.GetByCode("123"));
    }

    [Theory]
    [InlineData(null)]
    [InlineData("0000-01-01")]
    [InlineData("2026-00-01")]
    [InlineData("2026-13-01")]
    [InlineData("2026-01-00")]
    [InlineData("2026-02-30")]
    public void DateIsFalseForValuesThatAreNotARealIsoDay(string? date) =>
        Assert.False(BrDate.IsHoliday(date, new BrDate.IsHolidayOptions()));

    [Fact]
    public void DateTakesNullOptionsAsNotGiven() => Assert.True(BrDate.IsHoliday("2026-01-01", null));

    [Fact]
    public void SantaCatarinaDayMovesOnlyOnAWeekday()
    {
        // 2026-11-25 is a Wednesday, so the holiday moves to the next Sunday; 2023-11-25 is a Saturday and stays.
        Assert.Contains(BrDate.GetHolidays(2026, new BrDate.GetHolidaysOptions { Uf = "SC" }), h => h.Date == "2026-11-29");
        Assert.Contains(BrDate.GetHolidays(2023, new BrDate.GetHolidaysOptions { Uf = "SC" }), h => h.Date == "2023-11-25");
        Assert.Contains(BrDate.GetHolidays(2029, new BrDate.GetHolidaysOptions { Uf = "SC" }), h => h.Date == "2029-11-25"); // a Sunday
    }

    [Fact]
    public void HolidayRowsCountOnlyFromValidFrom()
    {
        Assert.DoesNotContain(BrDate.GetHolidays(2023, new BrDate.GetHolidaysOptions()), h => h.Date == "2023-11-20");
        Assert.Contains(BrDate.GetHolidays(2026, new BrDate.GetHolidaysOptions()), h => h.Date == "2026-11-20");
    }

    [Fact]
    public void HolidayRowsCountOnlyUntilValidUntil()
    {
        var row = new DateHolidaysRow("BR", "11-20", null, "2025-01-01", "holiday", "Teste");
        Assert.Equal("2024-11-20", BrDate.DateOf(row, 2024));
        Assert.Null(BrDate.DateOf(row, 2026));
    }

    [Fact]
    public void PixCodeErrorsNameTheirRules()
    {
        string code = PixCode.Build(Fields());
        Assert.Equal("pixCode.R3", Thrown(() => PixCode.GetInfo("0")).Rule);
        string wrongCrc = code[..^4] + (code[^4..] == "0000" ? "FFFF" : "0000");
        BrasilInterfaceException crc = Thrown(() => PixCode.GetInfo(wrongCrc));
        Assert.Equal(ErrorKind.InvalidCheckDigit, crc.Kind);
        Assert.Equal("pixCode.R30", crc.Rule);
        BrasilInterfaceException nullFields = Thrown(() => PixCode.Build(null));
        Assert.Equal("pixCode.R34", nullFields.Rule);
        Assert.Equal("fields", nullFields.Field);
        Assert.Equal("pixCode.R34", Thrown(() => PixCode.Build(Fields() with { PixKey = null! })).Rule);
    }

    [Fact]
    public void PixCodeBuildRejectsNullAndBadFields()
    {
        Assert.Equal(ErrorKind.InvalidArgument, Thrown(() => PixCode.Build(null)).Kind);
        Assert.Equal(ErrorKind.InvalidArgument, Thrown(() => PixCode.Build(Fields() with { PixKey = "" })).Kind);
        Assert.Equal(ErrorKind.InvalidArgument, Thrown(() => PixCode.Build(Fields() with { PixKey = null! })).Kind);
        Assert.Equal(ErrorKind.InvalidArgument, Thrown(() => PixCode.Build(Fields() with { Description = "" })).Kind);
    }

    [Fact]
    public void PixCodeBuildRejectsATemplateOver99Characters()
    {
        PixCodeInput tooLong = Fields() with { PixKey = new string('k', 77), Description = new string('d', 72) };
        Assert.Equal(ErrorKind.InvalidArgument, Thrown(() => PixCode.Build(tooLong)).Kind);
    }

    [Fact]
    public void PixCodeBuildWritesTheOptionalFieldsWhenTheyAreSet()
    {
        string code = PixCode.Build(Fields() with { Amount = "10.00", Txid = "ABC", Description = "Pedido 1" });
        PixCodeInfo info = PixCode.GetInfo(code);
        Assert.Equal("10.00", info.Amount);
        Assert.Equal("ABC", info.Txid);
        Assert.Equal("Pedido 1", info.Description);
    }

    [Fact]
    public void PixCodeReadingRefusesBrokenLayouts()
    {
        string code = PixCode.Build(Fields());
        Assert.False(PixCode.IsValid(null));
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => PixCode.GetInfo("0")).Kind);
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => PixCode.GetInfo("0002016304ABCD")).Kind); // no merchant fields
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => PixCode.GetInfo("00020152040000")).Kind); // last field is not 63
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => PixCode.GetInfo(code.Replace("000201", "000202", StringComparison.Ordinal))).Kind);
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => PixCode.GetInfo(code.Replace("br.gov.bcb.pix", "br.gov.bcb.xyz", StringComparison.Ordinal))).Kind);
    }

    [Fact]
    public void PixTemplateNeedsAPixKeyOrAUrl()
    {
        string code = PixCode.Build(Fields());
        const string template = "0014br.gov.bcb.pix0117chave@exemplo.com";
        string tampered = code.Replace("2639" + template, "2618" + "0014br.gov.bcb.pix", StringComparison.Ordinal);
        Assert.NotEqual(code, tampered);
        Assert.False(PixCode.IsValid(tampered));
    }

    [Fact]
    public void BoletoTakesNullOptionsAsNotGiven()
    {
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => Boleto.GetInfo("1", null)).Kind);
        Assert.True(Boleto.IsValid(Boleto.Generate(null)));
    }

    [Fact]
    public void BuildNamesR34ForANullRequiredField() =>
        Assert.Equal("pixCode.R34", Thrown(() => PixCode.Build(Fields() with { MerchantCity = null! })).Rule);

    [Fact]
    public void AnAmountOfThirteenOrMoreCharactersIsR21() =>
        Assert.Equal("pixCode.R21", Thrown(() => PixCode.Build(Fields() with { Amount = "1234567890.123" })).Rule);

    private static PixCodeInput Fields() => new()
    {
        PixKey = "chave@exemplo.com",
        MerchantName = "Fulano de Tal",
        MerchantCity = "BRASILIA",
    };
}
