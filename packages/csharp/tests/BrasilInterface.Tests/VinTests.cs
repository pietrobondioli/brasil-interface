using Xunit;

namespace BrasilInterface.Tests;

/// <summary>vin: the 17 character shape, the model year code, the strict check digit, and the invalid_argument for a bad mode.</summary>
public class VinTests
{
    private static readonly Vin.IsValidOptions Strict = new() { Mode = Mode.Strict };

    [Theory]
    [InlineData("5GZCZ43D13S812715")]
    [InlineData("1m8gdm9axkp042788")]
    [InlineData("1M8GDM9A XKP042788")]
    [InlineData("SGZCZ43D13S812715")]
    public void IsValidPermissiveDoesNotCheckPositionNine(string value) => Assert.True(Vin.IsValid(value));

    [Theory]
    [InlineData("1M8GDM9AXKP042788")]
    [InlineData("1m8gdm9axkp042788")]
    [InlineData("5GZCZ43D13S812715")]
    public void IsValidStrictAcceptsAValueWithTheRightCheckDigit(string value) =>
        Assert.True(Vin.IsValid(value, Strict));

    [Theory]
    [InlineData("1M8GDM9A0KP042788")]
    [InlineData("SGZCZ43D13S812715")]
    public void IsValidStrictRefusesAWrongCheckDigitThatPermissiveAccepts(string value)
    {
        Assert.True(Vin.IsValid(value));
        Assert.False(Vin.IsValid(value, Strict));
    }

    [Theory]
    [InlineData("1M8GDM9AXKP04278")] // 16 characters
    [InlineData("1M8GDM9AIKP042788")] // I is not used
    [InlineData("1M8GDM9AXUP042788")] // U is not a model year code
    [InlineData("1M8GDM9AXZP042788")] // Z is not a model year code
    [InlineData("1M8GDM9AX0P042788")] // 0 is not a model year code
    [InlineData("1M8GDM9AXKP04278-")]
    [InlineData("")]
    [InlineData(null)]
    public void IsValidIsFalseForBadValuesInBothModes(string? value)
    {
        Assert.False(Vin.IsValid(value));
        Assert.False(Vin.IsValid(value, Strict));
    }

    [Fact]
    public void IsValidIsFalseForAValueOverTheCap() => Assert.False(Vin.IsValid(new string('A', 257)));

    [Fact]
    public void IsValidRaisesInvalidArgumentForAModeThatIsNotAMode()
    {
        BrasilInterfaceException e = Assert.Throws<BrasilInterfaceException>(() =>
            Vin.IsValid("1M8GDM9AXKP042788", new Vin.IsValidOptions { Mode = (Mode)99 }));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("vin.isValid", e.Function);
        Assert.Equal("mode", e.Field);
    }

    [Fact]
    public void IsValidTakesNullOptionsAsNotGiven() => Assert.True(Vin.IsValid("1M8GDM9AXKP042788", null));

    [Fact]
    public void AnUnknownModeIsInvalidArgumentNamingTheMode()
    {
        BrasilInterfaceException e = Assert.Throws<BrasilInterfaceException>(() => Vin.IsValid("9BWZZZ377VT004251", new Vin.IsValidOptions { Mode = (Mode)99 }));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("vin.isValid", e.Function);
        Assert.Equal("mode", e.Field);
        Assert.Equal("C-OPT-2", e.Rule);
    }
}
