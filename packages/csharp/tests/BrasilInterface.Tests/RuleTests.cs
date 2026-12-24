using System.Globalization;
using System.Linq;
using Xunit;

namespace BrasilInterface.Tests;

/// <summary>Rule behaviour the spec cases do not reach: boundaries, tie-breaks, accent folding, null options and Pix tampering.</summary>
public class RuleTests
{
    [Fact]
    public void TheYearBoundsTheUfHoldAndTheNationalScopeNameTheirRules()
    {
        Assert.Equal("date.R16", Thrown(() => BrDate.GetHolidays(0)).Rule);
        Assert.Contains(BrDate.GetHolidays(1), h => h.Date == "0001-01-01");
        Assert.True(BrDate.IsHoliday("0001-01-01"));
        Assert.Equal(BrDate.DifferenceInBusinessDays("2026-12-23", "2026-12-28"), BrDate.DifferenceInBusinessDays("2026-12-23", "2026-12-28", null));
        Assert.Contains(BrDate.GetHolidays(2026), h => h.Date == "2026-12-25" && h.Scope == "BR");

        BrasilInterfaceException hold = Thrown(() => BrDate.IsHoliday("2026-12-25", new BrDate.IsHolidayOptions { Uf = "ES" }));
        Assert.Equal(ErrorKind.Unsupported, hold.Kind);
        Assert.Equal("date.R7", hold.Rule);
    }

    [Fact]
    public void BusinessDayFunctionsTreatNullOptionsAsAbsentAndNameTheirRules()
    {
        Assert.Equal(BrDate.IsBusinessDay("2026-12-23"), BrDate.IsBusinessDay("2026-12-23", null));
        Assert.Equal(BrDate.AddBusinessDays("2026-12-23", 1), BrDate.AddBusinessDays("2026-12-23", 1, null));
        Assert.Equal(BrDate.SubBusinessDays("2026-12-23", 1), BrDate.SubBusinessDays("2026-12-23", 1, null));

        Assert.Equal("date.R2", Thrown(() => BrDate.AddBusinessDays("2026-02-30", 1)).Rule);
        Assert.Equal("date.R18", Thrown(() => BrDate.AddBusinessDays("9999-12-31", 1)).Rule);
        Assert.Equal("date.R19", Thrown(() => BrDate.SubBusinessDays("0001-01-01", 1)).Rule);
    }

    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    // Good Friday, two days before the Easter of published tables, over several centuries.
    [Theory]
    [InlineData("1818-03-20")]
    [InlineData("1886-04-23")]
    [InlineData("1943-04-23")]
    [InlineData("1954-04-16")]
    [InlineData("1981-04-17")]
    [InlineData("2008-03-21")]
    [InlineData("2016-03-25")]
    [InlineData("2038-04-23")]
    [InlineData("2049-04-16")]
    [InlineData("2076-04-17")]
    [InlineData("2100-03-26")]
    [InlineData("2285-03-20")]
    public void GoodFridayIsTwoDaysBeforeEaster(string day)
    {
        int year = int.Parse(day[..4], CultureInfo.InvariantCulture);
        Assert.Single(BrDate.GetHolidays(year), h => h.Date == day && h.Name == "Sexta-feira Santa");
        Assert.True(BrDate.IsHoliday(day));
    }

    [Fact]
    public void YearOneAndYear9999HaveHolidaysAndTheYearsBeyondAreInvalid()
    {
        Assert.True(BrDate.IsHoliday("0001-01-01"));
        Assert.NotEmpty(BrDate.GetHolidays(9999));
        foreach (long year in new long[] { 0, 10000 })
        {
            BrasilInterfaceException error = Thrown(() => BrDate.GetHolidays(year));
            Assert.Equal(ErrorKind.InvalidArgument, error.Kind);
            Assert.Equal("year", error.Field);
        }
    }

    [Fact]
    public void HolidaysOfOneDayOrderByScope()
    {
        string[] scopes = BrDate.GetHolidays(2026, new BrDate.GetHolidaysOptions { Uf = "DF" })
            .Where(h => h.Date == "2026-04-21")
            .Select(h => h.Scope)
            .ToArray();
        Assert.Equal(["BR", "DF"], scopes);
    }

    [Fact]
    public void AHolidayOnTheLastDayOfAMonthIsFound()
    {
        Assert.True(BrDate.IsHoliday("2026-11-30", new BrDate.IsHolidayOptions { Uf = "DF" }));
    }

    [Fact]
    public void ANullOptionsObjectIsNotGiven()
    {
        Assert.NotNull(Cpf.Generate(null));
        Assert.NotNull(Pis.Generate(null));
        Assert.False(Ie.IsValid("1", "SP", null));
        Assert.False(VoterId.IsValid("1", null));
        Assert.True(BrDate.IsHoliday("2026-01-01", null));
        Assert.NotEmpty(BrDate.GetHolidays(2026, null));
    }

    [Fact]
    public void CpfFormatCountsCodePointsAndTakesSpacesAroundTheValue()
    {
        Assert.Equal("172.868.097-25", Cpf.Format(new string(' ', 245) + "17286809725"));
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => Cpf.Format(new string(' ', 246) + "17286809725")).Kind);
    }

    [Fact]
    public void ALetterInFrontOfACpfIsNotAccepted()
    {
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => Cpf.Format("a2998224725")).Kind);
    }

    [Theory]
    [InlineData("Espigao D'Oeste", "RO", "1100098")]
    [InlineData("Presidente Medici", "RO", "1100254")]
    [InlineData("Alto Paraiso", "RO", "1100403")]
    [InlineData("Campo Novo de Rondonia", "RO", "1100700")]
    [InlineData("Teixeiropolis", "RO", "1101559")]
    [InlineData("Santo Antonio do Ica", "AM", "1303700")]
    [InlineData("Agua Azul do Norte", "PA", "1500347")]
    [InlineData("Augusto Correa", "PA", "1500909")]
    [InlineData("Obidos", "PA", "1505106")]
    [InlineData("Pracuuba", "AP", "1600550")]
    [InlineData("Matoes", "MA", "2106607")]
    [InlineData("Cachoeira dos Indios", "PB", "2503308")]
    [InlineData("Erico Cardoso", "BA", "2900504")]
    [InlineData("Angulo", "PR", "4101150")]
    [InlineData("Lauro Muller", "SC", "4209607")]
    [InlineData("Zé Doca", "MA", "2114007")]
    [InlineData("ze doca", "MA", "2114007")]
    public void MunicipalityNamesFoldAccentsAndLowerCaseZ(string name, string uf, string code)
    {
        Assert.Equal(code, Municipality.GetCodeByName(name, uf));
    }

    [Fact]
    public void AMunicipalityCodeWithALetterIsNone()
    {
        Assert.Null(Municipality.GetByCode("3550308e"));
        Assert.NotNull(Municipality.GetByCode("3550308"));
    }

    [Theory]
    [InlineData("0.00", "zero reais")]
    [InlineData("1.00", "um real")]
    [InlineData("2.00", "dois reais")]
    [InlineData("3.00", "três reais")]
    [InlineData("4.00", "quatro reais")]
    [InlineData("5.00", "cinco reais")]
    [InlineData("6.00", "seis reais")]
    [InlineData("7.00", "sete reais")]
    [InlineData("8.00", "oito reais")]
    [InlineData("9.00", "nove reais")]
    [InlineData("10.00", "dez reais")]
    [InlineData("11.00", "onze reais")]
    [InlineData("12.00", "doze reais")]
    [InlineData("13.00", "treze reais")]
    [InlineData("14.00", "quatorze reais")]
    [InlineData("15.00", "quinze reais")]
    [InlineData("16.00", "dezesseis reais")]
    [InlineData("17.00", "dezessete reais")]
    [InlineData("18.00", "dezoito reais")]
    [InlineData("19.00", "dezenove reais")]
    [InlineData("20.00", "vinte reais")]
    [InlineData("21.00", "vinte e um reais")]
    [InlineData("30.00", "trinta reais")]
    [InlineData("40.00", "quarenta reais")]
    [InlineData("50.00", "cinquenta reais")]
    [InlineData("60.00", "sessenta reais")]
    [InlineData("70.00", "setenta reais")]
    [InlineData("80.00", "oitenta reais")]
    [InlineData("90.00", "noventa reais")]
    [InlineData("99.00", "noventa e nove reais")]
    [InlineData("100.00", "cem reais")]
    [InlineData("101.00", "cento e um reais")]
    [InlineData("111.00", "cento e onze reais")]
    [InlineData("114.00", "cento e quatorze reais")]
    [InlineData("200.00", "duzentos reais")]
    [InlineData("300.00", "trezentos reais")]
    [InlineData("400.00", "quatrocentos reais")]
    [InlineData("500.00", "quinhentos reais")]
    [InlineData("600.00", "seiscentos reais")]
    [InlineData("700.00", "setecentos reais")]
    [InlineData("800.00", "oitocentos reais")]
    [InlineData("900.00", "novecentos reais")]
    [InlineData("999.00", "novecentos e noventa e nove reais")]
    [InlineData("1000.00", "mil reais")]
    [InlineData("1001.00", "mil e um reais")]
    [InlineData("1100.00", "mil e cem reais")]
    [InlineData("2000.00", "dois mil reais")]
    [InlineData("1000000.00", "um milhão de reais")]
    [InlineData("2000000.00", "dois milhões de reais")]
    [InlineData("1000000000.00", "um bilhão de reais")]
    [InlineData("999999999999.00", "novecentos e noventa e nove bilhões novecentos e noventa e nove milhões novecentos e noventa e nove mil novecentos e noventa e nove reais")]
    public void ConvertToWordsNamesEveryWord(string value, string words)
    {
        Assert.Equal(words, Currency.ConvertToWords(value));
    }

    [Fact]
    public void FourteenFollowsTheOption()
    {
        Assert.Equal("catorze reais", Currency.ConvertToWords("14.00", new Currency.ConvertToWordsOptions { Fourteen = Fourteen.Catorze }));
        Assert.Equal("quatorze reais", Currency.ConvertToWords("14.00", new Currency.ConvertToWordsOptions { Fourteen = Fourteen.Quatorze }));
    }

    [Fact]
    public void PixCodeRootFieldsAreCheckedUnderAValidCrc()
    {
        string body = PixCode.Build(PixFields())[..^4];
        Assert.True(PixCode.IsValid(Sign(body)));
        (string was, string now)[] tampers =
        [
            ("000201", "000202"),
            ("52040000", "5204ABCD"),
            ("5303986", "5303840"),
            ("5802BR", "5802US"),
            ("5913Fulano de Tal", "5926Fulano de Tal ABCDEFGHIJKL"),
            ("6008BRASILIA", "6016BRASILIAXXXXXXXX"),
            ("62070503***", "6230" + new string('A', 30)),
            ("2639" + "0014br.gov.bcb.pix0117chave@exemplo.com", "2622" + "0014br.gov.bcb.pix0100"),
        ];
        foreach ((string was, string now) in tampers)
        {
            Assert.Contains(was, body, StringComparison.Ordinal);
            Assert.False(PixCode.IsValid(Sign(body.Replace(was, now, StringComparison.Ordinal))), now);
        }
    }

    [Fact]
    public void PixCodeAmountAndDescriptionAreCheckedUnderAValidCrc()
    {
        string body = PixCode.Build(PixFields() with { Amount = "10.00", Description = "Pedido 1" })[..^4];
        Assert.True(PixCode.IsValid(Sign(body)));
        Assert.False(PixCode.IsValid(Sign(body.Replace("540510.00", "540610.000", StringComparison.Ordinal))));
        Assert.False(PixCode.IsValid(Sign(body.Replace("0208Pedido 1", "0200", StringComparison.Ordinal))));
    }

    [Theory]
    [InlineData("pixKey")]
    [InlineData("merchantName")]
    [InlineData("merchantCity")]
    [InlineData("amount")]
    [InlineData("txid")]
    [InlineData("description")]
    public void PixCodeBuildNamesTheFieldThatIsWrong(string field)
    {
        PixCodeInput good = PixFields() with { Amount = "10.00", Txid = "ABC", Description = "Pedido 1" };
        PixCodeInput bad = field switch
        {
            "pixKey" => good with { PixKey = "" },
            "merchantName" => good with { MerchantName = "" },
            "merchantCity" => good with { MerchantCity = "" },
            "amount" => good with { Amount = "1.234" },
            "txid" => good with { Txid = "" },
            _ => good with { Description = "" },
        };
        BrasilInterfaceException error = Thrown(() => PixCode.Build(bad));
        Assert.Equal(ErrorKind.InvalidArgument, error.Kind);
        Assert.Equal(field, error.Field);
    }

    [Theory]
    [MemberData(nameof(BrokenPixCodes))]
    public void PixCodeReadingNamesTheRuleEachBrokenCodeBreaks(string code, string rule)
    {
        Assert.Equal(rule, Thrown(() => PixCode.GetInfo(code)).Rule);
    }

    public static TheoryData<string, string> BrokenPixCodes()
    {
        string pix = Tlv("00", "br.gov.bcb.pix") + Tlv("01", "chave@exemplo.com");
        string good = Tlv("00", "01") + Tlv("26", pix) + "52040000" + "5303986" + "5802BR" + "5913Fulano de Tal" + "6008BRASILIA" + "62070503***";
        string WithTemplate(string template) => good.Replace(Tlv("26", pix), Tlv("26", template), StringComparison.Ordinal);
        string Code(string body) => Sign(body + "6304");
        return new TheoryData<string, string>
        {
            { "0000", "pixCode.R6" },
            { Code(good.Replace("Fulano", "Fulanó", StringComparison.Ordinal)), "pixCode.R2" },
            { Code(good.Replace(Tlv("26", pix), Tlv("26", "abc"), StringComparison.Ordinal)), "pixCode.R4" },
            { Code(good + "5802BR"), "pixCode.R5" },
            { Code(good.Replace("000201", "000202", StringComparison.Ordinal)), "pixCode.R6" },
            { Code(good.Replace("5303986", string.Empty, StringComparison.Ordinal)), "pixCode.R7" },
            { good + "6304ABCD9900", "pixCode.R8" },
            { good + "6304ZZZZ", "pixCode.R9" },
            { good + "6304abcd", "pixCode.R10" },
            { Code(WithTemplate(Tlv("01", "chave@exemplo.com"))), "pixCode.R11" },
            { Code(good + Tlv("27", pix)), "pixCode.R12" },
            { Code(WithTemplate(Tlv("00", "br.gov.bcb.pix"))), "pixCode.R13" },
            { Code(WithTemplate(Tlv("00", "br.gov.bcb.pix") + Tlv("01", string.Empty))), "pixCode.R14" },
            { Code(WithTemplate(Tlv("00", "br.gov.bcb.pix") + Tlv("01", "chave@exemplo.com") + Tlv("02", string.Empty))), "pixCode.R15" },
            { Code(WithTemplate(Tlv("00", "br.gov.bcb.pix") + Tlv("25", "https://exemplo.com"))), "pixCode.R17" },
            { Code(good.Replace("62070503***", Tlv("62", Tlv("05", new string('A', 30))), StringComparison.Ordinal)), "pixCode.R18" },
            { Code(good.Replace("62070503***", Tlv("62", Tlv("05", string.Empty)), StringComparison.Ordinal)), "pixCode.R18" },
            { Code(good + Tlv("54", "1234567890.123")), "pixCode.R21" },
            { Code(good + Tlv("54", "+1.5")), "pixCode.R22" },
            { Code(good.Replace("5303986", "5303840", StringComparison.Ordinal)), "pixCode.R23" },
            { Code(good.Replace("5913Fulano de Tal", "5926" + new string('F', 26), StringComparison.Ordinal)), "pixCode.R24" },
            { Code(good.Replace("6008BRASILIA", "6016BRASILIAXXXXXXXX", StringComparison.Ordinal)), "pixCode.R25" },
            { Code(good + "6100"), "pixCode.R26" },
            { Code(good + "0103123"), "pixCode.R27" },
            { Code(WithTemplate(pix + Tlv("01", "outro@exemplo.com"))), "pixCode.R35" },
            { Code(good.Replace("5303986", "5303840", StringComparison.Ordinal) + Tlv("54", "abc")), "pixCode.R21" },
            { Code(WithTemplate(Tlv("00", "br.gov.bcb.pix")) + Tlv("54", "abc")), "pixCode.R13" },
            { Code(good.Replace("000201", string.Empty, StringComparison.Ordinal)), "pixCode.R7" },
            { Code(good.Replace("5303986", string.Empty, StringComparison.Ordinal) + Tlv("54", "abc")), "pixCode.R7" },
        };
    }

    [Fact]
    public void PixCodeReadingNamesTheRuleForNullAndLongText()
    {
        Assert.Equal("pixCode.R1", Thrown(() => PixCode.GetInfo(null)).Rule);
        Assert.Equal("pixCode.R1", Thrown(() => PixCode.GetInfo(new string('a', 513))).Rule);
    }

    [Fact]
    public void PixCodeBuildNamesTheRuleOfEachBadField()
    {
        PixCodeInput good = PixFields() with { Amount = "10.00", Txid = "ABC", Description = "Pedido 1" };
        Assert.Equal("pixCode.R2", Thrown(() => PixCode.Build(good with { MerchantName = "Ação" })).Rule);
        Assert.Equal("pixCode.R2", Thrown(() => PixCode.Build(good with { MerchantCity = "São Paulo" })).Rule);
        Assert.Equal("pixCode.R2", Thrown(() => PixCode.Build(good with { Description = "Pedido ç" })).Rule);
        Assert.Equal("pixCode.R24", Thrown(() => PixCode.Build(good with { MerchantName = new string('A', 26) })).Rule);
        Assert.Equal("pixCode.R25", Thrown(() => PixCode.Build(good with { MerchantCity = new string('A', 16) })).Rule);
        Assert.Equal("pixCode.R15", Thrown(() => PixCode.Build(good with { Description = new string('d', 73) })).Rule);
        Assert.Equal("pixCode.R20", Thrown(() => PixCode.Build(good with { Txid = "a-b" })).Rule);
        Assert.Equal("pixCode.R21", Thrown(() => PixCode.Build(good with { Amount = "abc" })).Rule);
        Assert.Equal("pixCode.R22", Thrown(() => PixCode.Build(good with { Amount = "+123456789012" })).Rule);
        Assert.Equal("pixCode.R16", Thrown(() => PixCode.Build(good with { PixKey = new string('k', 77), Description = new string('d', 72) })).Rule);
    }

    [Fact]
    public void PixCodeTxidOf25CharactersIsTheLimitAndStaysInTheCode()
    {
        string code = PixCode.Build(PixFields() with { Txid = new string('A', 25) });
        Assert.Equal(new string('A', 25), PixCode.GetInfo(code).Txid);
    }

    private static string Tlv(string id, string value) => id + value.Length.ToString("00", CultureInfo.InvariantCulture) + value;

    /// <summary>The CRC-16/CCITT-FALSE of a payload, written out here so the tests do not reuse the library's own.</summary>
    private static string Sign(string body)
    {
        int crc = 0xFFFF;
        foreach (char c in body)
        {
            crc ^= c << 8;
            for (int bit = 0; bit < 8; bit++)
            {
                crc = (crc & 0x8000) != 0 ? ((crc << 1) ^ 0x1021) & 0xFFFF : (crc << 1) & 0xFFFF;
            }
        }

        return body + crc.ToString("X4", CultureInfo.InvariantCulture);
    }

    private static PixCodeInput PixFields() => new()
    {
        PixKey = "chave@exemplo.com",
        MerchantName = "Fulano de Tal",
        MerchantCity = "BRASILIA",
    };
}
