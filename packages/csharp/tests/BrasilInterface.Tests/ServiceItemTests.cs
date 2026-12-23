using Xunit;

namespace BrasilInterface.Tests;

/// <summary>serviceItem: the table lookup and the N.NN shape of the subitem codes.</summary>
public class ServiceItemTests
{
    [Theory]
    [InlineData("1.01")]
    [InlineData("40.01")]
    [InlineData("1.03")]
    [InlineData(" 1.02 ")]
    [InlineData("1. 02")]
    public void IsValidAcceptsTheSubitemsWithAWording(string value) => Assert.True(ServiceItem.IsValid(value));

    [Theory]
    [InlineData("3.01")] // vetoed, no wording
    [InlineData("01.01")] // leading zero
    [InlineData("41.01")] // item out of range
    [InlineData("1.1")]
    [InlineData("1.0100")]
    [InlineData("1-01")]
    [InlineData("1.0a")]
    [InlineData("\uFF11.\uFF10\uFF11")] // fullwidth digits
    [InlineData("1.01.")]
    [InlineData("")]
    public void IsValidIsFalseForAnyKeyOutsideTheTable(string value) => Assert.False(ServiceItem.IsValid(value));

    [Fact]
    public void IsValidIsFalseForANullOrAnOverLongValue()
    {
        Assert.False(ServiceItem.IsValid(null));
        Assert.False(ServiceItem.IsValid("1.01" + new string(' ', 253)));
    }

    [Fact]
    public void GetReturnsTheSubitemWithTheWordingInForce()
    {
        Assert.Equal(new ServiceItemInfo("1.01", "Análise e desenvolvimento de sistemas."), ServiceItem.Get("1.01"));
        Assert.Equal("Programação.", ServiceItem.Get(" 1.02 ")?.Description);
        Assert.StartsWith("Processamento, armazenamento ou hospedagem", ServiceItem.Get("1.03")?.Description, StringComparison.Ordinal);
    }

    [Theory]
    [InlineData("3.01")]
    [InlineData("01.01")]
    [InlineData("41.01")]
    [InlineData("")]
    public void GetGivesNullForAKeyWithNoRow(string value) => Assert.Null(ServiceItem.Get(value));

    [Fact]
    public void GetGivesNullForANull()
    {
        Assert.Null(ServiceItem.Get(null));
    }
}
