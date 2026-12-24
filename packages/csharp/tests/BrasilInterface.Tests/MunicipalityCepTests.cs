using Xunit;

namespace BrasilInterface.Tests;

/// <summary>municipality.list and listByAreaCode, and cep.parse and getState: the rows, the raises and their kind, function and rule.</summary>
public class MunicipalityCepTests
{
    private static readonly string[] DfAndGo = ["DF", "GO"];

    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Fact]
    public void ListHasEveryMunicipalityInCodeOrder()
    {
        IReadOnlyList<MunicipalityInfo> all = Municipality.List();
        Assert.Equal(5571, all.Count);
        Assert.Equal(new MunicipalityInfo("1100015", "Alta Floresta D'Oeste", "RO"), all[0]);
        Assert.Equal(new MunicipalityInfo("5300108", "Brasília", "DF"), all[^1]);
    }

    [Fact]
    public void ListByAreaCodeHasTheMunicipalitiesOfTheDdd()
    {
        IReadOnlyList<MunicipalityInfo> rows = Municipality.ListByAreaCode(" 61 ");
        Assert.NotEmpty(rows);
        Assert.All(rows, m => Assert.Contains(m.Uf, DfAndGo));
    }

    [Theory]
    [InlineData("1")]
    [InlineData("6.1")]
    [InlineData("10")]
    public void ListByAreaCodeRaisesInvalidInputForAShapeOrAnUnknownDdd(string ddd)
    {
        BrasilInterfaceException e = Thrown(() => Municipality.ListByAreaCode(ddd));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("municipality.listByAreaCode", e.Function);
        Assert.Equal("municipality.R11", e.Rule);
    }

    [Fact]
    public void ParseGivesTheEightDigits()
    {
        Assert.Equal("01310100", Cep.Parse(" 01310-100 "));
        Assert.Equal("01311000", Cep.Parse("01311.000"));
        BrasilInterfaceException e = Thrown(() => Cep.Parse("1310100"));
        Assert.Equal("cep.parse", e.Function);
        Assert.Equal("cep.R1", e.Rule);
    }

    [Fact]
    public void GetStateGivesTheUfOfTheRange()
    {
        Assert.Equal("SP", Cep.GetState("01310-100").Uf);
    }

    [Fact]
    public void GetStateRaisesInvalidInputForAShape()
    {
        BrasilInterfaceException e = Thrown(() => Cep.GetState("1310100"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cep.getState", e.Function);
        Assert.Equal("cep.R1", e.Rule);
    }

    [Fact]
    public void GetStateRaisesOutOfRangeBelowTheFirstRange()
    {
        BrasilInterfaceException e = Thrown(() => Cep.GetState("00999999"));
        Assert.Equal(ErrorKind.OutOfRange, e.Kind);
        Assert.Equal("cep.R21", e.Rule);
    }

    [Fact]
    public void GetStateRaisesUnsupportedForARangeWithNoUf()
    {
        BrasilInterfaceException e = Thrown(() => Cep.GetState("01000500"));
        Assert.Equal(ErrorKind.Unsupported, e.Kind);
        Assert.Equal("cep.R20", e.Rule);
    }
}
