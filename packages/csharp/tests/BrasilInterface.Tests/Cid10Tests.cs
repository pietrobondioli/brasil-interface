using Xunit;

namespace BrasilInterface.Tests;

/// <summary>cid10: the code shape, the list check, the dotted and undotted forms, the flags, and the rule of each raise.</summary>
public class Cid10Tests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("A00.0")]
    [InlineData("A000")]
    [InlineData(" a00.0 ")]
    [InlineData("U80.1")]
    [InlineData("A09")]
    [InlineData("B99")]
    public void IsValidAcceptsTheCodesOfTheList(string value) => Assert.True(Cid10.IsValid(value));

    [Theory]
    [InlineData("A00")] // a category with subdivisions, not in the list
    [InlineData("U80")]
    [InlineData("A.00")]
    [InlineData("A0000")]
    [InlineData("1A00")] // a leading digit
    [InlineData("A0O.0")] // a letter O for a zero
    [InlineData("\uFF21" + "00.0")] // a full-width letter
    [InlineData("A!00")]
    [InlineData("")]
    [InlineData(null)]
    public void IsValidIsFalseForCodesNotInTheListOrOfTheWrongShape(string? value) => Assert.False(Cid10.IsValid(value));

    [Fact]
    public void IsValidIsFalseForAValueOverTheCap() => Assert.False(Cid10.IsValid("A" + new string('0', 256)));

    [Fact]
    public void FormatGivesAaaDForFourCharactersAndAaaForThree()
    {
        Assert.Equal("A00.0", Cid10.Format("A00.0"));
        Assert.Equal("A00.0", Cid10.Format("a000"));
        Assert.Equal("A09", Cid10.Format("A.09"));
        Assert.Equal("A00", Cid10.Format("A00"));
    }

    [Fact]
    public void ParseGivesTheCanonicalFormWithNoDot()
    {
        Assert.Equal("A000", Cid10.Parse("A00.0"));
        Assert.Equal("U801", Cid10.Parse(" U80.1 "));
        Assert.Equal("A09", Cid10.Parse("a09"));
        Assert.Equal("A00", Cid10.Parse("A00"));
    }

    [Theory]
    [InlineData("A0000", "cid10.R1")]
    [InlineData("A0O.0", "cid10.R1")]
    [InlineData("A!00", "cid10.R2")]
    [InlineData("A\u00A700", "cid10.R2")] // a section sign
    [InlineData("A\u00B200", "cid10.R2")] // a superscript two is not an ASCII digit, so R2
    [InlineData("\uFF21" + "00", "cid10.R2")]
    public void FormatAndParseNameTheRuleTheValueBreaks(string value, string rule)
    {
        Assert.Equal(rule, Thrown(() => Cid10.Format(value)).Rule);
        BrasilInterfaceException e = Thrown(() => Cid10.Parse(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cid10.parse", e.Function);
        Assert.Equal(rule, e.Rule);
    }

    [Fact]
    public void NullAndOverLongValuesAreInvalidInputWithTheAlphabetRule()
    {
        Assert.Equal("cid10.R1", Thrown(() => Cid10.Format(null)).Rule);
        Assert.Equal("cid10.R1", Thrown(() => Cid10.Parse("A" + new string('0', 300))).Rule);
    }

    [Fact]
    public void GetReturnsTheRecordWithEmptyFlagsAsNull()
    {
        Assert.Equal(
            new Cid10Info("A000", "Cólera devida a Vibrio cholerae 01, biótipo cholerae", null, null, null),
            Cid10.Get("A00.0"));
        Assert.NotNull(Cid10.Get("Z99.9"));
    }

    [Fact]
    public void GetReturnsTheFlagsTheSourceGives()
    {
        Assert.Equal(("*", null, null), Flags(Cid10.Get("D630")));
        Assert.Equal(("+", null, null), Flags(Cid10.Get("A065")));
        Assert.Equal((null, "F", null), Flags(Cid10.Get("A34")));
        Assert.Equal(("+", "M", null), Flags(Cid10.Get("B260")));
        Assert.Equal((null, null, "N"), Flags(Cid10.Get("A311")));
    }

    private static (string?, string?, string?) Flags(Cid10Info? record)
    {
        Assert.NotNull(record);
        return (record.Classif, record.RestrSexo, record.CausaObito);
    }

    [Theory]
    [InlineData("A00")]
    [InlineData("")]
    [InlineData("1A00")]
    [InlineData(null)]
    public void GetReturnsNullForAnAbsentOrMalformedKey(string? value) => Assert.Null(Cid10.Get(value));

    [Fact]
    public void ParseRefusesALetterAfterTheFirstCharacter() =>
        Assert.Equal("cid10.R1", Assert.Throws<BrasilInterfaceException>(() => Cid10.Parse("AB1")).Rule);

    [Fact]
    public void GetGivesNullForAnEmptyColumnAndTheTextOfAFilledOne()
    {
        Assert.Null(Cid10.Get("A000")!.Classif);
        Assert.Equal("+", Cid10.Get("A065")!.Classif);
    }
}
