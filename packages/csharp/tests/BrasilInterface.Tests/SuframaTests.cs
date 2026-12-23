using Xunit;

namespace BrasilInterface.Tests;

/// <summary>suframa: the shape, the check digit, the 00 prefix, and the kind, function and rule of each raise.</summary>
public class SuframaTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("200123459")]
    [InlineData("010234560")]
    [InlineData("600100235")]
    [InlineData("10234560")] // 8 digits, padded to 9 before the check
    [InlineData(" 200123459\n")]
    public void IsValidAcceptsTheWorkedExamples(string value) => Assert.True(Suframa.IsValid(value));

    [Theory]
    [InlineData("200123450")] // check digit wrong
    [InlineData("001234560")] // 00 prefix, even with a right check digit
    [InlineData("12345678")] // 8 digits, padded to 012345678, check digit wrong
    [InlineData("1234567890")] // 10 digits
    [InlineData("")]
    [InlineData("20.012.345-9")] // a separator is not allowed (DEC-155)
    [InlineData("200 123 459")] // an inner space is not allowed
    [InlineData(null)]
    public void IsValidIsFalseForBadValues(string? value) => Assert.False(Suframa.IsValid(value));

    [Fact]
    public void IsValidIsFalseForANonStringValueWithoutThrowing() => Assert.False(Suframa.IsValid(null));

    [Fact]
    public void FormatAndParseGiveTheNineDigitsWithoutCheckingTheCheckDigit()
    {
        Assert.Equal("012345678", Suframa.Format("12345678"));
        Assert.Equal("012345678", Suframa.Parse("12345678"));
        Assert.Equal("200123450", Suframa.Format("200123450"));
    }

    [Theory]
    [InlineData("20.012.345-9", "suframa.R2")] // a symbol
    [InlineData("200 123 459", "suframa.R2")] // an inner space
    [InlineData("12345678A", "suframa.R1")] // a letter
    [InlineData("12345678\u00B2", "suframa.R1")] // a number that is not a decimal digit
    [InlineData("\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668", "suframa.R1")] // non-ASCII digits
    [InlineData("001234560", "suframa.R4")] // a 00 prefix, with a right check digit
    [InlineData("1234567890", "suframa.R1")] // the length
    [InlineData("", "suframa.R1")]
    public void FormatAndParseNameTheRuleTheValueBreaks(string value, string rule)
    {
        Assert.Equal(rule, Thrown(() => Suframa.Format(value)).Rule);
        BrasilInterfaceException e = Thrown(() => Suframa.Parse(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("suframa.parse", e.Function);
        Assert.Equal(rule, e.Rule);
    }

    [Fact]
    public void NullAndOverLongValuesAreInvalidInputWithTheLengthRule()
    {
        Assert.Equal("suframa.R1", Thrown(() => Suframa.Format(null)).Rule);
        Assert.Equal("suframa.R1", Thrown(() => Suframa.Parse(new string('1', 300))).Rule);
    }

    [Fact]
    public void GenerateGivesNineDigitsWithNoZeroZeroPrefixThatPassIsValid()
    {
        for (int i = 0; i < 200; i++)
        {
            string v = Suframa.Generate();
            Assert.Matches("^[0-9]{9}$", v);
            Assert.False(v.StartsWith("00", StringComparison.Ordinal));
            Assert.True(Suframa.IsValid(v));
        }
    }
}
