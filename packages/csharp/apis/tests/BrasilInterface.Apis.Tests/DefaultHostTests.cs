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

    [Fact]
    public async Task EachBcbSelicPtaxAndFocusFunctionWithoutOptionsCallsItsDefaultHost()
    {
        using var script = new Script(
            Script.Reply(200, "[]"),
            Script.Reply(200, "[]"),
            Script.Reply(200, "[]"),
            Script.Reply(200, "{\"value\":[]}"),
            Script.Reply(200, "{\"value\":[]}"));
        HttpClient original = Http.Shared;
        Http.Shared = script.Http;
        try
        {
            Assert.Empty(await BcbSgs.SelicAsync("2024-01-02", "2024-01-02").ConfigureAwait(true));
            Assert.Empty(await BcbSgs.IpcaAsync("2024-01-02", "2024-01-02").ConfigureAwait(true));
            Assert.Empty(await BcbSgs.CdiAsync("2024-01-02", "2024-01-02").ConfigureAwait(true));
            Assert.Null(await BcbPtax.GetRateAsync("USD", "2024-03-15").ConfigureAwait(true));
            Assert.Empty(await BcbFocus.GetExpectationsAsync("IPCA").ConfigureAwait(true));
        }
        finally
        {
            Http.Shared = original;
        }

        string[] expected =
        [
            "https://api.bcb.gov.br/dados/serie/bcdata.sgs.11/dados?formato=json&dataInicial=02/01/2024&dataFinal=02/01/2024",
            "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=02/01/2024&dataFinal=02/01/2024",
            "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial=02/01/2024&dataFinal=02/01/2024",
            "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)?@moeda='USD'&@dataCotacao='03-15-2024'&$format=json",
            "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?$filter=Indicador%20eq%20%27IPCA%27&$orderby=Data%20desc,DataReferencia%20desc&$format=json",
        ];
        Assert.Equal(expected, script.Uris);
    }

    [Fact]
    public async Task EachBcbSelicPtaxAndFocusFunctionStopsWithCancellationWhenItsTokenIsCancelled()
    {
        using var script = new Script(Enumerable.Range(0, 10).Select(_ => Script.Hang()).ToArray());
        using var cancelled = new CancellationTokenSource();
        await cancelled.CancelAsync().ConfigureAwait(true);
        CancellationToken token = cancelled.Token;
        HttpClient original = Http.Shared;
        Http.Shared = script.Http;
        try
        {
            Func<Task>[] calls =
            [
                () => BcbSgs.SelicAsync("2024-01-02", "2024-01-02", token),
                () => BcbSgs.SelicAsync("2024-01-02", "2024-01-02", null, token),
                () => BcbSgs.IpcaAsync("2024-01-02", "2024-01-02", token),
                () => BcbSgs.IpcaAsync("2024-01-02", "2024-01-02", null, token),
                () => BcbSgs.CdiAsync("2024-01-02", "2024-01-02", token),
                () => BcbSgs.CdiAsync("2024-01-02", "2024-01-02", null, token),
                () => BcbPtax.GetRateAsync("USD", "2024-03-15", token),
                () => BcbPtax.GetRateAsync("USD", "2024-03-15", null, token),
                () => BcbFocus.GetExpectationsAsync("IPCA", token),
                () => BcbFocus.GetExpectationsAsync("IPCA", null, token),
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

    [Fact]
    public async Task EachBrasilApiAndCepFunctionWithoutOptionsCallsItsDefaultHost()
    {
        using var script = new Script(
            Script.Reply(200, """{"cnpj":"00344163000191","razao_social":"","nome_fantasia":"","descricao_situacao_cadastral":"","data_inicio_atividade":null,"municipio":"","uf":"","cep":"70000000"}"""),
            Script.Reply(200, "[]"),
            Script.Reply(200, """{"state":"SP","cities":[]}"""),
            Script.Reply(200, "[]"),
            Script.Reply(200, "[]"),
            Script.Reply(200, """{"isbn":"9788535902778","title":"","subtitle":null,"authors":[],"publisher":null,"year":null}"""),
            Script.Reply(200, """{"codigo":"84713012","descricao":"","data_inicio":"","data_fim":""}"""),
            Script.Reply(200, "[]"),
            Script.Reply(200, """{"fqdn":"exemplo.com.br","status":"AVAILABLE"}"""),
            Script.Reply(200, "[]"),
            Script.Reply(200, """{"cidade":"","estado":"","atualizado_em":"","clima":[]}"""),
            Script.Reply(200, "[]"),
            Script.Reply(200, """{"cep":"01001-000","logradouro":"Praça da Sé","bairro":"Sé","localidade":"São Paulo","uf":"SP"}"""));
        HttpClient original = Http.Shared;
        Http.Shared = script.Http;
        try
        {
            await BrasilApi.CnpjAsync("00344163000191").ConfigureAwait(true);
            await BrasilApi.BanksAsync().ConfigureAwait(true);
            await BrasilApi.DddAsync("11").ConfigureAwait(true);
            await BrasilApi.HolidaysAsync(2026).ConfigureAwait(true);
            await BrasilApi.FipeAsync().ConfigureAwait(true);
            await BrasilApi.IsbnAsync("9788535902778").ConfigureAwait(true);
            await BrasilApi.NcmAsync("84713012").ConfigureAwait(true);
            await BrasilApi.PixParticipantsAsync().ConfigureAwait(true);
            await BrasilApi.RegistroBrAvailabilityAsync("exemplo.com.br").ConfigureAwait(true);
            await BrasilApi.RatesAsync().ConfigureAwait(true);
            await BrasilApi.CptecAsync(244).ConfigureAwait(true);
            await Cep.GetInfoByAddressAsync("SP", "Sao Paulo", "Paulista").ConfigureAwait(true);
            await Cep.GetAddressInfoAsync("01001000").ConfigureAwait(true);
        }
        finally
        {
            Http.Shared = original;
        }

        string[] expected =
        [
            "https://brasilapi.com.br/api/cnpj/v1/00344163000191",
            "https://brasilapi.com.br/api/banks/v1",
            "https://brasilapi.com.br/api/ddd/v1/11",
            "https://brasilapi.com.br/api/feriados/v1/2026",
            "https://brasilapi.com.br/api/fipe/marcas/v1",
            "https://brasilapi.com.br/api/isbn/v1/9788535902778",
            "https://brasilapi.com.br/api/ncm/v1/84713012",
            "https://brasilapi.com.br/api/pix/v1/participants",
            "https://brasilapi.com.br/api/registrobr/v1/exemplo.com.br",
            "https://brasilapi.com.br/api/taxas/v1",
            "https://brasilapi.com.br/api/cptec/v1/clima/previsao/244",
            "https://viacep.com.br/ws/SP/Sao%20Paulo/Paulista/json/",
            "https://viacep.com.br/ws/01001000/json/",
        ];
        Assert.Equal(expected, script.Uris);
    }

    [Fact]
    public async Task EachBrasilApiAndCepFunctionStopsWithCancellationWhenItsTokenIsCancelled()
    {
        using var script = new Script(Enumerable.Range(0, 26).Select(_ => Script.Hang()).ToArray());
        using var cancelled = new CancellationTokenSource();
        await cancelled.CancelAsync().ConfigureAwait(true);
        CancellationToken token = cancelled.Token;
        HttpClient original = Http.Shared;
        Http.Shared = script.Http;
        try
        {
            Func<Task>[] calls =
            [
                () => BrasilApi.CnpjAsync("00344163000191", token),
                () => BrasilApi.CnpjAsync("00344163000191", null, token),
                () => BrasilApi.BanksAsync(token),
                () => BrasilApi.BanksAsync(null, token),
                () => BrasilApi.DddAsync("11", token),
                () => BrasilApi.DddAsync("11", null, token),
                () => BrasilApi.HolidaysAsync(2026, token),
                () => BrasilApi.HolidaysAsync(2026, null, token),
                () => BrasilApi.FipeAsync(token),
                () => BrasilApi.FipeAsync(null, token),
                () => BrasilApi.IsbnAsync("9788535902778", token),
                () => BrasilApi.IsbnAsync("9788535902778", null, token),
                () => BrasilApi.NcmAsync("84713012", token),
                () => BrasilApi.NcmAsync("84713012", null, token),
                () => BrasilApi.PixParticipantsAsync(token),
                () => BrasilApi.PixParticipantsAsync(null, token),
                () => BrasilApi.RegistroBrAvailabilityAsync("exemplo.com.br", token),
                () => BrasilApi.RegistroBrAvailabilityAsync("exemplo.com.br", null, token),
                () => BrasilApi.RatesAsync(token),
                () => BrasilApi.RatesAsync(null, token),
                () => BrasilApi.CptecAsync(244, token),
                () => BrasilApi.CptecAsync(244, null, token),
                () => Cep.GetInfoByAddressAsync("SP", "Sao Paulo", "Paulista", token),
                () => Cep.GetInfoByAddressAsync("SP", "Sao Paulo", "Paulista", null, token),
                () => Cep.GetAddressInfoAsync("01001000", token),
                () => Cep.GetAddressInfoAsync("01001000", null, token),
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
