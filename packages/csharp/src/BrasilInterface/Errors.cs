using System.Diagnostics.CodeAnalysis;

namespace BrasilInterface;

/// <summary>Closed set of error kinds (conventions C-ERR-1).</summary>
public enum ErrorKind
{
    /// <summary>The value is not in the form the function reads.</summary>
    InvalidInput,
    /// <summary>The value has the right form but a wrong check digit.</summary>
    InvalidCheckDigit,
    /// <summary>A bad argument or option.</summary>
    InvalidArgument,
    /// <summary>A UF or form whose rules are on hold.</summary>
    Unsupported,
    /// <summary>A number outside the range the rule allows.</summary>
    OutOfRange,
}

/// <summary>The one error type of this package (C-ERR-4). <see cref="Function"/> is the spec id, e.g. cpf.format.</summary>
public sealed class BrasilInterfaceException : Exception
{
    /// <summary>Standard forms (CA1032): the kind is InvalidInput, the function is empty and no rule is set.</summary>
    public BrasilInterfaceException()
        : base("invalid input")
    {
        Function = string.Empty;
    }

    /// <summary>A message, with kind InvalidInput, no function and no rule.</summary>
    public BrasilInterfaceException(string message)
        : base(message)
    {
        Function = string.Empty;
    }

    /// <summary>A message and the exception it wraps, with kind InvalidInput, no function and no rule.</summary>
    public BrasilInterfaceException(string message, Exception innerException)
        : base(message, innerException)
    {
        Function = string.Empty;
    }

    /// <summary>The full form: the kind, the spec id of the function, the rule id that failed, the message, and the field of an invalid_argument.</summary>
    public BrasilInterfaceException(ErrorKind kind, string function, string rule, string message, string? field = null)
        : base(message)
    {
        Kind = kind;
        Function = function;
        Rule = rule;
        Field = field;
    }

    /// <summary>The error for a bad argument, option or record field. The field and the rule are always named (C-ERR-3).</summary>
    internal static BrasilInterfaceException BadArgument(string function, string field, string rule, string message) =>
        new(ErrorKind.InvalidArgument, function, rule, $"{function}: {message}", field);

    /// <summary>The kind of the error.</summary>
    public ErrorKind Kind { get; }

    /// <summary>The spec id of the function that raised it, e.g. cpf.format; empty for the standard forms.</summary>
    public string Function { get; }

    /// <summary>The argument, option or record field that is wrong, or null when the error does not say.</summary>
    public string? Field { get; }

    /// <summary>The rule id that failed, e.g. cpf.R3, or the convention id of an option or network error. Null only for the standard forms.</summary>
    public string? Rule { get; }
}

/// <summary>A null options argument is a bad option (C-ERR-3): invalid_argument.</summary>
internal static class Options
{
    internal static void Require([NotNull] object? options, string function)
    {
        if (options is null)
        {
            throw BrasilInterfaceException.BadArgument(function, "options", "C-OPT-2", "options must not be null");
        }
    }
}
