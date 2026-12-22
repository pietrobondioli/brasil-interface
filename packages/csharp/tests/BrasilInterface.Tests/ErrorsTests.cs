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

    [Fact]
    public void TheStandardFormsHaveAMessageAndNoFunction()
    {
        Assert.False(string.IsNullOrEmpty(new BrasilInterfaceException().Message));
        Assert.Equal(string.Empty, new BrasilInterfaceException("boom").Function);
    }

    [Fact]
    public void AnInvalidArgumentNamesItsFieldAndItsRule()
    {
        BrasilInterfaceException error = BrasilInterfaceException.BadArgument("cpf.format", "options", "C-OPT-2", "bad");
        Assert.Equal(ErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("cpf.format", error.Function);
        Assert.Equal("cpf.format: bad", error.Message);
        Assert.Equal("options", error.Field);
        Assert.Equal("C-OPT-2", error.Rule);
    }

    [Fact]
    public void ANullOptionsObjectNamesOptionsAsItsField()
    {
        BrasilInterfaceException error = Assert.Throws<BrasilInterfaceException>(() => BrDate.IsHoliday("2026-01-01", null));
        Assert.Equal(ErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("options", error.Field);
    }
}
