using Xunit;

namespace BrasilInterface.Tests;

/// <summary>bank: the lookups by code and ISPB, the null code, Sim as true, and the list in ISPB order.</summary>
public class BankTests
{
    [Fact]
    public void GetByCodeFindsTheParticipantAfterTrimming()
    {
        Assert.Equal(
            new BankInfo("00000000", "BCO DO BRASIL S.A.", "001", true, "RSFN", "Banco do Brasil S.A.", "2002-04-22"),
            Bank.GetByCode("001"));
        Assert.Equal("60701190", Bank.GetByCode(" 341 ")?.Ispb);
        Assert.Equal("CAIXA ECONOMICA FEDERAL", Bank.GetByCode("104")?.ShortName);
    }

    [Fact]
    public void GetByIspbFindsTheParticipantWithNoCodeAsNull()
    {
        Assert.Equal("001", Bank.GetByIspb("00000000")?.Code);
        BankInfo? bacen = Bank.GetByIspb("00038166");
        Assert.NotNull(bacen);
        Assert.Equal(("Bacen", (string?)null, false), (bacen.ShortName, bacen.Code, bacen.ParticipatesInCompe));
        Assert.Equal("Balcão B3", Bank.GetByIspb(" 28719664 ")?.ShortName);
    }

    [Theory]
    [InlineData("000")]
    [InlineData("0")]
    [InlineData("01")]
    [InlineData("n/a")]
    [InlineData("")]
    [InlineData("\uFF11\uFF12\uFF13")]
    [InlineData(null)]
    public void GetByCodeGivesNullForAnAbsentOrMalformedKey(string? key) => Assert.Null(Bank.GetByCode(key));

    [Fact]
    public void GetByCodeGivesNullForAKeyOverTheCap() => Assert.Null(Bank.GetByCode(new string('0', 257)));

    [Theory]
    [InlineData("99999999")]
    [InlineData("0000000")]
    [InlineData("0000000a")]
    [InlineData("")]
    [InlineData(null)]
    public void GetByIspbGivesNullForAnAbsentOrMalformedKey(string? key) => Assert.Null(Bank.GetByIspb(key));

    [Fact]
    public void ListGivesTheParticipantsInAscendingIspbOrder()
    {
        IReadOnlyList<BankInfo> everyone = Bank.List();
        Assert.Equal(474, everyone.Count);
        Assert.Equal("00000000", everyone[0].Ispb);
        for (int i = 1; i < everyone.Count; i++)
        {
            Assert.True(string.CompareOrdinal(everyone[i - 1].Ispb, everyone[i].Ispb) < 0);
        }
    }
}
