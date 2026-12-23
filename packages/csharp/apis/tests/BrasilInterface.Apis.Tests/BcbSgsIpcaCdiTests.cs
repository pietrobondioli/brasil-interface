using Xunit;

namespace BrasilInterface.Apis.Tests;

/// <summary>The IPCA and CDI series (bcbSgs.R12, R13): series 433 and 12 with the rules of getSeries, and errors that name their function.</summary>
public class BcbSgsIpcaCdiTests
{
    [Fact]
    public async Task IpcaReadsSeries433AndKeepsTheValueText()
    {
        using var script = new Script(Script.Reply(200, "[{\"data\":\"01/01/2024\",\"valor\":\"0.42\"},{\"data\":\"01/02/2024\",\"valor\":\"0.83\"}]"));
        IReadOnlyList<SeriesPoint> points = await BcbSgs.IpcaAsync("2024-01-01", "2024-02-29", null, script.Http);
        Assert.Equal([new SeriesPoint("2024-01-01", "0.42"), new SeriesPoint("2024-02-01", "0.83")], points);
        Assert.Equal(
            "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2024&dataFinal=29/02/2024",
            script.Uris[0]);
    }

    [Fact]
    public async Task CdiReadsSeries12AndKeepsTheValueText()
    {
        using var script = new Script(Script.Reply(200, "[{\"data\":\"02/01/2024\",\"valor\":\"0.043739\"}]"));
        IReadOnlyList<SeriesPoint> points = await BcbSgs.CdiAsync("2024-01-02", "2024-01-02", null, script.Http);
        Assert.Equal(new SeriesPoint("2024-01-02", "0.043739"), Assert.Single(points));
        Assert.Equal(
            "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial=02/01/2024&dataFinal=02/01/2024",
            script.Uris[0]);
    }

    [Fact]
    public async Task AnIpcaErrorNamesIpca()
    {
        using var script = new Script();
        BrasilInterfaceApiException order = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.IpcaAsync("2024-01-05", "2024-01-02", null, script.Http));
        Assert.Equal("bcbSgs.ipca", order.Function);
        Assert.Equal(ApiErrorKind.InvalidArgument, order.Kind);

        BrasilInterfaceApiException day = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.IpcaAsync("2024-02-30", "2024-03-31", null, script.Http));
        Assert.Equal("bcbSgs.ipca", day.Function);
        Assert.Equal(ApiErrorKind.InvalidInput, day.Kind);
    }

    [Fact]
    public async Task ACdiErrorNamesCdi()
    {
        using var script = new Script();
        BrasilInterfaceApiException order = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.CdiAsync("2024-01-05", "2024-01-02", null, script.Http));
        Assert.Equal("bcbSgs.cdi", order.Function);
        Assert.Equal(ApiErrorKind.InvalidArgument, order.Kind);

        BrasilInterfaceApiException day = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.CdiAsync("2024-02-30", "2024-03-31", null, script.Http));
        Assert.Equal("bcbSgs.cdi", day.Function);
        Assert.Equal(ApiErrorKind.InvalidInput, day.Kind);
    }
}
