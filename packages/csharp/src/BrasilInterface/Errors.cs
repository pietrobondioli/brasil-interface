using System.Diagnostics.CodeAnalysis;

namespace BrasilInterface;

/// <summary>Closed set of error kinds (conventions C-ERR-1).</summary>
public enum ErrorKind
{
    InvalidInput,
    InvalidCheckDigit,
    InvalidArgument,
    Unsupported,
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

    public BrasilInterfaceException(string message)
        : this(ErrorKind.InvalidInput, string.Empty, message)
    {
    }

    public BrasilInterfaceException(string message, Exception innerException)
        : base(message, innerException)
    {
        Function = string.Empty;
    }

    public BrasilInterfaceException(ErrorKind kind, string function, string message)
        : base(message)
    {
        Kind = kind;
        Function = function;
    }

    public ErrorKind Kind { get; }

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
