using Xunit;

namespace BrasilInterface.Tests;

/// <summary>Process number rules the spec cases do not reach: null values, the rule id on shape errors, R5, and generated values.</summary>
public class LegalProcessTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Fact]
    public void IsValidIsFalseForNull() => Assert.False(LegalProcess.IsValid(null));

    [Theory]
    [InlineData("1418845-30.2025.8.26.0000")] // remainder 0 gives check digits 01 (R5)
    [InlineData("1688795-45.2025.8.26.0000")] // remainder 1 gives check digits 00 (R5)
    [InlineData("8405798-58.2025.8.26.0000")] // remainder 96 gives check digits 99 (R5)
    public void IsValidAcceptsTheAlternativeCheckDigitsOfRemainders0And1And96(string value) =>
        Assert.True(LegalProcess.IsValid(value));

    [Fact]
    public void IsValidRejectsAWrongCheckDigit() => Assert.False(LegalProcess.IsValid("8018547-87.2025.1.00.0000"));

    [Fact]
    public void FormatRejectsNullAsRuleR1()
    {
        BrasilInterfaceException error = Thrown(() => LegalProcess.Format(null));
        Assert.Equal(ErrorKind.InvalidInput, error.Kind);
        Assert.Equal("legalProcess.format", error.Function);
        Assert.Equal("legalProcess.R1", error.Rule);
        Assert.StartsWith("legalProcess.format: ", error.Message, StringComparison.Ordinal);
    }

    [Theory]
    [InlineData("8018547-69.2025.1.00.000", "legalProcess.R1")]
    [InlineData("8018547/86.2025.1.00.0000", "legalProcess.R2")]
    public void FormatNamesTheRuleOfAShapeError(string value, string rule)
    {
        BrasilInterfaceException error = Thrown(() => LegalProcess.Format(value));
        Assert.Equal(rule, error.Rule);
    }

    [Fact]
    public void FormatMasksTwentyDigits() =>
        Assert.Equal("8018547-86.2025.1.00.0000", LegalProcess.Format("80185478620251000000"));

    [Fact]
    public void GenerateTakesNullOptionsAsNotGiven() => Assert.True(LegalProcess.IsValid(LegalProcess.Generate(null)));

    [Fact]
    public void GenerateOnlyMakesNumbersThatPassIsValid()
    {
        for (int i = 0; i < 100; i++)
        {
            string plain = LegalProcess.Generate();
            Assert.Equal(20, plain.Length);
            Assert.True(LegalProcess.IsValid(plain));
            string masked = LegalProcess.Generate(new LegalProcess.GenerateOptions { Formatted = true });
            Assert.Equal(25, masked.Length);
            Assert.True(LegalProcess.IsValid(masked));
        }
    }

    [Fact]
    public void ParseReturnsTheCanonicalDigitsWithoutCheckingThem()
    {
        Assert.Equal("80185478620251000000", LegalProcess.Parse("8018547-86.2025.1.00.0000"));
        Assert.Equal("80185471720251000000", LegalProcess.Parse("8018547-17.2025.1.00.0000"));
        Assert.Equal("44553017220089210000", LegalProcess.Parse("4455301-72.2008.9.21.0000"));
    }

    [Fact]
    public void ParseNamesRuleR1ForAShapeError()
    {
        BrasilInterfaceException error = Thrown(() => LegalProcess.Parse("8018547-69.2025.1.00.000"));
        Assert.Equal(ErrorKind.InvalidInput, error.Kind);
        Assert.Equal("legalProcess.parse", error.Function);
        Assert.Equal("legalProcess.R1", error.Rule);
    }

    [Fact]
    public void GetInfoSplitsTheNumberKeepingLeadingZeros()
    {
        Assert.Equal(
            new LegalProcessInfo("8018547", "69", "2025", "1", "00", "0000"),
            LegalProcess.GetInfo("8018547-86.2025.1.00.0000"));
        Assert.Equal("0000100", LegalProcess.GetInfo("4455301-72.2008.9.21.0000").Sequence);
    }

    [Fact]
    public void GetInfoNamesR4WhenModNinetySevenFails()
    {
        BrasilInterfaceException error = Thrown(() => LegalProcess.GetInfo("8018547-17.2025.1.00.0000"));
        Assert.Equal(ErrorKind.InvalidCheckDigit, error.Kind);
        Assert.Equal("legalProcess.getInfo", error.Function);
        Assert.Equal("legalProcess.R4", error.Rule);
    }

    [Fact]
    public void GetInfoChecksTheShapeBeforeTheCheckDigits()
    {
        BrasilInterfaceException error = Thrown(() => LegalProcess.GetInfo("8018547-00.2025.1.00.000"));
        Assert.Equal(ErrorKind.InvalidInput, error.Kind);
        Assert.Equal("legalProcess.R1", error.Rule);
    }
}
