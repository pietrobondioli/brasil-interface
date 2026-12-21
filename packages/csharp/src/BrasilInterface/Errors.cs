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
    /// <summary>Standard forms (CA1032): the kind is InvalidInput and the function is empty.</summary>
    public BrasilInterfaceException()
        : this(ErrorKind.InvalidInput, string.Empty, string.Empty)
    {
    }

    /// <summary>A message, with kind InvalidInput and no function.</summary>
    public BrasilInterfaceException(string message)
        : this(ErrorKind.InvalidInput, string.Empty, message)
    {
    }

    /// <summary>A message and the exception it wraps, with kind InvalidInput and no function.</summary>
    public BrasilInterfaceException(string message, Exception innerException)
        : base(message, innerException)
    {
        Function = string.Empty;
    }

    /// <summary>The full form: the kind, the spec id of the function, and the message.</summary>
    public BrasilInterfaceException(ErrorKind kind, string function, string message)
        : base(message)
    {
        Kind = kind;
        Function = function;
    }

    /// <summary>The kind of the error.</summary>
    public ErrorKind Kind { get; }

    /// <summary>The spec id of the function that raised it, e.g. cpf.format; empty for the standard forms.</summary>
    public string Function { get; }
}

/// <summary>A null options argument is a bad option (C-ERR-3): invalid_argument.</summary>
internal static class Options
{
    internal static void Require([NotNull] object? options, string function)
    {
        if (options is null)
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidArgument,
                function,
                $"{function}: options must not be null");
        }
    }
}
