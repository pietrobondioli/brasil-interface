namespace BrasilInterface.Apis;

/// <summary>Options of every client (C-NET-2, C-NET-5). Absent or null means the defaults. A function with an option of its own extends it (Cep.GetAddressInfoOptions).</summary>
public record ClientOptions
{
    /// <summary>Root of the API, to use a proxy or a test server. Its final slash, if any, is dropped.</summary>
    public Uri? BaseUrl { get; init; }

    /// <summary>Each request, body included, for each try. Default 10 seconds.</summary>
    public TimeSpan Timeout { get; init; } = TimeSpan.FromSeconds(10);

    /// <summary>The User-Agent header. Default brasil-interface/VERSION.</summary>
    public string? UserAgent { get; init; }
}
