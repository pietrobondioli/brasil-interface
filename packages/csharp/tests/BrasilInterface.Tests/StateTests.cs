using Xunit;

namespace BrasilInterface.Tests;

/// <summary>state: lookups by code and name, the time zones with the AM hold, the lists, and the region check.</summary>
public class StateTests
{
    private static readonly string[] Southeast = ["31", "32", "33", "35"];

    [Fact]
    public void GetByIbgeCodeFindsTheUfAfterTrimming()
    {
        Assert.Equal(new StateInfo("35", "SP", "São Paulo", "SE"), State.GetByIbgeCode("35"));
        Assert.Equal("DF", State.GetByIbgeCode(" 53 ")?.Uf);
    }

    [Theory]
    [InlineData("99")]
    [InlineData("3")]
    [InlineData("003")]
    [InlineData("SP")]
    [InlineData("1a1")]
    [InlineData("")]
    [InlineData(null)]
    public void GetByIbgeCodeGivesNoneForAKeyWithoutARow(string? code) => Assert.Null(State.GetByIbgeCode(code));

    [Fact]
    public void GetByIbgeCodeGivesNoneForAKeyOverTheCap() => Assert.Null(State.GetByIbgeCode(new string('1', 257)));

    [Fact]
    public void GetByIbgeCodeGivesNoneForACodeOverTheCapWithSpaces() => Assert.Null(State.GetByIbgeCode("35" + new string(' ', 300)));

    [Fact]
    public void GetNameByCodeGivesTheNameOrNone()
    {
        Assert.Equal("São Paulo", State.GetNameByCode("35"));
        Assert.Null(State.GetNameByCode("99"));
    }

    [Theory]
    [InlineData("Pará", "15")]
    [InlineData("sao  paulo", "35")]
    [InlineData("  São   Paulo ", "35")]
    [InlineData("Espirito Santo", "32")]
    public void GetCodeByNameIgnoresAccentsCaseAndSpacing(string name, string code) => Assert.Equal(code, State.GetCodeByName(name));

    [Theory]
    [InlineData("Par")]
    [InlineData("Fernando de Noronha")]
    [InlineData("   ")]
    [InlineData("")]
    [InlineData(null)]
    public void GetCodeByNameGivesNoneWithoutAnExactMatch(string? name) => Assert.Null(State.GetCodeByName(name));

    [Theory]
    [InlineData("AC", "-05:00")]
    [InlineData("DF", "-03:00")]
    [InlineData("MS", "-04:00")]
    [InlineData("sp", "-03:00")]
    public void GetTimezoneGivesTheOffsetOfTheUf(string uf, string offset) => Assert.Equal(offset, State.GetTimezone(uf));

    [Fact]
    public void GetTimezoneTrimsAUfOverTheCapWithSpaces() => Assert.Equal("-03:00", State.GetTimezone("SP" + new string(' ', 300)));

    [Fact]
    public void GetTimezoneRaisesUnsupportedForAm()
    {
        BrasilInterfaceException e = Assert.Throws<BrasilInterfaceException>(() => State.GetTimezone("AM"));
        Assert.Equal(ErrorKind.Unsupported, e.Kind);
        Assert.Equal("state.getTimezone", e.Function);
        Assert.Equal("state.R11", e.Rule);
    }

    [Theory]
    [InlineData("XX")]
    [InlineData("S")]
    [InlineData("")]
    [InlineData(null)]
    public void GetTimezoneRaisesInvalidArgumentNamingUfForAnUnknownUf(string? uf)
    {
        BrasilInterfaceException e = Assert.Throws<BrasilInterfaceException>(() => State.GetTimezone(uf));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("state.getTimezone", e.Function);
        Assert.Equal("state.R5", e.Rule);
        Assert.Equal("uf", e.Field);
    }

    [Theory]
    [InlineData("SP", "São Paulo")]
    [InlineData("DF", "Brasília")]
    [InlineData("AC", "Rio Branco")]
    [InlineData("AM", "Manaus")]
    public void GetCapitalGivesTheCapitalOfTheUf(string uf, string capital) => Assert.Equal(capital, State.GetCapital(uf));

    [Theory]
    [InlineData("XX")]
    [InlineData("S")]
    [InlineData("")]
    [InlineData(null)]
    public void GetCapitalRaisesInvalidArgumentNamingUfForAnUnknownUf(string? uf)
    {
        BrasilInterfaceException e = Assert.Throws<BrasilInterfaceException>(() => State.GetCapital(uf));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("state.getCapital", e.Function);
        Assert.Equal("state.R5", e.Rule);
        Assert.Equal("uf", e.Field);
    }

    [Fact]
    public void ListGivesTheTwentySevenUfsInCodeOrder()
    {
        IReadOnlyList<StateInfo> all = State.List();
        Assert.Equal(27, all.Count);
        Assert.Equal("11", all[0].IbgeCode);
        Assert.Equal("53", all[^1].IbgeCode);
    }

    [Fact]
    public void ListByRegionGivesTheUfsOfTheRegionInCodeOrder()
    {
        Assert.Equal(Southeast, State.ListByRegion("SE").Select(s => s.IbgeCode));
        Assert.Equal(7, State.ListByRegion(" n ").Count);
        Assert.DoesNotContain(State.ListByRegion("S"), s => s.Region != "S");
    }

    [Fact]
    public void ListByRegionTrimsARegionOverTheCapWithSpaces() => Assert.Equal(7, State.ListByRegion("N" + new string(' ', 300)).Count);

    [Theory]
    [InlineData("XX")]
    [InlineData("1")]
    [InlineData("n e")]
    [InlineData("")]
    [InlineData(null)]
    public void ListByRegionRaisesInvalidArgumentNamingRegionForAnUnknownRegion(string? region)
    {
        BrasilInterfaceException e = Assert.Throws<BrasilInterfaceException>(() => State.ListByRegion(region));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("region", e.Field);
        Assert.Equal("state.R6", e.Rule);
    }

    [Fact]
    public void GetRegionsGivesTheFiveRegionsByCode()
    {
        Assert.Equal(
            new[]
            {
                new RegionInfo("CO", "Centro-Oeste"),
                new RegionInfo("N", "Norte"),
                new RegionInfo("NE", "Nordeste"),
                new RegionInfo("S", "Sul"),
                new RegionInfo("SE", "Sudeste"),
            },
            State.GetRegions());
    }
}
