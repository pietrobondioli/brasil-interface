using Xunit;

namespace BrasilInterface.Tests;

/// <summary>cstIbsCbs: the table lookup, the wording of a code, and the null and over-long values.</summary>
public class CstIbsCbsTests
{
    [Theory]
    [InlineData("830")]
    [InlineData(" 410 ")]
    [InlineData("4 10")]
    public void IsValidAcceptsTheCodesOfTheTable(string value) => Assert.True(CstIbsCbs.IsValid(value));

    [Theory]
    [InlineData("001")] // not on the page
    [InlineData("00")]
    [InlineData("0000")]
    [InlineData("41O")] // a letter O, not a zero
    [InlineData("")]
    public void IsValidIsFalseForAnyKeyOutsideTheTable(string value) => Assert.False(CstIbsCbs.IsValid(value));

    [Fact]
    public void IsValidIsFalseForANullOrAnOverLongValue()
    {
        Assert.False(CstIbsCbs.IsValid(null));
        Assert.False(CstIbsCbs.IsValid(new string('4', 257)));
    }

    [Fact]
    public void GetReturnsTheRecordOfACode()
    {
        Assert.Equal(new CstIbsCbsInfo("410", "Imunidade e não incidência", "2025-05-01", null), CstIbsCbs.Get("410"));
        Assert.Equal("Suspensão", CstIbsCbs.Get("550")?.Description);
    }

    [Fact]
    public void GetGivesNullForAnUnknownOrMalformedKeyAndNull()
    {
        Assert.Null(CstIbsCbs.Get("001"));
        Assert.Null(CstIbsCbs.Get("41O"));
        Assert.Null(CstIbsCbs.Get(null));
    }
}
