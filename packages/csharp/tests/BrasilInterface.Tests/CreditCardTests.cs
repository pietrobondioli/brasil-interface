using Xunit;

namespace BrasilInterface.Tests;

/// <summary>creditCard: the Luhn check, the 12 to 19 digit shape, the space as the only separator, and no throw for a bad value.</summary>
public class CreditCardTests
{
    [Theory]
    [InlineData("4242424242424242")]
    [InlineData("4242 4242 4242 4242")]
    [InlineData("  4242424242424242  ")]
    [InlineData("424242424242")]
    [InlineData("0000000000000000")]
    public void IsValidAcceptsLuhnValidNumbersOfTwelveToNineteenDigits(string value) => Assert.True(CreditCard.IsValid(value));

    [Theory]
    [InlineData("4242424242424243")] // check digit wrong
    [InlineData("4242-4242-4242-4242")]
    [InlineData("4242.4242.4242.4242")]
    [InlineData("4242a42424242424")]
    [InlineData("42424242424")] // 11 digits
    [InlineData("42424242424242424242")] // 20 digits
    [InlineData("")]
    [InlineData("    ")]
    [InlineData(null)]
    public void IsValidIsFalseForBadValues(string? value) => Assert.False(CreditCard.IsValid(value));

    [Fact]
    public void IsValidIsFalseForAValueOverTheCap() => Assert.False(CreditCard.IsValid(new string('4', 257)));
}
