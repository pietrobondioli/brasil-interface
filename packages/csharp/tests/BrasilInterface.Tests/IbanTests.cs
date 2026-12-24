using Xunit;

namespace BrasilInterface.Tests;

/// <summary>iban: the shape, the check pair range and mod 97, the grouped form, and the parts of getInfo.</summary>
public class IbanTests
{
    private const string Valid = "BR1800360305000010009795493C1";
    private const string HolderZero = "BR4500360305000010009795493C0";
    private const string TypeOne = "BR450036030500001000979549311";

    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData(Valid)]
    [InlineData("BR18 0036 0305 0000 1000 9795 493C 1")]
    [InlineData("br1800360305000010009795493c1")]
    [InlineData("BR9200000000000010000000001C1")]
    [InlineData(HolderZero)]
    [InlineData(TypeOne)]
    public void IsValidAcceptsTheValidIbansGroupedOrNotInAnyCase(string value) => Assert.True(Iban.IsValid(value));

    [Theory]
    [InlineData("BR9800360305000010009795493C1")] // pair in range, mod 97 wrong
    [InlineData("BR0000360305000010009795493C1")] // pair 00, out of range
    [InlineData("BR0100360305000010009795493C1")]
    [InlineData("BR1800360305000020009795493C1")]
    [InlineData("PT1800360305000010009795493C1")] // another country
    [InlineData("BRA000000000000000000000000C1")] // a letter where a digit must be
    [InlineData("BR1800360305000010009795493")] // 28 characters
    [InlineData("BR1800360305000010009795493C10")] // 30 characters
    [InlineData("BR18.0036.0305.0000.1000.9795.493C.1")]
    [InlineData("")]
    [InlineData(null)]
    public void IsValidIsFalseForBadValues(string? value) => Assert.False(Iban.IsValid(value));

    [Fact]
    public void IsValidIsFalseForAValueOverTheCap() => Assert.False(Iban.IsValid("BR" + new string('1', 255)));

    [Fact]
    public void FormatGroupsTheCanonicalFormInFours() =>
        Assert.Equal("BR18 0036 0305 0000 1000 9795 493C 1", Iban.Format("br1800360305000010009795493c1"));

    [Fact]
    public void NullAndAnOverlongValueAreTheLengthRule()
    {
        Assert.Equal("iban.R1", Thrown(() => Iban.Parse(null)).Rule);
        Assert.Equal("iban.R1", Thrown(() => Iban.Parse(new string('B', 300))).Rule);
    }

    [Fact]
    public void ParseGivesTheTwentyNineCharacterCanonicalForm() =>
        Assert.Equal(Valid, Iban.Parse("BR18 0036 0305 0000 1000 9795 493C 1"));

    [Theory]
    [InlineData("PT1800360305000010009795493C1", "iban.R2")]
    [InlineData("BR1800360305000010009795493", "iban.R1")]
    [InlineData("", "iban.R1")]
    [InlineData("BRA800360305000010009795493C1", "iban.R3")]
    [InlineData("BR18X0360305000010009795493C1", "iban.R5")]
    [InlineData("BR18003603X5000010009795493C1", "iban.R5")]
    [InlineData("BR18003603050000X0009795493C1", "iban.R6")]
    [InlineData("BR180036030500001000979549XC1", "iban.R7")]
    [InlineData("BR1800360305000010009795493-1", "iban.R8")]
    [InlineData("BR1800360305000010009795493C-", "iban.R9")]
    public void FormatParseAndGetInfoNameTheRuleTheValueBreaks(string value, string rule)
    {
        foreach (Func<string, object> call in new Func<string, object>[] { Iban.Format, Iban.Parse, Iban.GetInfo })
        {
            BrasilInterfaceException e = Thrown(() => call(value));
            Assert.Equal(ErrorKind.InvalidInput, e.Kind);
            Assert.Equal(rule, e.Rule);
        }
    }

    [Fact]
    public void GetInfoReturnsTheIspbBranchAccountTypeAndHolder()
    {
        Assert.Equal(new IbanInfo("00000000", "00001", "0000000001", "C", "1"), Iban.GetInfo("BR9200000000000010000000001C1"));
        Assert.Equal(new IbanInfo("00360305", "00001", "0009795493", "C", "1"), Iban.GetInfo("br1800360305000010009795493c1"));
        Assert.Equal("0", Iban.GetInfo(HolderZero).Holder);
        Assert.Equal("1", Iban.GetInfo(TypeOne).AccountType);
    }

    [Theory]
    [InlineData("BR0000360305000010009795493C1", "iban.R3")]
    [InlineData("BR9800360305000010009795493C1", "iban.R4")]
    [InlineData("BR9900360305000010009795493C1", "iban.R3")]
    public void GetInfoNamesTheCheckThatFailed(string value, string rule)
    {
        BrasilInterfaceException e = Thrown(() => Iban.GetInfo(value));
        Assert.Equal(ErrorKind.InvalidCheckDigit, e.Kind);
        Assert.Equal("iban.getInfo", e.Function);
        Assert.Equal(rule, e.Rule);
    }
}
