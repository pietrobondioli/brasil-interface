using Xunit;

namespace BrasilInterface.Tests;

/// <summary>nfeKey: the layout, the check digit, the fields, and the kind, function and rule of each raise.</summary>
public class NfeKeyTests
{
    private const string Valid = "35260711222333000181550010000000011000000013";
    private const string Alnum = "35260712ABC34501DE35550010000000011100000008";

    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    /// <summary>The valid key with one character replaced.</summary>
    private static string With(int index, string c) => Valid[..index] + c + Valid[(index + 1)..];

    [Theory]
    [InlineData(Valid)]
    [InlineData("3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013")]
    [InlineData("  35260712abc34501de35550010000000011100000008  ")]
    [InlineData("35260700052998224725550010000000011100000009")] // a CPF in the issuer positions
    public void IsValidAcceptsSpacesCaseLettersAndACpfIssuer(string value) => Assert.True(NfeKey.IsValid(value));

    [Fact]
    public void IsValidIsFalseForAWrongCheckDigitOrAnOverLongValue()
    {
        Assert.False(NfeKey.IsValid(With(43, "4")));
        Assert.False(NfeKey.IsValid(new string('1', 300)));
        Assert.False(NfeKey.IsValid(null));
    }

    [Fact]
    public void FormatGroupsFourAndParseReturnsTheCanonicalForm()
    {
        Assert.Equal("3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013", NfeKey.Format(Valid));
        Assert.Equal("3526 0712 ABC3 4501 DE35 5500 1000 0000 0111 0000 0008", NfeKey.Format(Alnum));
        Assert.Equal(Valid, NfeKey.Parse("  3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013  "));
        Assert.Equal(Alnum, NfeKey.Parse("35260712abc34501de35550010000000011100000008"));
        Assert.Equal(With(43, "4"), NfeKey.Parse(With(43, "4"))); // parse does not check the check digit
    }

    [Fact]
    public void GetInfoReturnsTheFieldsOfTheKey()
    {
        Assert.Equal(
            new NfeKeyInfo("35", "2026-07", "11222333000181", "55", "001", "000000001", "1", "00000001", "3"),
            NfeKey.GetInfo(Valid));
        Assert.Equal(
            new NfeKeyInfo("35", "2026-07", "12ABC34501DE35", "55", "001", "000000001", "1", "10000000", "8"),
            NfeKey.GetInfo("35260712abc34501de35550010000000011100000008"));
    }

    [Fact]
    public void GetInfoRaisesInvalidCheckDigitForAWrongDigit()
    {
        BrasilInterfaceException e = Thrown(() => NfeKey.GetInfo(With(43, "4")));
        Assert.Equal(ErrorKind.InvalidCheckDigit, e.Kind);
        Assert.Equal("nfeKey.getInfo", e.Function);
        Assert.Equal("nfeKey.R5", e.Rule);
        Assert.Null(e.Field);
    }

    [Theory]
    [InlineData("", "nfeKey.R1")]
    [InlineData("   ", "nfeKey.R1")]
    [InlineData("A", "nfeKey.R1")] // one letter: the length is wrong
    [InlineData("3526071122233300018155001000000001100000001", "nfeKey.R1")] // 43 characters
    [InlineData("3-", "nfeKey.R2")] // a symbol outranks the length
    [InlineData("3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013 3", "nfeKey.R1")] // 45 after the spaces go
    public void RawValuesNameTheRuleTheValueBreaks(string value, string rule) => AssertBreaks(value, rule);

    [Theory]
    [InlineData(0, "A", "nfeKey.R4")] // a letter at position 1
    [InlineData(0, "a", "nfeKey.R4")] // a lower-case letter at position 1, folded first
    [InlineData(0, "\u0660", "nfeKey.R4")] // an Arabic-Indic digit is not ASCII
    [InlineData(6, "\u00E9", "nfeKey.R4")] // an accented letter inside the issuer
    [InlineData(30, "A", "nfeKey.R4")] // a letter in a digit-only run, after the issuer
    [InlineData(20, "-", "nfeKey.R2")] // a symbol
    [InlineData(20, "\t", "nfeKey.R2")] // a tab is not a separator
    public void AStrayCharacterNamesItsRule(int index, string c, string rule) => AssertBreaks(With(index, c), rule);

    [Fact]
    public void NullAndOverLongValuesAreInvalidInputWithTheLengthRule()
    {
        Assert.Equal("nfeKey.R1", Thrown(() => NfeKey.Format(null)).Rule);
        Assert.Equal("nfeKey.R1", Thrown(() => NfeKey.Parse(null)).Rule);
        Assert.Equal("nfeKey.R1", Thrown(() => NfeKey.GetInfo(null)).Rule);
        Assert.Equal("nfeKey.R1", Thrown(() => NfeKey.Parse(new string('1', 300))).Rule);
    }

    /// <summary>Format, Parse and GetInfo each raise invalid_input naming the rule; IsValid is false.</summary>
    private static void AssertBreaks(string value, string rule)
    {
        Assert.False(NfeKey.IsValid(value));
        Assert.Equal(rule, Thrown(() => NfeKey.Format(value)).Rule);
        BrasilInterfaceException e = Thrown(() => NfeKey.Parse(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("nfeKey.parse", e.Function);
        Assert.Equal(rule, e.Rule);
        Assert.Equal(rule, Thrown(() => NfeKey.GetInfo(value)).Rule);
    }
}
