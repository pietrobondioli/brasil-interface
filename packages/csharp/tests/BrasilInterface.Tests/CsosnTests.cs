using Xunit;

namespace BrasilInterface.Tests;

/// <summary>csosn: the 10 codes of Annex III-A, and the shapes that give false.</summary>
public class CsosnTests
{
    [Theory]
    [InlineData("101")]
    [InlineData("102")]
    [InlineData("103")]
    [InlineData("201")]
    [InlineData("202")]
    [InlineData("203")]
    [InlineData("300")]
    [InlineData("400")]
    [InlineData("500")]
    [InlineData("900")]
    [InlineData(" 101 ")]
    public void IsValidAcceptsTheTenCodesOfAnnexIIIA(string value) => Assert.True(Csosn.IsValid(value));

    [Theory]
    [InlineData("104")]
    [InlineData("000")]
    [InlineData("012")]
    [InlineData("1001")]
    [InlineData("10")]
    [InlineData("A01")]
    [InlineData("1 01")]
    [InlineData("")]
    public void IsValidIsFalseForAnotherCodeOrAWrongShape(string value) => Assert.False(Csosn.IsValid(value));

    [Fact]
    public void IsValidIsFalseForANullOrAnOverLongValue()
    {
        Assert.False(Csosn.IsValid(null));
        Assert.False(Csosn.IsValid(new string('1', 257)));
    }
}
