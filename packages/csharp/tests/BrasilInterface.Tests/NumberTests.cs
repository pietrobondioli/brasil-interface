using Xunit;

namespace BrasilInterface.Tests;

/// <summary>number.convertToWords: the classes and joins, the options, and the raise of each rule.</summary>
public class NumberTests
{
    [Fact]
    public void ANonDigitValueNamesRuleR1()
    {
        var e = Assert.Throws<BrasilInterfaceException>(() => Number.ConvertToWords("1.5"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("number.R1", e.Rule);
    }

    private static readonly Number.ConvertToWordsOptions Feminine = new() { Gender = Gender.Feminine };
    private static readonly Number.ConvertToWordsOptions Catorze = new() { Fourteen = Fourteen.Catorze };

    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("000", "zero")]
    [InlineData("1", "um")]
    [InlineData("100", "cem")]
    [InlineData("101", "cento e um")]
    [InlineData("1205", "mil duzentos e cinco")]
    [InlineData("1000", "mil")]
    [InlineData("1000000", "um milhão")]
    [InlineData("2000000001", "dois bilhões e um")]
    [InlineData("999000000000", "novecentos e noventa e nove bilhões")]
    [InlineData("1001001", "um milhão mil e um")]
    [InlineData("1000101", "um milhão cento e um")]
    [InlineData("5000100", "cinco milhões e cem")]
    [InlineData("2015", "dois mil e quinze")]
    [InlineData("200", "duzentos")]
    [InlineData("20", "vinte")]
    [InlineData("21", "vinte e um")]
    public void WritesTheClassesAndTheJoins(string value, string words) => Assert.Equal(words, Number.ConvertToWords(value));

    [Fact]
    public void FourteenIsQuatorzeUnlessAskedForCatorze()
    {
        Assert.Equal("quatorze", Number.ConvertToWords("14"));
        Assert.Equal("catorze", Number.ConvertToWords("14", Catorze));
        Assert.Equal("cento e catorze", Number.ConvertToWords("114", Catorze));
        Assert.Equal("trinta e quatro", Number.ConvertToWords("34"));
    }

    [Fact]
    public void FeminineChangesOnlyUnitsAndTheMilClass()
    {
        Assert.Equal("uma", Number.ConvertToWords("1", Feminine));
        Assert.Equal("duas", Number.ConvertToWords("2", Feminine));
        Assert.Equal("duzentas e uma mil e uma", Number.ConvertToWords("201001", Feminine));
        Assert.Equal("um milhão", Number.ConvertToWords("1000000", Feminine));
        Assert.Equal("duas mil", Number.ConvertToWords("2000", Feminine));
        Assert.Equal("cem", Number.ConvertToWords("100", Feminine));
    }

    [Fact]
    public void TrimsTheValueAndRejectsWhatIsNotDigits()
    {
        Assert.Equal("doze", Number.ConvertToWords("  012 "));
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => Number.ConvertToWords("1,5")).Kind);
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => Number.ConvertToWords("1 000")).Kind);
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => Number.ConvertToWords("")).Kind);
    }

    [Fact]
    public void RaisesEachRuleWithItsKindAndFunction()
    {
        BrasilInterfaceException shape = Thrown(() => Number.ConvertToWords(null));
        Assert.Equal(ErrorKind.InvalidInput, shape.Kind);
        Assert.Equal("number.convertToWords", shape.Function);
        Assert.Equal("number.R1", shape.Rule);
        Assert.Equal("number.R2", Thrown(() => Number.ConvertToWords(new string('1', 257))).Rule);
        BrasilInterfaceException range = Thrown(() => Number.ConvertToWords("1000000000000"));
        Assert.Equal(ErrorKind.OutOfRange, range.Kind);
        Assert.Equal("number.R10", range.Rule);
    }

    [Fact]
    public void NullOptionsAreNotGiven() =>
        Assert.Equal(Number.ConvertToWords("1", new Number.ConvertToWordsOptions()), Number.ConvertToWords("1", null));
}
