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
    /// <summary>Standard forms (CA1032): the kind is InvalidInput, the function is empty and no rule is set.</summary>
    public BrasilInterfaceApiException()
        : base("invalid input")
    {
        Kind = ApiErrorKind.InvalidInput;
        Function = string.Empty;
    }

    /// <summary>A message, with kind InvalidInput, no function and no rule.</summary>
    public BrasilInterfaceApiException(string message)
        : base(message)
    {
        Kind = ApiErrorKind.InvalidInput;
        Function = string.Empty;
    }

    /// <summary>A message and the exception it wraps, with kind InvalidInput, no function and no rule.</summary>
    public BrasilInterfaceApiException(string message, Exception innerException)
        : base(message, innerException)
    {
        Kind = ApiErrorKind.InvalidInput;
        Function = string.Empty;
    }

    /// <summary>The full form: the kind, the spec id of the function, the rule id that failed, the message, the wait of a 429, the exception it wraps, and the field of an invalid_argument.</summary>
    public BrasilInterfaceApiException(ApiErrorKind kind, string function, string rule, string message, TimeSpan? retryAfter = null, Exception? inner = null, string? field = null)
        : base(message, inner)
    {
        Kind = kind;
        Function = function;
        Rule = rule;
        RetryAfter = retryAfter;
        Field = field;
    }

    /// <summary>The error for a bad argument or option, checked before any request. The field and the rule are always named (C-ERR-3).</summary>
    internal static BrasilInterfaceApiException BadArgument(string function, string field, string rule, string message) =>
        new(ApiErrorKind.InvalidArgument, function, rule, $"{function}: {message}", field: field);

    /// <summary>The error for a value the service would refuse, found before any request (cep.R9, cep.R13). The field and the rule are always named (C-ERR-3).</summary>
    internal static BrasilInterfaceApiException BadInput(string function, string field, string rule, string message) =>
        new(ApiErrorKind.InvalidInput, function, rule, $"{function}: {message}", field: field);

    /// <summary>The kind of the error.</summary>
    public ApiErrorKind Kind { get; }

    /// <summary>The spec id of the function that raised it, e.g. ibge.listStates.</summary>
    public string Function { get; }

    /// <summary>On RateLimited, how long the API asked to wait, when it said so (C-NET-3).</summary>
    public TimeSpan? RetryAfter { get; }

    /// <summary>The argument, option or record field that is wrong, or null when the error does not say.</summary>
    public string? Field { get; }

    /// <summary>The rule id that failed, e.g. bcbSgs.R7, or the convention id of an option or network error. Null only for the standard forms.</summary>
    public string? Rule { get; }
}
