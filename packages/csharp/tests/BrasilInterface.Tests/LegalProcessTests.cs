using Xunit;

namespace BrasilInterface.Tests;

/// <summary>Process number rules the spec cases do not reach: null values, the rule id on shape errors, R5, and generated values.</summary>
public class LegalProcessTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Fact]
    public void IsValidIsFalseForNull() => Assert.False(LegalProcess.IsValid(null));

    [Theory]
    [InlineData("0000073-01.2025.8.26.0000")] // remainder 0 gives check digits 01 (R5)
    [InlineData("0000086-00.2025.8.26.0000")] // remainder 1 gives check digits 00 (R5)
    [InlineData("0000060-99.2025.8.26.0000")] // remainder 96 gives check digits 99 (R5)
    public void IsValidAcceptsTheAlternativeCheckDigitsOfRemainders0And1And96(string value) =>
        Assert.True(LegalProcess.IsValid(value));

    [Fact]
    public void IsValidRejectsAWrongCheckDigit() => Assert.False(LegalProcess.IsValid("0122386-70.2025.1.00.0000"));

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
    [InlineData("0122386-69.2025.1.00.000")]
    [InlineData("0122386/69.2025.1.00.0000")]
    public void FormatNamesRuleR1ForAShapeError(string value)
    {
        BrasilInterfaceException error = Thrown(() => LegalProcess.Format(value));
        Assert.Equal("legalProcess.R1", error.Rule);
    }

    [Fact]
    public void FormatMasksTwentyDigits() =>
        Assert.Equal("0122386-69.2025.1.00.0000", LegalProcess.Format("01223866920251000000"));

    [Fact]
    public void GenerateRejectsNullOptionsAsInvalidArgument()
    {
        BrasilInterfaceException error = Thrown(() => LegalProcess.Generate(null));
        Assert.Equal(ErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("options", error.Field);
        Assert.Equal("legalProcess.generate", error.Function);
    }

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
        Assert.Equal("01223866920251000000", LegalProcess.Parse("0122386-69.2025.1.00.0000"));
        Assert.Equal("01223860020251000000", LegalProcess.Parse("0122386-00.2025.1.00.0000"));
        Assert.Equal("00001003420089210000", LegalProcess.Parse("0000100-34.2008.9.21.0000"));
    }

    [Fact]
    public void ParseNamesRuleR1ForAShapeError()
    {
        BrasilInterfaceException error = Thrown(() => LegalProcess.Parse("0122386-69.2025.1.00.000"));
        Assert.Equal(ErrorKind.InvalidInput, error.Kind);
        Assert.Equal("legalProcess.parse", error.Function);
        Assert.Equal("legalProcess.R1", error.Rule);
    }

    [Fact]
    public void GetInfoSplitsTheNumberKeepingLeadingZeros()
    {
        Assert.Equal(
            new LegalProcessInfo("0122386", "69", "2025", "1", "00", "0000"),
            LegalProcess.GetInfo("0122386-69.2025.1.00.0000"));
        Assert.Equal("0000100", LegalProcess.GetInfo("0000100-34.2008.9.21.0000").Sequence);
    }

    [Fact]
    public void GetInfoNamesR4WhenModNinetySevenFails()
    {
        BrasilInterfaceException error = Thrown(() => LegalProcess.GetInfo("0122386-00.2025.1.00.0000"));
        Assert.Equal(ErrorKind.InvalidCheckDigit, error.Kind);
        Assert.Equal("legalProcess.getInfo", error.Function);
        Assert.Equal("legalProcess.R4", error.Rule);
    }

    [Fact]
    public void GetInfoChecksTheShapeBeforeTheCheckDigits()
    {
        BrasilInterfaceException error = Thrown(() => LegalProcess.GetInfo("0122386-00.2025.1.00.000"));
        Assert.Equal(ErrorKind.InvalidInput, error.Kind);
        Assert.Equal("legalProcess.R1", error.Rule);
    }
}
