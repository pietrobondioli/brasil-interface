using Xunit;

namespace BrasilInterface.Tests;

/// <summary>areaCode: the lookups never raise, the shape and UF raises, and the sorted results.</summary>
public class AreaCodeTests
{
    [Fact]
    public void ASpaceInsideTheMunicipalityCodeIsIgnored()
    {
        Assert.Equal("11", AreaCode.GetByMunicipalityCode("3550 308"));
        Assert.Equal("11", AreaCode.GetByMunicipalityCode("3550308"));
    }

    private static readonly string[] DfAndGo = ["DF", "GO"];
    private static readonly string[] Sp = ["SP"];
    private static readonly string[] PrDdds = ["41", "42", "43", "44", "45", "46", "47", "49"];

    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Fact]
    public void GetByMunicipalityCodeTrimsAndRemovesSpaces()
    {
        Assert.Equal("69", AreaCode.GetByMunicipalityCode("1100015"));
        Assert.Equal("69", AreaCode.GetByMunicipalityCode(" 1100 015 "));
        Assert.Equal("61", AreaCode.GetByMunicipalityCode("5300108"));
    }

    [Theory]
    [InlineData("")]
    [InlineData("abc")]
    [InlineData("110001")]
    [InlineData("0000000")]
    [InlineData(null)]
    public void GetByMunicipalityCodeIsNullAndNeverRaises(string? code) => Assert.Null(AreaCode.GetByMunicipalityCode(code));

    [Fact]
    public void GetInfoListsTheUfsSorted()
    {
        AreaCodeInfo info = AreaCode.GetInfo(" 6 1 ");
        Assert.Equal("61", info.Ddd);
        Assert.Equal(DfAndGo, info.States);
        Assert.Equal(Sp, AreaCode.GetInfo("11").States);
    }

    [Fact]
    public void GetInfoRaisesInvalidInputForAShapeAndForAnUnknownDdd()
    {
        BrasilInterfaceException shape = Thrown(() => AreaCode.GetInfo("1"));
        Assert.Equal(ErrorKind.InvalidInput, shape.Kind);
        Assert.Equal("areaCode.R4", shape.Rule);

        BrasilInterfaceException unknown = Thrown(() => AreaCode.GetInfo("10"));
        Assert.Equal(ErrorKind.InvalidInput, unknown.Kind);
        Assert.Equal("areaCode.getInfo", unknown.Function);
        Assert.Equal("areaCode.R1", unknown.Rule);
    }

    [Fact]
    public void ListByStateSortsTheDddsOfTheUf()
    {
        Assert.Equal(PrDdds, AreaCode.ListByState(" pr "));
    }

    [Fact]
    public void ListByStateRaisesInvalidArgumentForAnUnknownUf()
    {
        BrasilInterfaceException e = Thrown(() => AreaCode.ListByState("XX"));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("uf", e.Field);
        Assert.Equal("C-NORM-9", e.Rule);
    }
}
