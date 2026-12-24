using Xunit;

namespace BrasilInterface.Apis.Tests;

/// <summary>Argument checks and the series range: the code, the ten-year windows, the ISO date and the UF list (C-NORM-9, bcbSgs.R1 to R3).</summary>
public class ArgumentTests
{
    [Fact]
    public async Task TheSeriesAndTheRangeErrorsNameTheirFieldAndRule()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.GetSeriesAsync(0, "2024-01-01", "2024-01-01", null, script.Http));
        Assert.Equal("code", error.Field);
        Assert.Equal("bcbSgs.R1", error.Rule);

        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.GetSeriesAsync(433, "2024-02-01", "2024-01-01", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("startDate", error.Field);
        Assert.Equal("bcbSgs.R2", error.Rule);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task AnUnknownUfAndAMalformedCodeNameTheirFieldAndRule()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListMunicipalitiesAsync("XX", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("uf", error.Field);
        Assert.Equal("C-NORM-9", error.Rule);

        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.GetMunicipalityAsync("123456", null, script.Http));
        Assert.Equal("code", error.Field);
        Assert.Equal("ibge.R2", error.Rule);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task AnIbgeCodeOver256CodePointsNamesItsFieldAndRule()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.GetMunicipalityAsync(new string('1', 257), null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal(("code", "ibge.R2"), (error.Field, error.Rule));
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task TheSeriesCodeIsFromOneToTheLargestSafeInteger()
    {
        using var script = new Script(Script.Reply(200, "[]"), Script.Reply(200, "[]"));
        await BcbSgs.GetSeriesAsync(1, "2024-01-01", "2024-01-01", null, script.Http);
        await BcbSgs.GetSeriesAsync(9007199254740991, "2024-01-01", "2024-01-01", null, script.Http);
        Assert.Contains("/bcdata.sgs.1/", script.Uris[0], StringComparison.Ordinal);
        Assert.Contains("/bcdata.sgs.9007199254740991/", script.Uris[1], StringComparison.Ordinal);
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.GetSeriesAsync(9007199254740992, "2024-01-01", "2024-01-01", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal(2, script.Uris.Count);
    }

    [Fact]
    public async Task ARangeThatEndsOnTheLastDayOfItsWindowIsOneWindow()
    {
        using var script = new Script(Script.Reply(200, "[]"));
        await BcbSgs.GetSeriesAsync(433, "2010-01-01", "2019-12-31", null, script.Http);
        Assert.Single(script.Uris);
        Assert.EndsWith("dataInicial=01/01/2010&dataFinal=31/12/2019", script.Uris[0], StringComparison.Ordinal);
    }

    [Fact]
    public async Task AWindowThatStartsInTheDecadeBeforeYear9999EndsAtTheLastDay()
    {
        using var script = new Script(Script.Reply(200, "[]"), Script.Reply(200, "[]"));
        await BcbSgs.GetSeriesAsync(433, "9989-01-01", "9999-12-31", null, script.Http);
        Assert.Equal(2, script.Uris.Count);
        Assert.EndsWith("dataInicial=01/01/9999&dataFinal=31/12/9999", script.Uris[1], StringComparison.Ordinal);
    }

    [Theory]
    [InlineData("2024-1-01")]
    [InlineData("2024-01-1")]
    [InlineData("24-01-01")]
    [InlineData("12345-01-01")]
    [InlineData("2024-01-01T00:00")]
    [InlineData(" 2024-01-01")]
    public async Task ADateThatIsNotTheIsoFormIsInvalidInput(string date)
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.GetSeriesAsync(433, date, "2024-01-01", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("bcbSgs.R2", error.Rule);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task AnIdAsTheLargestSafeIntegerIsItsText()
    {
        using var script = new Script(Script.Reply(200, """[{"id":9007199254740991,"sigla":"SP","nome":"x","regiao":{"id":3,"sigla":"SE","nome":"y"}}]"""));
        IReadOnlyList<State> states = await Ibge.ListStatesAsync(null, script.Http);
        Assert.Equal("9007199254740991", states[0].IbgeCode);
    }

    [Fact]
    public async Task EveryUfCodeIsAccepted()
    {
        string[] ufs =
        [
            "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI",
            "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
        ];
        foreach (string uf in ufs)
        {
            using var script = new Script(Script.Reply(200, "[]"));
            Assert.Empty(await Ibge.ListMunicipalitiesAsync(uf, null, script.Http));
            Assert.EndsWith($"/estados/{uf}/municipios", script.Uris[0], StringComparison.Ordinal);
        }
    }
}
