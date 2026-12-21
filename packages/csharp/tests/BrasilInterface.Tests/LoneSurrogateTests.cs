using Xunit;

namespace BrasilInterface.Tests;

/// <summary>Text with half of a surrogate pair is not a value of any type (C-NORM-1). No JSON case can send one to a typed library, so these tests do.</summary>
public class LoneSurrogateTests
{
    private const string Half = "\ud800";

    private static void AssertKind(ErrorKind kind, string? field, Func<object?> call)
    {
        BrasilInterfaceException error = Assert.Throws<BrasilInterfaceException>(call);
        Assert.Equal(kind, error.Kind);
        Assert.Equal(field, error.Field);
    }

    [Fact]
    public void PredicatesAreFalse()
    {
        Assert.False(Cpf.IsValid(Half));
        Assert.False(Cpf.IsValid("52998224725" + Half));
        Assert.False(Cnpj.IsValid(Half));
        Assert.False(Pis.IsValid(Half));
        Assert.False(Cnh.IsValid(Half));
        Assert.False(Renavam.IsValid(Half));
        Assert.False(VoterId.IsValid(Half));
        Assert.False(Boleto.IsValid(Half));
        Assert.False(PixCode.IsValid(Half));
        Assert.False(BrDate.IsHoliday(Half));
        Assert.False(Ie.IsValid(Half, "SP"));
    }

    [Fact]
    public void OtherFunctionsRaiseInvalidInput()
    {
        Func<object?>[] calls =
        [
            () => Cpf.Format(Half),
            () => Cpf.Parse(Half),
            () => Cpf.GetInfo(Half),
            () => Cnpj.Format(Half),
            () => Cnpj.Parse(Half),
            () => Pis.Format(Half),
            () => Pis.Parse(Half),
            () => Cnh.Parse(Half),
            () => VoterId.Parse(Half),
            () => VoterId.GetInfo(Half),
            () => Boleto.Parse(Half),
            () => Boleto.GetInfo(Half),
            () => PixCode.GetInfo(Half),
            () => Currency.Format(Half),
            () => Currency.ConvertToWords(Half),
            () => Ie.Format(Half, "SP"),
            () => Ie.Parse(Half, "SP"),
        ];
        Assert.All(calls, call => AssertKind(ErrorKind.InvalidInput, null, call));
    }

    [Fact]
    public void LookupsFindNothing()
    {
        Assert.Null(Municipality.GetByCode(Half));
        Assert.Null(Municipality.GetCodeByName(Half, "SP"));
    }

    [Fact]
    public void OtherArgumentsAndOptionsRaiseInvalidArgument()
    {
        AssertKind(ErrorKind.InvalidArgument, "uf", () => Ie.IsValid("110042490114", Half));
        AssertKind(ErrorKind.InvalidArgument, "uf", () => Municipality.GetCodeByName("Santos", Half));
        AssertKind(ErrorKind.InvalidArgument, "uf", () => BrDate.GetHolidays(2026, new BrDate.GetHolidaysOptions { Uf = Half }));
        AssertKind(ErrorKind.InvalidArgument, "asOf", () => Boleto.GetInfo("", new Boleto.GetInfoOptions { AsOf = Half }));
        var input = new PixCodeInput { PixKey = "12345678909", MerchantName = Half, MerchantCity = "BRASILIA" };
        AssertKind(ErrorKind.InvalidArgument, "merchantName", () => PixCode.Build(input));
    }
}
