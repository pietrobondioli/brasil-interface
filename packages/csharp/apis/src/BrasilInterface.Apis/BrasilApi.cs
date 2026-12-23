using System.Globalization;
using System.Net.Http;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace BrasilInterface.Apis;

/// <summary>A bank or payment institution (brasilApi.R5). Code is null for one with no COMPE code.</summary>
public sealed record Bank(string Ispb, string Name, long? Code, string FullName);

/// <summary>The UF and the city names of an area code (brasilApi.R7).</summary>
public sealed record DddInfo(string State, IReadOnlyList<string> Cities);

/// <summary>A national holiday (brasilApi.R9).</summary>
public sealed record Holiday(string Date, string Name, string Category);

/// <summary>A car brand of the FIPE table (brasilApi.R10).</summary>
public sealed record FipeBrand(string Code, string Name);

/// <summary>A company of the CNPJ register (brasilApi.R4). OpenedOn is null when the service sends none.</summary>
public sealed record CnpjInfo(string Cnpj, string LegalName, string TradeName, string Status, string? OpenedOn, string City, string Uf, string ZipCode);

/// <summary>A book by its ISBN-13 (brasilApi.R12).</summary>
public sealed record IsbnBook(string Isbn, string Title, string? Subtitle, IReadOnlyList<string> Authors, string? Publisher, long? Year);

/// <summary>An NCM code, with its validity (brasilApi.R14). Description keeps any HTML markup the service sends.</summary>
public sealed record NcmCode(string Code, string Description, string StartDate, string EndDate);

/// <summary>An institution that takes part in Pix (brasilApi.R15).</summary>
public sealed record PixParticipant(string Ispb, string Name, string ShortName, string Modality, string ParticipationType, string? StartedOn);

/// <summary>Whether a .br domain is free to register (brasilApi.R17).</summary>
public sealed record DomainAvailability(string Domain, bool Available);

/// <summary>A reference rate or index. Value is decimal text, such as "13.75" (brasilApi.R18).</summary>
public sealed record Rate(string Name, string Value);

/// <summary>One day of a CPTEC forecast (brasilApi.R20). Min and Max are null when the service sends none.</summary>
public sealed record CptecDay(string Date, string Condition, long? Min, long? Max);

/// <summary>The forecast of a CPTEC city (brasilApi.R20). Days keep the order of the reply.</summary>
public sealed record CptecForecast(string City, string State, string UpdatedOn, IReadOnlyList<CptecDay> Days);

/// <summary>BrasilAPI: Brazilian public data behind one API (brasilApi.R1 to R20). No key.</summary>
public static class BrasilApi
{
    internal const string DefaultRoot = "https://brasilapi.com.br";
    private const long MaxSafeInteger = 9_007_199_254_740_991;
    private static readonly Regex Cnpj = new(@"\A[0-9]{14}\z", RegexOptions.CultureInvariant);
    private static readonly Regex TwoDigits = new(@"\A[0-9]{2}\z", RegexOptions.CultureInvariant);
    private static readonly Regex EightDigits = new(@"\A[0-9]{8}\z", RegexOptions.CultureInvariant);
    private static readonly Regex Isbn = new(@"\A(?:[0-9]{9}[0-9Xx]|[0-9]{13})\z", RegexOptions.CultureInvariant);
    private static readonly Regex Domain = new(@"\A(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+br\z", RegexOptions.CultureInvariant);

    /// <summary>The CNPJ of one company, with the default options.</summary>
    public static Task<CnpjInfo> CnpjAsync(string? cnpj) => CnpjAsync(cnpj, null);

    /// <summary>The CNPJ of one company. The separators are removed; the service decides the check digit.</summary>
    public static Task<CnpjInfo> CnpjAsync(string? cnpj, ClientOptions? options) => CnpjAsync(cnpj, options, Http.Shared);

    /// <summary>The CNPJ of one company, with the default options, until the token is cancelled.</summary>
    public static Task<CnpjInfo> CnpjAsync(string? cnpj, CancellationToken cancellationToken = default) => CnpjAsync(cnpj, null, cancellationToken);

    /// <summary>The CNPJ of one company, until the token is cancelled.</summary>
    public static Task<CnpjInfo> CnpjAsync(string? cnpj, ClientOptions? options, CancellationToken cancellationToken = default) =>
        CnpjAsync(cnpj, options, Http.Shared, cancellationToken);

    internal static async Task<CnpjInfo> CnpjAsync(string? cnpj, ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "brasilApi.cnpj";
        Client client = Http.ClientOf(fn, DefaultRoot, options);
        string key = KeyOf(fn, "cnpj", "brasilApi.R3", cnpj, Cnpj, "./ -");
        JsonElement? body = await Http.GetJsonAsync(http, client, $"/api/cnpj/v1/{key}", cancellationToken, new Refusal("cnpj", "brasilApi.R3")).ConfigureAwait(false);
        return CnpjOf(new Item(fn, body));
    }

    /// <summary>Every bank and payment institution, by ISPB, with the default options.</summary>
    public static Task<IReadOnlyList<Bank>> BanksAsync() => BanksAsync(null);

    /// <summary>Every bank and payment institution, by ISPB.</summary>
    public static Task<IReadOnlyList<Bank>> BanksAsync(ClientOptions? options) => BanksAsync(options, Http.Shared);

    /// <summary>Every bank and payment institution, by ISPB, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<Bank>> BanksAsync(CancellationToken cancellationToken = default) => BanksAsync(null, cancellationToken);

    /// <summary>Every bank and payment institution, by ISPB, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<Bank>> BanksAsync(ClientOptions? options, CancellationToken cancellationToken = default) =>
        BanksAsync(options, Http.Shared, cancellationToken);

    internal static async Task<IReadOnlyList<Bank>> BanksAsync(ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "brasilApi.banks";
        JsonElement? body = await Http.GetJsonAsync(http, Http.ClientOf(fn, DefaultRoot, options), "/api/banks/v1", cancellationToken).ConfigureAwait(false);
        return ListOf(fn, body, BankOf).OrderBy(b => b.Ispb, StringComparer.Ordinal).ToList();
    }

    /// <summary>The UF and cities of an area code, or null when there is no such DDD, with the default options.</summary>
    public static Task<DddInfo?> DddAsync(string? ddd) => DddAsync(ddd, null);

    /// <summary>The UF and cities of an area code, or null when there is no such DDD.</summary>
    public static Task<DddInfo?> DddAsync(string? ddd, ClientOptions? options) => DddAsync(ddd, options, Http.Shared);

    /// <summary>The UF and cities of an area code, or null, with the default options, until the token is cancelled.</summary>
    public static Task<DddInfo?> DddAsync(string? ddd, CancellationToken cancellationToken = default) => DddAsync(ddd, null, cancellationToken);

    /// <summary>The UF and cities of an area code, or null, until the token is cancelled.</summary>
    public static Task<DddInfo?> DddAsync(string? ddd, ClientOptions? options, CancellationToken cancellationToken = default) =>
        DddAsync(ddd, options, Http.Shared, cancellationToken);

    internal static async Task<DddInfo?> DddAsync(string? ddd, ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "brasilApi.ddd";
        Client client = Http.ClientOf(fn, DefaultRoot, options);
        string key = KeyOf(fn, "ddd", "brasilApi.R6", ddd, TwoDigits);
        return await Http.RecordOr404Async(http, client, $"/api/ddd/v1/{key}", DddOf, cancellationToken, new Refusal("ddd", "brasilApi.R6")).ConfigureAwait(false);
    }

    /// <summary>The national holidays of one year, from 1900 to 2199, by date, with the default options.</summary>
    public static Task<IReadOnlyList<Holiday>> HolidaysAsync(long year) => HolidaysAsync(year, null);

    /// <summary>The national holidays of one year, from 1900 to 2199, by date.</summary>
    public static Task<IReadOnlyList<Holiday>> HolidaysAsync(long year, ClientOptions? options) => HolidaysAsync(year, options, Http.Shared);

    /// <summary>The national holidays of one year, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<Holiday>> HolidaysAsync(long year, CancellationToken cancellationToken = default) =>
        HolidaysAsync(year, null, cancellationToken);

    /// <summary>The national holidays of one year, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<Holiday>> HolidaysAsync(long year, ClientOptions? options, CancellationToken cancellationToken = default) =>
        HolidaysAsync(year, options, Http.Shared, cancellationToken);

    internal static async Task<IReadOnlyList<Holiday>> HolidaysAsync(long year, ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "brasilApi.holidays";
        Client client = Http.ClientOf(fn, DefaultRoot, options);
        long checkedYear = IntIn(fn, "year", "brasilApi.R8", year, 1900, 2199);
        JsonElement? body = await Http.GetJsonAsync(http, client, $"/api/feriados/v1/{checkedYear.ToString(CultureInfo.InvariantCulture)}", cancellationToken).ConfigureAwait(false);
        return ListOf(fn, body, HolidayOf).OrderBy(h => h.Date, StringComparer.Ordinal).ThenBy(h => h.Name, StringComparer.Ordinal).ToList();
    }

    /// <summary>The car brands of the FIPE table, by code, with the default options. The price lookup is not specified (DEC-161).</summary>
    public static Task<IReadOnlyList<FipeBrand>> FipeAsync() => FipeAsync(null);

    /// <summary>The car brands of the FIPE table, by code. The price lookup is not specified (DEC-161).</summary>
    public static Task<IReadOnlyList<FipeBrand>> FipeAsync(ClientOptions? options) => FipeAsync(options, Http.Shared);

    /// <summary>The car brands of the FIPE table, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<FipeBrand>> FipeAsync(CancellationToken cancellationToken = default) => FipeAsync(null, cancellationToken);

    /// <summary>The car brands of the FIPE table, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<FipeBrand>> FipeAsync(ClientOptions? options, CancellationToken cancellationToken = default) =>
        FipeAsync(options, Http.Shared, cancellationToken);

    internal static async Task<IReadOnlyList<FipeBrand>> FipeAsync(ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "brasilApi.fipe";
        JsonElement? body = await Http.GetJsonAsync(http, Http.ClientOf(fn, DefaultRoot, options), "/api/fipe/marcas/v1", cancellationToken).ConfigureAwait(false);
        return ListOf(fn, body, FipeBrandOf).OrderBy(b => b.Code, StringComparer.Ordinal).ToList();
    }

    /// <summary>One book by its ISBN, with the default options.</summary>
    public static Task<IsbnBook> IsbnAsync(string? isbn) => IsbnAsync(isbn, null);

    /// <summary>One book by its ISBN-10 or ISBN-13. Hyphens and spaces are removed.</summary>
    public static Task<IsbnBook> IsbnAsync(string? isbn, ClientOptions? options) => IsbnAsync(isbn, options, Http.Shared);

    /// <summary>One book by its ISBN, with the default options, until the token is cancelled.</summary>
    public static Task<IsbnBook> IsbnAsync(string? isbn, CancellationToken cancellationToken = default) => IsbnAsync(isbn, null, cancellationToken);

    /// <summary>One book by its ISBN-10 or ISBN-13, until the token is cancelled.</summary>
    public static Task<IsbnBook> IsbnAsync(string? isbn, ClientOptions? options, CancellationToken cancellationToken = default) =>
        IsbnAsync(isbn, options, Http.Shared, cancellationToken);

    internal static async Task<IsbnBook> IsbnAsync(string? isbn, ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "brasilApi.isbn";
        Client client = Http.ClientOf(fn, DefaultRoot, options);
        string key = KeyOf(fn, "isbn", "brasilApi.R11", isbn, Isbn, " -").ToUpperInvariant();
        JsonElement? body = await Http.GetJsonAsync(http, client, $"/api/isbn/v1/{key}", cancellationToken, new Refusal("isbn", "brasilApi.R11")).ConfigureAwait(false);
        return IsbnOf(new Item(fn, body));
    }

    /// <summary>One NCM code, or null when the code is not in the nomenclature, with the default options.</summary>
    public static Task<NcmCode?> NcmAsync(string? code) => NcmAsync(code, null);

    /// <summary>One NCM code, or null when the code is not in the nomenclature. Dots are removed.</summary>
    public static Task<NcmCode?> NcmAsync(string? code, ClientOptions? options) => NcmAsync(code, options, Http.Shared);

    /// <summary>One NCM code, or null, with the default options, until the token is cancelled.</summary>
    public static Task<NcmCode?> NcmAsync(string? code, CancellationToken cancellationToken = default) => NcmAsync(code, null, cancellationToken);

    /// <summary>One NCM code, or null, until the token is cancelled.</summary>
    public static Task<NcmCode?> NcmAsync(string? code, ClientOptions? options, CancellationToken cancellationToken = default) =>
        NcmAsync(code, options, Http.Shared, cancellationToken);

    internal static async Task<NcmCode?> NcmAsync(string? code, ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "brasilApi.ncm";
        Client client = Http.ClientOf(fn, DefaultRoot, options);
        string key = KeyOf(fn, "code", "brasilApi.R13", code, EightDigits, ".");
        return await Http.RecordOr404Async(http, client, $"/api/ncm/v1/{key}", NcmOf, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>The institutions that take part in Pix, by ISPB, with the default options.</summary>
    public static Task<IReadOnlyList<PixParticipant>> PixParticipantsAsync() => PixParticipantsAsync(null);

    /// <summary>The institutions that take part in Pix, by ISPB.</summary>
    public static Task<IReadOnlyList<PixParticipant>> PixParticipantsAsync(ClientOptions? options) => PixParticipantsAsync(options, Http.Shared);

    /// <summary>The institutions that take part in Pix, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<PixParticipant>> PixParticipantsAsync(CancellationToken cancellationToken = default) =>
        PixParticipantsAsync(null, cancellationToken);

    /// <summary>The institutions that take part in Pix, by ISPB, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<PixParticipant>> PixParticipantsAsync(ClientOptions? options, CancellationToken cancellationToken = default) =>
        PixParticipantsAsync(options, Http.Shared, cancellationToken);

    internal static async Task<IReadOnlyList<PixParticipant>> PixParticipantsAsync(ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "brasilApi.pixParticipants";
        JsonElement? body = await Http.GetJsonAsync(http, Http.ClientOf(fn, DefaultRoot, options), "/api/pix/v1/participants", cancellationToken).ConfigureAwait(false);
        return ListOf(fn, body, PixOf).OrderBy(p => p.Ispb, StringComparer.Ordinal).ToList();
    }

    /// <summary>Whether a .br domain is free to register, with the default options. This is an availability lookup, not RDAP (DEC-66).</summary>
    public static Task<DomainAvailability> RegistroBrAvailabilityAsync(string? domain) => RegistroBrAvailabilityAsync(domain, null);

    /// <summary>Whether a .br domain is free to register. This is an availability lookup, not RDAP (DEC-66).</summary>
    public static Task<DomainAvailability> RegistroBrAvailabilityAsync(string? domain, ClientOptions? options) =>
        RegistroBrAvailabilityAsync(domain, options, Http.Shared);

    /// <summary>Whether a .br domain is free to register, with the default options, until the token is cancelled.</summary>
    public static Task<DomainAvailability> RegistroBrAvailabilityAsync(string? domain, CancellationToken cancellationToken = default) =>
        RegistroBrAvailabilityAsync(domain, null, cancellationToken);

    /// <summary>Whether a .br domain is free to register, until the token is cancelled.</summary>
    public static Task<DomainAvailability> RegistroBrAvailabilityAsync(string? domain, ClientOptions? options, CancellationToken cancellationToken = default) =>
        RegistroBrAvailabilityAsync(domain, options, Http.Shared, cancellationToken);

    internal static async Task<DomainAvailability> RegistroBrAvailabilityAsync(string? domain, ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "brasilApi.registroBrAvailability";
        Client client = Http.ClientOf(fn, DefaultRoot, options);
        string key = DomainOf(fn, domain);
        JsonElement? body = await Http.GetJsonAsync(http, client, $"/api/registrobr/v1/{key}", cancellationToken).ConfigureAwait(false);
        return AvailabilityOf(fn, new Item(fn, body));
    }

    /// <summary>The reference rates and indexes, by name, with the default options.</summary>
    public static Task<IReadOnlyList<Rate>> RatesAsync() => RatesAsync(null);

    /// <summary>The reference rates and indexes, by name.</summary>
    public static Task<IReadOnlyList<Rate>> RatesAsync(ClientOptions? options) => RatesAsync(options, Http.Shared);

    /// <summary>The reference rates and indexes, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<Rate>> RatesAsync(CancellationToken cancellationToken = default) => RatesAsync(null, cancellationToken);

    /// <summary>The reference rates and indexes, by name, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<Rate>> RatesAsync(ClientOptions? options, CancellationToken cancellationToken = default) =>
        RatesAsync(options, Http.Shared, cancellationToken);

    internal static async Task<IReadOnlyList<Rate>> RatesAsync(ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "brasilApi.rates";
        JsonElement? body = await Http.GetJsonAsync(http, Http.ClientOf(fn, DefaultRoot, options), "/api/taxas/v1", cancellationToken).ConfigureAwait(false);
        return ListOf(fn, body, RateOf).OrderBy(r => r.Name, StringComparer.Ordinal).ToList();
    }

    /// <summary>The forecast of a CPTEC city, or null when there is no such city, with the default options.</summary>
    public static Task<CptecForecast?> CptecAsync(long cityId) => CptecAsync(cityId, null);

    /// <summary>The forecast of a CPTEC city, or null when there is no such city.</summary>
    public static Task<CptecForecast?> CptecAsync(long cityId, ClientOptions? options) => CptecAsync(cityId, options, Http.Shared);

    /// <summary>The forecast of a CPTEC city, or null, with the default options, until the token is cancelled.</summary>
    public static Task<CptecForecast?> CptecAsync(long cityId, CancellationToken cancellationToken = default) => CptecAsync(cityId, null, cancellationToken);

    /// <summary>The forecast of a CPTEC city, or null, until the token is cancelled.</summary>
    public static Task<CptecForecast?> CptecAsync(long cityId, ClientOptions? options, CancellationToken cancellationToken = default) =>
        CptecAsync(cityId, options, Http.Shared, cancellationToken);

    internal static async Task<CptecForecast?> CptecAsync(long cityId, ClientOptions? options, HttpClient http, CancellationToken cancellationToken = default)
    {
        const string fn = "brasilApi.cptec";
        Client client = Http.ClientOf(fn, DefaultRoot, options);
        long id = IntIn(fn, "cityId", "brasilApi.R19", cityId, 1, MaxSafeInteger);
        return await Http.RecordOr404Async(http, client, $"/api/cptec/v1/clima/previsao/{id.ToString(CultureInfo.InvariantCulture)}", CptecOf, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>The value once trimmed and stripped of the characters in drop; invalid_argument unless it matches form (brasilApi.R3, R6, R11, R13).</summary>
    private static string KeyOf(string fn, string field, string rule, string? value, Regex form, string drop = "")
    {
        if (!Text.WithinCap(value))
        {
            throw BrasilInterfaceApiException.BadArgument(fn, field, "C-NORM-8", $"{field} is over 256 code points");
        }

        if (value is null || !Text.WellFormed(value))
        {
            throw BrasilInterfaceApiException.BadInput(fn, field, "C-NORM-1", $"{field} is not valid text");
        }

        string key = string.Concat(Text.Trimmed(value).Where(c => !drop.Contains(c, StringComparison.Ordinal)));
        return form.IsMatch(key) ? key : throw BrasilInterfaceApiException.BadArgument(fn, field, rule, $"{field} has the wrong form");
    }

    /// <summary>A whole number inside low..high, or invalid_argument (brasilApi.R8, R19).</summary>
    private static long IntIn(string fn, string field, string rule, long value, long low, long high) =>
        value >= low && value <= high ? value : throw BrasilInterfaceApiException.BadArgument(fn, field, rule, $"{field} is outside {low} to {high}");

    /// <summary>The domain trimmed and lower-cased in ASCII, with at most 253 characters, or invalid_argument (brasilApi.R16).</summary>
    private static string DomainOf(string fn, string? value)
    {
        if (!Text.WithinCap(value))
        {
            throw BrasilInterfaceApiException.BadArgument(fn, "domain", "C-NORM-8", "domain is over 256 code points");
        }

        if (value is null || !Text.WellFormed(value))
        {
            throw BrasilInterfaceApiException.BadInput(fn, "domain", "C-NORM-1", "domain is not valid text");
        }

        string key = string.Concat(Text.Trimmed(value).Select(c => c is >= 'A' and <= 'Z' ? (char)(c | 0x20) : c));
        return key.Length <= 253 && Domain.IsMatch(key) ? key : throw BrasilInterfaceApiException.BadArgument(fn, "domain", "brasilApi.R16", "domain is not a .br name");
    }

    /// <summary>brasilApi.R17: available is true for AVAILABLE. Any other status is a body outside the shape.</summary>
    private static DomainAvailability AvailabilityOf(string fn, Item raw)
    {
        string status = raw.Text("status");
        if (status is not ("AVAILABLE" or "REGISTERED" or "UNAVAILABLE"))
        {
            throw Item.Mismatch(fn);
        }

        return new DomainAvailability(raw.Text("fqdn"), status == "AVAILABLE");
    }

    /// <summary>The items of a list reply, or upstream when the body is not a list.</summary>
    private static List<T> ListOf<T>(string fn, JsonElement? body, Func<Item, T> read) => Item.ArrayOf(fn, body).Select(e => read(new Item(fn, e))).ToList();

    private static CnpjInfo CnpjOf(Item raw) =>
        new(raw.Text("cnpj"), raw.Text("razao_social"), raw.Text("nome_fantasia"), raw.Text("descricao_situacao_cadastral"), raw.OptText("data_inicio_atividade"), raw.Text("municipio"), raw.Text("uf"), raw.Digits("cep", 8));

    private static Bank BankOf(Item raw) => new(raw.Text("ispb"), raw.Text("name"), raw.OptInt("code"), raw.Text("fullName"));

    private static DddInfo DddOf(Item raw) => new(raw.Text("state"), raw.Texts("cities"));

    private static Holiday HolidayOf(Item raw) => new(raw.Text("date"), raw.Text("name"), raw.Text("type"));

    private static FipeBrand FipeBrandOf(Item raw) => new(raw.Text("valor"), raw.Text("nome"));

    private static IsbnBook IsbnOf(Item raw) =>
        new(raw.Digits("isbn", 13), raw.Text("title"), raw.OptText("subtitle"), raw.Texts("authors"), raw.OptText("publisher"), raw.OptInt("year"));

    private static NcmCode NcmOf(Item raw) => new(raw.Digits("codigo", 8, "."), raw.Text("descricao"), raw.Text("data_inicio"), raw.Text("data_fim"));

    private static PixParticipant PixOf(Item raw) =>
        new(raw.Text("ispb"), raw.Text("nome"), raw.Text("nome_reduzido"), raw.Text("modalidade_participacao"), raw.Text("tipo_participacao"), raw.OptText("inicio_operacao"));

    private static Rate RateOf(Item raw) => new(raw.Text("nome"), raw.DecimalText("valor"));

    private static CptecDay DayOf(Item raw) => new(raw.Text("data"), raw.Text("condicao_desc"), raw.OptInt("min"), raw.OptInt("max"));

    private static CptecForecast CptecOf(Item raw) => new(raw.Text("cidade"), raw.Text("estado"), raw.Text("atualizado_em"), raw.Items("clima").Select(DayOf).ToList());
}
