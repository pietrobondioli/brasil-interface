namespace BrasilInterface.Apis;

/// <summary>Closed set of error kinds of the clients (conventions C-ERR-2).</summary>
public enum ApiErrorKind
{
    /// <summary>A connection, DNS or TLS failure.</summary>
    Network,
    /// <summary>The request ran past its timeout.</summary>
    Timeout,
    /// <summary>HTTP 404 for a lookup that has no resource.</summary>
    NotFound,
    /// <summary>HTTP 429; RetryAfter gives the wait when the server sent one.</summary>
    RateLimited,
    /// <summary>A key is missing or refused; the IBGE and BCB calls need none.</summary>
    Auth,
    /// <summary>A 5xx, a redirect, or a reply outside the expected shape.</summary>
    Upstream,
    /// <summary>A bad argument or option, checked before any request.</summary>
    InvalidArgument,
    /// <summary>A value that is not in the form the function reads, checked before any request.</summary>
    InvalidInput,
}

/// <summary>The one error type of this package (C-ERR-4). <see cref="Function"/> is the spec id, e.g. ibge.listStates.</summary>
public sealed class BrasilInterfaceApiException : Exception
{
    /// <summary>Standard forms (CA1032): the kind is InvalidInput and the function is empty.</summary>
    public BrasilInterfaceApiException()
        : this(ApiErrorKind.InvalidInput, string.Empty, "invalid input")
    {
    }

    /// <summary>A message, with kind InvalidInput and no function.</summary>
    public BrasilInterfaceApiException(string message)
        : this(ApiErrorKind.InvalidInput, string.Empty, message)
    {
    }

    /// <summary>A message and the exception it wraps, with kind InvalidInput and no function.</summary>
    public BrasilInterfaceApiException(string message, Exception innerException)
        : this(ApiErrorKind.InvalidInput, string.Empty, message, null, innerException)
    {
    }

    /// <summary>The full form: the kind, the spec id of the function, the message, the wait of a 429, the exception it wraps, and the field of an invalid_argument.</summary>
    public BrasilInterfaceApiException(ApiErrorKind kind, string function, string message, TimeSpan? retryAfter = null, Exception? inner = null, string? field = null)
        : base(message, inner)
    {
        Kind = kind;
        Function = function;
        RetryAfter = retryAfter;
        Field = field;
    }

    /// <summary>The error for a bad argument or option, checked before any request. The field is always named (C-ERR-3).</summary>
    internal static BrasilInterfaceApiException BadArgument(string function, string field, string message) =>
        new(ApiErrorKind.InvalidArgument, function, $"{function}: {message}", field: field);

    /// <summary>The kind of the error.</summary>
    public ApiErrorKind Kind { get; }

    /// <summary>The spec id of the function that raised it, e.g. ibge.listStates.</summary>
    public string Function { get; }

    /// <summary>On RateLimited, how long the API asked to wait, when it said so (C-NET-3).</summary>
    public TimeSpan? RetryAfter { get; }

    /// <summary>The argument, option or record field that is wrong, or null when the error does not say.</summary>
    public string? Field { get; }

    /// <summary>The rule id that failed. No rule fills it yet, so it is always null (C-ERR-3).</summary>
    public string? Rule { get; }
}
