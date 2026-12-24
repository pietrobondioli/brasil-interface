using System.Net.Http;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace BrasilInterface.Apis;

/// <summary>A Brazilian address by CEP. Only the fields both providers give (cep.R24, DEC-159).</summary>
public sealed record CepAddress(string Cep, string Uf, string City, string Neighborhood, string Street);

/// <summary>The provider of cep.getAddressInfo (cep.R23).</summary>
public enum Provider
{
    /// <summary>ViaCEP, the default. Its answer for an unknown CEP is exact (cep.R26).</summary>
    ViaCep,

    /// <summary>BrasilAPI. Its 404 also covers a service that does not answer, so it gives none with that limit (cep.R27, DEC-160).</summary>
    BrasilApi,
}

/// <summary>CEP lookups (cep.R9 to R28). ViaCEP and BrasilAPI are providers, not rule sources (cep.R10).</summary>
public static class Cep
{
    private const string ViaCepRoot = "https://viacep.com.br";
    private static readonly Regex EightDigits = new(@"\A[0-9]{8}\z", RegexOptions.CultureInvariant);
    private static readonly Regex FirstDash = new("-", RegexOptions.CultureInvariant);
    private static readonly Regex Separators = new(@"[.\- ]", RegexOptions.CultureInvariant);

    /// <summary>The options of cep.getAddressInfo: the client options, and the provider (cep.R23).</summary>
    public sealed record GetAddressInfoOptions : ClientOptions
    {
        /// <summary>The provider that answers. Default ViaCep (cep.R23).</summary>
        public Provider Provider { get; init; } = Provider.ViaCep;
    }

    /// <summary>The address of a CEP from ViaCEP, with the default options (cep.R9 to R27).</summary>
    public static Task<CepAddress?> GetAddressInfoAsync(string? cep) => GetAddressInfoAsync(cep, null);

    /// <summary>The address of a CEP from ViaCEP, with the client options.</summary>
    public static Task<CepAddress?> GetAddressInfoAsync(string? cep, ClientOptions? options) =>
        GetAddressInfoAsync(cep, options, default);

    /// <summary>The address of a CEP with the client options, until the token is cancelled. A GetAddressInfoOptions keeps its provider.</summary>
    public static Task<CepAddress?> GetAddressInfoAsync(string? cep, ClientOptions? options, CancellationToken cancellationToken) =>
        GetAddressInfoAsync(cep, options is GetAddressInfoOptions given ? given : Extend(options), Http.Shared, cancellationToken);

    /// <summary>The address of a CEP, or null when the provider has no such CEP (cep.R11, R26, R27).</summary>
    public static Task<CepAddress?> GetAddressInfoAsync(string? cep, GetAddressInfoOptions? options) =>
        GetAddressInfoAsync(cep, options, Http.Shared);

    /// <summary>The address of a CEP from ViaCEP, with the default options, until the token is cancelled.</summary>
    public static Task<CepAddress?> GetAddressInfoAsync(string? cep, CancellationToken cancellationToken = default) =>
        GetAddressInfoAsync(cep, null, cancellationToken);

    /// <summary>The address of a CEP, until the token is cancelled.</summary>
    public static Task<CepAddress?> GetAddressInfoAsync(string? cep, GetAddressInfoOptions? options, CancellationToken cancellationToken = default) =>
        GetAddressInfoAsync(cep, options, Http.Shared, cancellationToken);

    /// <summary>The client options of a plain ClientOptions, as the options of cep.getAddressInfo with the default provider.</summary>
    private static GetAddressInfoOptions? Extend(ClientOptions? options) =>
        options is null ? null : new GetAddressInfoOptions { BaseUrl = options.BaseUrl, Timeout = options.Timeout, UserAgent = options.UserAgent };

    internal static async Task<CepAddress?> GetAddressInfoAsync(string? cep, GetAddressInfoOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "cep.getAddressInfo";
        GetAddressInfoOptions given = options ?? new GetAddressInfoOptions();
        if (!Enum.IsDefined(given.Provider))
        {
            throw BrasilInterfaceApiException.BadArgument(fn, "provider", "cep.R23", "provider is neither viaCep nor brasilApi");
        }

        bool viaCep = given.Provider == Provider.ViaCep;
        Client client = Http.ClientOf(fn, viaCep ? ViaCepRoot : BrasilApi.DefaultRoot, given);
        string digits = CepOf(fn, cep);
        if (viaCep)
        {
            JsonElement? body = await Http.GetJsonAsync(http, client, $"/ws/{digits}/json/", cancellationToken).ConfigureAwait(false);
            return NotFoundOnViaCep(body) ? null : ViaCepOf(fn, new Item(fn, body));
        }

        return await Http.RecordOr404Async(http, client, $"/api/cep/v2/{digits}", raw => BrasilApiOf(fn, raw), cancellationToken).ConfigureAwait(false);
    }

    /// <summary>The addresses of a UF, city and street search on ViaCEP, at most 50, with the default options.</summary>
    public static Task<IReadOnlyList<CepAddress>> GetInfoByAddressAsync(string? uf, string? city, string? street) =>
        GetInfoByAddressAsync(uf, city, street, null);

    /// <summary>The addresses of a UF, city and street search on ViaCEP, at most 50, in the order of the reply (cep.R14, R28).</summary>
    public static Task<IReadOnlyList<CepAddress>> GetInfoByAddressAsync(string? uf, string? city, string? street, ClientOptions? options) =>
        GetInfoByAddressAsync(uf, city, street, options, Http.Shared);

    /// <summary>The addresses of a UF, city and street search, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<CepAddress>> GetInfoByAddressAsync(string? uf, string? city, string? street, CancellationToken cancellationToken = default) =>
        GetInfoByAddressAsync(uf, city, street, null, cancellationToken);

    /// <summary>The addresses of a UF, city and street search, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<CepAddress>> GetInfoByAddressAsync(string? uf, string? city, string? street, ClientOptions? options, CancellationToken cancellationToken = default) =>
        GetInfoByAddressAsync(uf, city, street, options, Http.Shared, cancellationToken);

    internal static async Task<IReadOnlyList<CepAddress>> GetInfoByAddressAsync(string? uf, string? city, string? street, ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "cep.getInfoByAddress";
        Client client = Http.ClientOf(fn, ViaCepRoot, options);
        string state = Text.UfOf(fn, uf);
        string town = TermOf(fn, "city", city);
        string road = TermOf(fn, "street", street);
        JsonElement? body = await Http.GetJsonAsync(http, client, $"/ws/{state}/{Uri.EscapeDataString(town)}/{Uri.EscapeDataString(road)}/json/", cancellationToken).ConfigureAwait(false);
        return Item.ArrayOf(fn, body).Select(e => ViaCepOf(fn, new Item(fn, e))).ToList();
    }

    /// <summary>
    /// The eight digits of a CEP, or invalid_input before any request. The rule is the first the value breaks, as in core (cep.R1 to R3):
    /// over the cap or the wrong length is R1, a symbol R2, an ASCII letter R3. Not text, null included, is C-NORM-1.
    /// </summary>
    private static string CepOf(string fn, string? value)
    {
        if (!Text.WithinCap(value))
        {
            throw BrasilInterfaceApiException.BadInput(fn, "cep", "cep.R1", "cep is over 256 code points");
        }

        if (value is null || !Text.WellFormed(value))
        {
            throw BrasilInterfaceApiException.BadInput(fn, "cep", "C-NORM-1", "cep is not valid text");
        }

        string digits = Separators.Replace(Text.Trimmed(value), "");
        if (EightDigits.IsMatch(digits))
        {
            return digits;
        }

        string rule = digits.Any(c => !char.IsAsciiLetterOrDigit(c)) ? "cep.R2" : digits.Any(char.IsAsciiLetter) ? "cep.R3" : "cep.R1";
        throw BrasilInterfaceApiException.BadInput(fn, "cep", rule, "cep is not 8 digits");
    }

    /// <summary>cep.R26: ViaCEP answers 200 with erro "true" for a CEP it does not have. The text and the boolean both count.</summary>
    private static bool NotFoundOnViaCep(JsonElement? body) =>
        body is { ValueKind: JsonValueKind.Object } reply
        && reply.TryGetProperty("erro", out JsonElement erro)
        && (erro.ValueKind == JsonValueKind.True || (erro.ValueKind == JsonValueKind.String && erro.GetString() == "true"));

    /// <summary>A search term once trimmed, or invalid_input when it is over 256 code points (C-NORM-8), not text, or has fewer than 3 characters (cep.R13, C-NORM-1).</summary>
    private static string TermOf(string fn, string field, string? value)
    {
        if (!Text.WithinCap(value))
        {
            throw BrasilInterfaceApiException.BadInput(fn, field, "cep.R13", $"{field} is over 256 code points");
        }

        if (value is null || !Text.WellFormed(value))
        {
            throw BrasilInterfaceApiException.BadInput(fn, field, "C-NORM-1", $"{field} is not valid text");
        }

        string term = Text.Trimmed(value);
        return term.EnumerateRunes().Count() < 3 ? throw BrasilInterfaceApiException.BadInput(fn, field, "cep.R13", $"{field} has fewer than 3 characters") : term;
    }

    /// <summary>cep.R25, ViaCEP: the hyphen of cep is removed, and the other fields are read as they come.</summary>
    private static CepAddress ViaCepOf(string fn, Item raw) =>
        new(DigitsOf(fn, FirstDash.Replace(raw.Text("cep"), "", 1)), raw.Text("uf"), raw.Text("localidade"), raw.Text("bairro"), raw.Text("logradouro"));

    /// <summary>cep.R25, BrasilAPI: state goes to uf, and the other fields are read as they come.</summary>
    private static CepAddress BrasilApiOf(string fn, Item raw) =>
        new(DigitsOf(fn, raw.Text("cep")), raw.Text("state"), raw.Text("city"), raw.Text("neighborhood"), raw.Text("street"));

    /// <summary>Eight digits from a reply, or upstream (cep.R25).</summary>
    private static string DigitsOf(string fn, string value) => EightDigits.IsMatch(value) ? value : throw Item.Mismatch(fn);
}
