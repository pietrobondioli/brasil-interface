using Xunit;

// The tests that replace Http.Shared must not overlap, so the whole assembly runs one test at a time.
[assembly: CollectionBehavior(DisableTestParallelization = true)]

namespace BrasilInterface.Apis.Tests;

/// <summary>Each function without options calls its default host: a scripted transport stands in for the live one.</summary>
public class DefaultHostTests
{
    [Fact]
    public async Task EachFunctionWithoutOptionsCallsItsDefaultHost()
    {
        using var script = new Script(
            Script.Reply(200, "[]"),
            Script.Reply(200, "[]"),
            Script.Reply(200, "[]"),
            Script.Reply(200, "[]"),
            Script.Reply(200, "[]"),
            Script.Reply(200, "[]"));
        HttpClient original = Http.Shared;
        Http.Shared = script.Http;
        try
        {
            Assert.Empty(await Ibge.ListStatesAsync().ConfigureAwait(true));
            Assert.Empty(await Ibge.ListRegionsAsync().ConfigureAwait(true));
            Assert.Empty(await Ibge.ListMunicipalitiesAsync("SP").ConfigureAwait(true));
            Assert.Null(await Ibge.GetMunicipalityAsync("3550308").ConfigureAwait(true));
            Assert.Null(await Ibge.GetCnaeAsync("4929902").ConfigureAwait(true));
            Assert.Empty(await BcbSgs.GetSeriesAsync(433, "2024-01-01", "2024-01-01").ConfigureAwait(true));
        }
        finally
        {
            Http.Shared = original;
        }

        string[] expected =
        [
            "https://servicodados.ibge.gov.br/api/v1/localidades/estados",
            "https://servicodados.ibge.gov.br/api/v1/localidades/regioes",
            "https://servicodados.ibge.gov.br/api/v1/localidades/estados/SP/municipios",
            "https://servicodados.ibge.gov.br/api/v1/localidades/municipios/3550308",
            "https://servicodados.ibge.gov.br/api/v2/cnae/subclasses/4929902",
            "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2024&dataFinal=01/01/2024",
        ];
        Assert.Equal(expected, script.Uris);
    }

    [Fact]
    public async Task EachFunctionStopsWithCancellationWhenItsTokenIsCancelled()
    {
        using var script = new Script(Enumerable.Range(0, 12).Select(_ => Script.Hang()).ToArray());
        using var cancelled = new CancellationTokenSource();
        await cancelled.CancelAsync().ConfigureAwait(true);
        CancellationToken token = cancelled.Token;
        HttpClient original = Http.Shared;
        Http.Shared = script.Http;
        try
        {
            Func<Task>[] calls =
            [
                () => Ibge.ListStatesAsync(token),
                () => Ibge.ListStatesAsync(null, token),
                () => Ibge.ListRegionsAsync(token),
                () => Ibge.ListRegionsAsync(null, token),
                () => Ibge.ListMunicipalitiesAsync("SP", token),
                () => Ibge.ListMunicipalitiesAsync("SP", null, token),
                () => Ibge.GetMunicipalityAsync("3550308", token),
                () => Ibge.GetMunicipalityAsync("3550308", null, token),
                () => Ibge.GetCnaeAsync("4929902", token),
                () => Ibge.GetCnaeAsync("4929902", null, token),
                () => BcbSgs.GetSeriesAsync(433, "2024-01-01", "2024-01-01", token),
                () => BcbSgs.GetSeriesAsync(433, "2024-01-01", "2024-01-01", null, token),
            ];
            foreach (Func<Task> call in calls)
            {
                await Assert.ThrowsAnyAsync<OperationCanceledException>(call).ConfigureAwait(true);
            }
        }
        finally
        {
            Http.Shared = original;
        }
    }
}
