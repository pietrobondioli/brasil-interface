using System.Net.Http;
using System.Text.Json;

namespace BrasilInterface.Apis;

/// <summary>One of the five regions (ibge.R1).</summary>
public sealed record Region(string IbgeCode, string Code, string Name);

/// <summary>One of the 27 states, with its region.</summary>
public sealed record State(string IbgeCode, string Uf, string Name, Region Region);

/// <summary>A municipality, with the UF of its immediate region (ibge.R8).</summary>
public sealed record Municipality(string IbgeCode, string Name, string Uf);

/// <summary>A CNAE subclass with its class code and observations.</summary>
public sealed record CnaeSubclass(string Code, string Description, string ClassCode, IReadOnlyList<string> Observations);

/// <summary>IBGE localities and CNAE (ibge.R1 to R12).</summary>
public static class Ibge
{
    private const string DefaultRoot = "https://servicodados.ibge.gov.br";

    /// <summary>The 27 states and their regions, by UF, with the default options.</summary>
    public static Task<IReadOnlyList<State>> ListStatesAsync() => ListStatesAsync(null);

    /// <summary>The 27 states and their regions, by UF.</summary>
    public static Task<IReadOnlyList<State>> ListStatesAsync(ClientOptions? options) => ListStatesAsync(options, Http.Shared);

    /// <summary>The 27 states and their regions, by UF, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<State>> ListStatesAsync(CancellationToken cancellationToken = default) =>
        ListStatesAsync(null, cancellationToken);

    /// <summary>The 27 states and their regions, by UF, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<State>> ListStatesAsync(ClientOptions? options, CancellationToken cancellationToken = default) =>
        ListStatesAsync(options, Http.Shared, cancellationToken);

    internal static async Task<IReadOnlyList<State>> ListStatesAsync(ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "ibge.listStates";
        JsonElement? body = await Http.GetJsonAsync(http, Http.ClientOf(fn, DefaultRoot, options), "/api/v1/localidades/estados", cancellationToken).ConfigureAwait(false);
        return ListOf(fn, body, StateOf).OrderBy(s => s.Uf, StringComparer.Ordinal).ToList();
    }

    /// <summary>The five regions, by code, with the default options.</summary>
    public static Task<IReadOnlyList<Region>> ListRegionsAsync() => ListRegionsAsync(null);

    /// <summary>The five regions, by code.</summary>
    public static Task<IReadOnlyList<Region>> ListRegionsAsync(ClientOptions? options) => ListRegionsAsync(options, Http.Shared);

    /// <summary>The five regions, by code, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<Region>> ListRegionsAsync(CancellationToken cancellationToken = default) =>
        ListRegionsAsync(null, cancellationToken);

    /// <summary>The five regions, by code, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<Region>> ListRegionsAsync(ClientOptions? options, CancellationToken cancellationToken = default) =>
        ListRegionsAsync(options, Http.Shared, cancellationToken);

    internal static async Task<IReadOnlyList<Region>> ListRegionsAsync(ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "ibge.listRegions";
        JsonElement? body = await Http.GetJsonAsync(http, Http.ClientOf(fn, DefaultRoot, options), "/api/v1/localidades/regioes", cancellationToken).ConfigureAwait(false);
        return ListOf(fn, body, RegionOf).OrderBy(r => r.Code, StringComparer.Ordinal).ToList();
    }

    /// <summary>The municipalities of a UF, by IBGE code, with the default options.</summary>
    public static Task<IReadOnlyList<Municipality>> ListMunicipalitiesAsync(string? uf) => ListMunicipalitiesAsync(uf, null);

    /// <summary>The municipalities of a UF, by IBGE code.</summary>
    public static Task<IReadOnlyList<Municipality>> ListMunicipalitiesAsync(string? uf, ClientOptions? options) =>
        ListMunicipalitiesAsync(uf, options, Http.Shared);

    /// <summary>The municipalities of a UF, by IBGE code, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<Municipality>> ListMunicipalitiesAsync(string? uf, CancellationToken cancellationToken = default) =>
        ListMunicipalitiesAsync(uf, null, cancellationToken);

    /// <summary>The municipalities of a UF, by IBGE code, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<Municipality>> ListMunicipalitiesAsync(string? uf, ClientOptions? options, CancellationToken cancellationToken = default) =>
        ListMunicipalitiesAsync(uf, options, Http.Shared, cancellationToken);

    internal static async Task<IReadOnlyList<Municipality>> ListMunicipalitiesAsync(string? uf, ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "ibge.listMunicipalities";
        Client client = Http.ClientOf(fn, DefaultRoot, options);
        JsonElement? body = await Http.GetJsonAsync(http, client, $"/api/v1/localidades/estados/{Text.UfOf(fn, uf)}/municipios", cancellationToken).ConfigureAwait(false);
        return ListOf(fn, body, MunicipalityOf).OrderBy(m => m.IbgeCode, StringComparer.Ordinal).ToList();
    }

    /// <summary>A municipality by its seven-digit IBGE code, with the default options.</summary>
    public static Task<Municipality?> GetMunicipalityAsync(string? code) => GetMunicipalityAsync(code, null);

    /// <summary>A municipality by its seven-digit IBGE code, or null when IBGE has none with that code.</summary>
    public static Task<Municipality?> GetMunicipalityAsync(string? code, ClientOptions? options) =>
        GetMunicipalityAsync(code, options, Http.Shared);

    /// <summary>A municipality by its seven-digit IBGE code, with the default options, until the token is cancelled.</summary>
    public static Task<Municipality?> GetMunicipalityAsync(string? code, CancellationToken cancellationToken = default) =>
        GetMunicipalityAsync(code, null, cancellationToken);

    /// <summary>A municipality by its seven-digit IBGE code, or null when IBGE has none, until the token is cancelled.</summary>
    public static Task<Municipality?> GetMunicipalityAsync(string? code, ClientOptions? options, CancellationToken cancellationToken = default) =>
        GetMunicipalityAsync(code, options, Http.Shared, cancellationToken);

    internal static async Task<Municipality?> GetMunicipalityAsync(string? code, ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "ibge.getMunicipality";
        Client client = Http.ClientOf(fn, DefaultRoot, options);
        JsonElement? body = await Http.GetJsonAsync(http, client, $"/api/v1/localidades/municipios/{Text.CodeOf(fn, code)}", cancellationToken).ConfigureAwait(false);
        return OneOf(fn, body, MunicipalityOf);
    }

    /// <summary>A CNAE subclass by its seven-digit code, with the default options.</summary>
    public static Task<CnaeSubclass?> GetCnaeAsync(string? code) => GetCnaeAsync(code, null);

    /// <summary>A CNAE subclass by its seven-digit code, or null when IBGE has none with that code.</summary>
    public static Task<CnaeSubclass?> GetCnaeAsync(string? code, ClientOptions? options) => GetCnaeAsync(code, options, Http.Shared);

    /// <summary>A CNAE subclass by its seven-digit code, with the default options, until the token is cancelled.</summary>
    public static Task<CnaeSubclass?> GetCnaeAsync(string? code, CancellationToken cancellationToken = default) =>
        GetCnaeAsync(code, null, cancellationToken);

    /// <summary>A CNAE subclass by its seven-digit code, or null when IBGE has none, until the token is cancelled.</summary>
    public static Task<CnaeSubclass?> GetCnaeAsync(string? code, ClientOptions? options, CancellationToken cancellationToken = default) =>
        GetCnaeAsync(code, options, Http.Shared, cancellationToken);

    internal static async Task<CnaeSubclass?> GetCnaeAsync(string? code, ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "ibge.getCnae";
        Client client = Http.ClientOf(fn, DefaultRoot, options);
        JsonElement? body = await Http.GetJsonAsync(http, client, $"/api/v2/cnae/subclasses/{Text.CodeOf(fn, code)}", cancellationToken).ConfigureAwait(false);
        return OneOf(fn, body, CnaeOf);
    }

    private static List<T> ListOf<T>(string fn, JsonElement? body, Func<Item, T> read) =>
        Item.ArrayOf(fn, body).Select(e => read(new Item(fn, e))).ToList();

    /// <summary>A record, or null for the empty list the API gives for an unknown code (R11).</summary>
    private static T? OneOf<T>(string fn, JsonElement? body, Func<Item, T> read)
        where T : class =>
        body is { ValueKind: JsonValueKind.Array } list && list.GetArrayLength() == 0 ? null : read(new Item(fn, body));

    private static Region RegionOf(Item raw) => new(raw.Id(), raw.Text("sigla"), raw.Text("nome"));

    private static State StateOf(Item raw) => new(raw.Id(), raw.Text("sigla"), raw.Text("nome"), RegionOf(raw.Obj("regiao")));

    /// <summary>The UF is read under regiao-imediata: microrregiao is null for some municipalities (R8).</summary>
    private static Municipality MunicipalityOf(Item raw)
    {
        Item uf = raw.Obj("regiao-imediata").Obj("regiao-intermediaria").Obj("UF");
        return new Municipality(raw.Id(), raw.Text("nome"), uf.Text("sigla"));
    }

    private static CnaeSubclass CnaeOf(Item raw) =>
        new(raw.Id(), raw.Text("descricao"), raw.Obj("classe").Id(), raw.Texts("observacoes"));
}
