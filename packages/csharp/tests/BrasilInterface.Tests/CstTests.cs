using Xunit;

namespace BrasilInterface.Tests;

/// <summary>cst: the origin digit, the Table B codes in force, and the shapes that give false.</summary>
public class CstTests
{
    [Theory]
    [InlineData("000")]
    [InlineData("102")]
    [InlineData("590")]
    [InlineData("500")]
    [InlineData("051")]
    [InlineData("090")]
    [InlineData("040")]
    [InlineData("041")]
    [InlineData("015")]
    [InlineData("053")]
    [InlineData("061")]
    [InlineData("070")]
    [InlineData(" 590 ")]
    public void IsValidAcceptsAnOriginFromZeroToEightWithATableBCodeInForce(string value) => Assert.True(Cst.IsValid(value));

    [Theory]
    [InlineData("012")] // revoked codes
    [InlineData("013")]
    [InlineData("052")]
    [InlineData("072")]
    [InlineData("074")]
    [InlineData("101")] // a code outside Table B
    [InlineData("900")] // origin 9
    [InlineData("930")]
    [InlineData("00")]
    [InlineData("0000")]
    [InlineData("A00")]
    [InlineData("0A0")]
    [InlineData("0.00")]
    [InlineData("")]
    public void IsValidIsFalseForARevokedCodeAnOriginOfNineOrAWrongShape(string value) => Assert.False(Cst.IsValid(value));

    [Fact]
    public void IsValidIsFalseForANullOrAnOverLongValue()
    {
        Assert.False(Cst.IsValid(null));
        Assert.False(Cst.IsValid(new string('0', 257)));
    }

    [Theory]
    [InlineData("00")]
    [InlineData("02")]
    [InlineData("10")]
    [InlineData("15")]
    [InlineData("20")]
    [InlineData("30")]
    [InlineData("40")]
    [InlineData("41")]
    [InlineData("50")]
    [InlineData("51")]
    [InlineData("53")]
    [InlineData("60")]
    [InlineData("61")]
    [InlineData("70")]
    [InlineData("90")]
    public void EveryCodeOfTableBIsValidWithOriginZero(string code) => Assert.True(Cst.IsValid("0" + code));
}
