using Xunit;

namespace BrasilInterface.Tests;

/// <summary>nfseKey: the layout, the federal identifier, the check digit, the fields, and the kind, function and rule of each raise.</summary>
public class NfseKeyTests
{
    private const string Valid = "35503082299999999000191000000000012326100000045674";
    private const string CnpjAlnum = "35503082212ABC34501DE350000000000001260700001A1B23";
    private const string Cpf = "355030821000600000000600000000000001260700001A1B22";

    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    /// <summary>The valid key with one character replaced.</summary>
    private static string With(int index, string c) => Valid[..index] + c + Valid[(index + 1)..];

    [Theory]
    [InlineData(Valid)]
    [InlineData(CnpjAlnum)]
    [InlineData(Cpf)]
    [InlineData("  3550308 2 2 99999999000191 000000000012326100000045674  ")] // spaces are removed
    [InlineData("35503082212abc34501de350000000000001260700001a1b23")] // lower case is folded
    public void IsValidAcceptsSpacesCaseLettersAndACpfOrCnpjIssuer(string value) => Assert.True(NfseKey.IsValid(value));

    [Fact]
    public void IsValidIsFalseForAWrongCheckDigitOrAWrongFederalIdentifier()
    {
        Assert.False(NfseKey.IsValid(With(49, "3"))); // check digit
        Assert.False(NfseKey.IsValid("355030821123600000000600000000000001260700001A1B20")); // CPF with 123 at 10-12
        Assert.False(NfseKey.IsValid(With(8, "3"))); // federal identifier kind 3
        Assert.False(NfseKey.IsValid(new string('1', 300)));
        Assert.False(NfseKey.IsValid(null));
    }

    [Fact]
    public void ParseReturnsTheCanonicalFormWithoutCheckingTheCheckDigit()
    {
        Assert.Equal(Valid, NfseKey.Parse("  3550308 2 2 99999999000191 000000000012326100000045674  "));
        Assert.Equal(CnpjAlnum, NfseKey.Parse("35503082212abc34501de350000000000001260700001a1b23"));
        Assert.Equal(With(49, "3"), NfseKey.Parse(With(49, "3")));
    }

    [Fact]
    public void GetInfoReturnsTheFieldsOfTheKey()
    {
        Assert.Equal(
            new NfseKeyInfo("3550308", "2", "2", "99999999000191", "0000000000123", "2026-10", "00000", "4567", "4"),
            NfseKey.GetInfo(Valid));
        Assert.Equal(
            new NfseKeyInfo("3550308", "2", "2", "12ABC34501DE35", "0000000000001", "2026-07", "00001", "A1B2", "3"),
            NfseKey.GetInfo(CnpjAlnum));
        Assert.Equal(
            new NfseKeyInfo("3550308", "2", "1", "00060000000060", "0000000000001", "2026-07", "00001", "A1B2", "2"),
            NfseKey.GetInfo(Cpf));
    }

    [Fact]
    public void GetInfoRaisesInvalidCheckDigitForAWrongDigit()
    {
        BrasilInterfaceException e = Thrown(() => NfseKey.GetInfo(With(49, "3")));
        Assert.Equal(ErrorKind.InvalidCheckDigit, e.Kind);
        Assert.Equal("nfseKey.getInfo", e.Function);
        Assert.Equal("nfseKey.R8", e.Rule);
        Assert.Null(e.Field);
    }

    [Theory]
    [InlineData("", "nfseKey.R1")]
    [InlineData("   ", "nfseKey.R1")]
    [InlineData("A", "nfseKey.R1")] // one letter: the length is wrong
    [InlineData("NFS35503082299999999000191000000000012326100000045674", "nfseKey.R1")] // 53 with the NFS prefix
    [InlineData("3-", "nfseKey.R2")] // a symbol outranks the length
    public void RawValuesNameTheRuleTheValueBreaks(string value, string rule) => AssertBreaks(value, rule);

    [Fact]
    public void A49Or53CharacterValueIsInvalidInputWithTheLengthRule()
    {
        AssertBreaks(Valid[..49], "nfseKey.R1"); // no padding, no cut
        AssertBreaks("NFS" + Valid, "nfseKey.R1"); // the id with its NFS prefix is not the key
    }

    [Theory]
    [InlineData(0, "A", "nfseKey.R4")] // a letter at position 1
    [InlineData(0, "\u0660", "nfseKey.R2")] // an Arabic-Indic digit is not ASCII
    [InlineData(8, "A", "nfseKey.R4")] // a letter at position 9, which is all digits
    [InlineData(25, "A", "nfseKey.R4")] // a letter in the number, which is all digits
    [InlineData(10, "-", "nfseKey.R2")] // a symbol
    [InlineData(10, "\t", "nfseKey.R2")] // a tab is not a separator
    [InlineData(8, "3", "nfseKey.R5")] // federal identifier kind 3
    public void AStrayCharacterNamesItsRule(int index, string c, string rule) => AssertBreaks(With(index, c), rule);

    [Fact]
    public void ACpfWithADefectInItsDigitsNamesR5()
    {
        AssertBreaks(Cpf[..9] + "123" + Cpf[12..], "nfseKey.R5"); // 10-12 not 000
        AssertBreaks(Cpf[..15] + "A" + Cpf[16..], "nfseKey.R5"); // a letter in 13-23
    }

    [Fact]
    public void NullAndOverLongValuesAreInvalidInputWithTheLengthRule()
    {
        Assert.Equal("nfseKey.R1", Thrown(() => NfseKey.Parse(null)).Rule);
        Assert.Equal("nfseKey.R1", Thrown(() => NfseKey.GetInfo(null)).Rule);
        Assert.Equal("nfseKey.R1", Thrown(() => NfseKey.Parse(new string('1', 300))).Rule);
    }

    /// <summary>Parse and GetInfo each raise invalid_input naming the rule; IsValid is false.</summary>
    private static void AssertBreaks(string value, string rule)
    {
        Assert.False(NfseKey.IsValid(value));
        BrasilInterfaceException e = Thrown(() => NfseKey.Parse(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("nfseKey.parse", e.Function);
        Assert.Equal(rule, e.Rule);
        Assert.Equal(rule, Thrown(() => NfseKey.GetInfo(value)).Rule);
    }

    [Fact]
    public void ALetterInTheFederalIdentifierBreaksRuleR5()
    {
        string key = new string('0', 8) + "1" + "000" + "A" + new string('0', 37);
        Assert.Equal("nfseKey.R5", Assert.Throws<BrasilInterfaceException>(() => NfseKey.Parse(key)).Rule);
    }
}
