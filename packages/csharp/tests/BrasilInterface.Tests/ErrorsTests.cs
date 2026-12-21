using Xunit;

namespace BrasilInterface.Tests;

public class ErrorsTests
{
    [Fact]
    public void StandardConstructorsKeepTheMessageAndInnerException()
    {
        var inner = new InvalidOperationException("inner");
        var empty = new BrasilInterfaceException();
        Assert.Equal(ErrorKind.InvalidInput, empty.Kind);
        Assert.Equal(string.Empty, empty.Function);
        Assert.Equal("boom", new BrasilInterfaceException("boom").Message);
        var wrapped = new BrasilInterfaceException("boom", inner);
        Assert.Equal("boom", wrapped.Message);
        Assert.Same(inner, wrapped.InnerException);
        Assert.Equal(string.Empty, wrapped.Function);
    }
}
