using Xunit;

namespace BrasilInterface.Tests;

/// <summary>passport: the two letters and six digits, the canonical form, the invalid_input rules, and generate.</summary>
public class PassportTests
{
    [Fact]
    public void ASpaceInsideTheNumberAndDigitsZeroOrNineKeepTheRuleR2()
    {
        // The letters are wrong, so the rule is R2 when the digits after them are 8 characters of 0 to 9.
        foreach (string value in new[] { "1H 123456", "1H000000", "1H999999" })
        {
            Assert.Equal("passport.R2", Assert.Throws<BrasilInterfaceException>(() => Passport.Format(value)).Rule);
        }
    }

    [Theory]
    [InlineData("AB000000")]
    [InlineData("AB999999")]
    public void TheDigitsZeroAndNineAreValid(string value) => Assert.True(Passport.IsValid(value));

    [Theory]
    [InlineData("FH123456")]
    [InlineData("fh123456")]
    [InlineData("FH 123456")]
    [InlineData("OO000000")]
    public void IsValidAcceptsTwoLettersAndSixDigits(string value) => Assert.True(Passport.IsValid(value));

    [Theory]
    [InlineData("AB-123456")]
    [InlineData("FH12345")]
    [InlineData("F1234567")]
    [InlineData("1H123456")]
    [InlineData("FH12345A")]
    [InlineData("ÉH123456")]
    [InlineData("")]
    [InlineData(null)]
    public void IsValidRefusesEveryOtherShape(string? value) => Assert.False(Passport.IsValid(value));

    [Fact]
    public void IsValidRefusesAValueOverTheCap() => Assert.False(Passport.IsValid(new string('A', 257)));

    [Fact]
    public void FormatAndParseGiveTheCanonicalForm()
    {
        Assert.Equal("FH123456", Passport.Format(" fh 123456 "));
        Assert.Equal("AB123456", Passport.Parse("AB 123456"));
    }

    [Theory]
    [InlineData("FH12345", "passport.R1")]
    [InlineData("FH12345A", "passport.R1")]
    [InlineData("1H 23456", "passport.R1")]
    [InlineData("", "passport.R1")]
    [InlineData(null, "passport.R1")]
    [InlineData("1H123456", "passport.R2")]
    [InlineData("F1234567", "passport.R2")]
    [InlineData("ÉH123456", "passport.R2")]
    [InlineData("1H12345A", "passport.R1")]
    [InlineData("FH1234-6", "passport.R1")]
    [InlineData("1\U0001F600123456", "passport.R2")]
    [InlineData("AB-123456", "passport.R1")]
    [InlineData("A-123456", "passport.R2")]
    [InlineData("F\n123456", "passport.R2")]
    public void FormatRaisesInvalidInputNamingTheBrokenRule(string? value, string rule)
    {
        BrasilInterfaceException e = Assert.Throws<BrasilInterfaceException>(() => Passport.Format(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("passport.format", e.Function);
        Assert.Equal(rule, e.Rule);
    }

    [Fact]
    public void ParseRaisesInvalidInputForAValueOverTheCap()
    {
        BrasilInterfaceException e = Assert.Throws<BrasilInterfaceException>(() => Passport.Parse(new string('A', 257)));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("passport.parse", e.Function);
        Assert.Equal("passport.R1", e.Rule);
    }

    [Fact]
    public void GenerateGivesTwoLettersAndSixDigitsThatPassIsValid()
    {
        for (int i = 0; i < 50; i++)
        {
            string value = Passport.Generate();
            Assert.Matches(@"\A[A-Z]{2}[0-9]{6}\z", value);
            Assert.True(Passport.IsValid(value));
        }
    }
}
