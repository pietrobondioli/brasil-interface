using Xunit;

namespace BrasilInterface.Tests;

/// <summary>cest: the mask, the canonical form, and the kind, function and rule of each raise.</summary>
public class CestTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Fact]
    public void FormatWritesTheMaskWithOrWithoutSeparatorsWithoutCheckingTheSegments()
    {
        Assert.Equal("01.001.00", Cest.Format("0100100"));
        Assert.Equal("01.001.00", Cest.Format(" 01 001 00 "));
        Assert.Equal("99.999.99", Cest.Format("99.999.99"));
    }

    [Fact]
    public void FormatNamesR1ForAWrongLengthOrALetterAndR3ForAnotherSymbol()
    {
        Assert.Equal("cest.R1", Thrown(() => Cest.Format("01.001.0")).Rule);
        Assert.Equal("cest.R1", Thrown(() => Cest.Format("01.001.0A")).Rule);
        Assert.Equal("cest.R1", Thrown(() => Cest.Format("01 001 0A")).Rule);
        Assert.Equal("cest.R3", Thrown(() => Cest.Format("01/001/00")).Rule);
        Assert.Equal("cest.R1", Thrown(() => Cest.Format("")).Rule);
        Assert.Equal("cest.R1", Thrown(() => Cest.Format(null)).Rule);
    }

    [Fact]
    public void FormatRaisesInvalidInputWithTheFunctionName()
    {
        BrasilInterfaceException e = Thrown(() => Cest.Format("01.001.0"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cest.format", e.Function);
        Assert.Null(e.Field);
    }

    [Fact]
    public void ParseReturnsTheSevenDigitCanonicalForm()
    {
        Assert.Equal("0100100", Cest.Parse("01.001.00"));
        Assert.Equal("0100100", Cest.Parse("0100100"));
        Assert.Equal("2700000", Cest.Parse("27.000.00"));

        BrasilInterfaceException e = Thrown(() => Cest.Parse("01.001.0"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cest.parse", e.Function);
        Assert.Equal("cest.R1", e.Rule);
    }
}
