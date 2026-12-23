using Xunit;

namespace BrasilInterface.Tests;

/// <summary>ncm: the table lookup, the NNNN.NN.NN mask, the canonical form, and the kind, function and rule of each raise.</summary>
public class NcmTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("0101.21.00")]
    [InlineData("01012100")]
    [InlineData("0101 21 00")]
    [InlineData("0101 .21.00")]
    [InlineData(" 9706.90.00 ")]
    public void IsValidAcceptsAnItemWithDotsOrSpacesAnywhere(string value) => Assert.True(Ncm.IsValid(value));

    [Theory]
    [InlineData("0101.2")] // a heading
    [InlineData("0101.21")] // a subheading
    [InlineData("0102.29.1")] // a subdivision
    [InlineData("0101.21.01")] // not on the table
    [InlineData("0101.21.00 Ex 01")]
    [InlineData("0101.21.0A")]
    [InlineData("")]
    public void IsValidIsFalseForAnyKeyOutsideTheTable(string value) => Assert.False(Ncm.IsValid(value));

    [Fact]
    public void IsValidIsFalseForANullOrAnOverLongValue()
    {
        Assert.False(Ncm.IsValid(null));
        Assert.False(Ncm.IsValid(new string('0', 257)));
    }

    [Fact]
    public void FormatWritesTheMaskWithoutCheckingTheTable()
    {
        Assert.Equal("0101.21.00", Ncm.Format("01012100"));
        Assert.Equal("0101.21.01", Ncm.Format("0101.21.01"));
    }

    [Fact]
    public void ParseReturnsTheEightDigitForm()
    {
        Assert.Equal("01012100", Ncm.Parse("0101.21.00"));
        Assert.Equal("01012100", Ncm.Parse(" 0101 21 00 "));
    }

    [Theory]
    [InlineData("0101.2100")]
    [InlineData("101.21000")]
    public void ADotOutsideThePrintedPlacesIsR3(string value)
    {
        Assert.False(Ncm.IsValid(value));

        BrasilInterfaceException format = Thrown(() => Ncm.Format(value));
        Assert.Equal(ErrorKind.InvalidInput, format.Kind);
        Assert.Equal("ncm.format", format.Function);
        Assert.Equal("ncm.R3", format.Rule);

        BrasilInterfaceException parse = Thrown(() => Ncm.Parse(value));
        Assert.Equal("ncm.parse", parse.Function);
        Assert.Equal("ncm.R3", parse.Rule);
    }

    [Fact]
    public void FormatAndParseRaiseInvalidInputWithRuleR1ForAWrongShape()
    {
        foreach (string? value in new string?[] { "0101.21", "0101-21.00", "0101.21.0A", "", null })
        {
            BrasilInterfaceException format = Thrown(() => Ncm.Format(value));
            Assert.Equal(ErrorKind.InvalidInput, format.Kind);
            Assert.Equal("ncm.format", format.Function);
            Assert.Equal("ncm.R1", format.Rule);

            BrasilInterfaceException parse = Thrown(() => Ncm.Parse(value));
            Assert.Equal(ErrorKind.InvalidInput, parse.Kind);
            Assert.Equal("ncm.parse", parse.Function);
            Assert.Equal("ncm.R1", parse.Rule);
        }
    }
}
