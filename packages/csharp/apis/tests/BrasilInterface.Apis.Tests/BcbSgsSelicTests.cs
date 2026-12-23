using Xunit;

namespace BrasilInterface.Apis.Tests;

/// <summary>The Selic series (bcbSgs.R11): series 11 with the rules of getSeries, and errors that name bcbSgs.selic.</summary>
public class BcbSgsSelicTests
{
    [Fact]
    public async Task SelicReadsSeries11AndKeepsTheValueText()
    {
        using var script = new Script(Script.Reply(200, "[{\"data\":\"02/01/2024\",\"valor\":\"0.043739\"}]"));
        IReadOnlyList<SeriesPoint> points = await BcbSgs.SelicAsync("2024-01-02", "2024-01-02", null, script.Http);
        Assert.Equal(new SeriesPoint("2024-01-02", "0.043739"), Assert.Single(points));
        Assert.Equal(
            "https://api.bcb.gov.br/dados/serie/bcdata.sgs.11/dados?formato=json&dataInicial=02/01/2024&dataFinal=02/01/2024",
            script.Uris[0]);
    }

    [Fact]
    public async Task ASelicErrorNamesSelic()
    {
        using var script = new Script();
        BrasilInterfaceApiException order = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.SelicAsync("2024-01-05", "2024-01-02", null, script.Http));
        Assert.Equal("bcbSgs.selic", order.Function);
        Assert.Equal(ApiErrorKind.InvalidArgument, order.Kind);

        BrasilInterfaceApiException day = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.SelicAsync("2024-02-30", "2024-03-31", null, script.Http));
        Assert.Equal("bcbSgs.selic", day.Function);
        Assert.Equal(ApiErrorKind.InvalidInput, day.Kind);
    }
}
