using System.Collections.Generic;
using Xunit;

namespace BrasilInterface.Tests;

/// <summary>rg: the per-UF shapes and check digits, the options and UF order of each call, and the rule each raise names.</summary>
public class RgTests
{
    [Fact]
    public void AnUnknownUfNamesItsRuleAndGenerateNamesItsFunction()
    {
        Assert.Equal("C-NORM-9", Assert.Throws<BrasilInterfaceException>(() => Rg.IsValid("12345678", "XX")).Rule);
        Assert.Equal(ErrorKind.InvalidInput, Assert.Throws<BrasilInterfaceException>(() => Rg.Format("A2345678", "SP")).Kind);
        Assert.False(string.IsNullOrEmpty(Rg.Generate(null)));
        Assert.Equal("C-NORM-9", Assert.Throws<BrasilInterfaceException>(() => Rg.Parse("12345678", "XX")).Rule);
    }

    private static readonly Rg.IsValidOptions NoCheck = new() { CheckDigit = false };

    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("120300011", "SP")]
    [InlineData("12.030.001-1", "sp")]
    [InlineData("00001994X", "SP")]
    [InlineData("00001994x", "SP")]
    [InlineData("000000000", "SP")]
    [InlineData("27998111", "RJ")]
    [InlineData("2.799.811-1", "RJ")]
    [InlineData("M27998111", "MG")]
    [InlineData("m-27.998.111", "MG")]
    [InlineData("27998111", "MG")]
    public void IsValidChecksTheCheckDigitOfSpRjAndMg(string value, string uf) =>
        Assert.True(Rg.IsValid(value, uf));

    [Theory]
    [InlineData("120300012", "SP")] // check digit wrong
    [InlineData("00001994", "SP")] // 8 characters
    [InlineData("1203000X1", "SP")] // X before the last place
    [InlineData("1203000A1", "SP")] // a letter
    [InlineData("27998112", "RJ")] // check digit wrong
    [InlineData("2799811", "RJ")] // 7 digits
    [InlineData("2799811X", "RJ")] // X is not an RJ character
    [InlineData("M27998112", "MG")] // check digit wrong
    [InlineData("M2799811", "MG")] // M and 7 digits
    [InlineData("2799811M", "MG")] // M not first
    [InlineData("MM27998111", "MG")] // two Ms
    public void IsValidIsFalseForBadValues(string value, string uf) =>
        Assert.False(Rg.IsValid(value, uf));

    [Fact]
    public void IsValidIsFalseForNullValues()
    {
        Assert.False(Rg.IsValid(null, "SP"));
        Assert.False(Rg.IsValid(null, "AC", NoCheck));
    }

    [Fact]
    public void CheckDigitFalseChecksOnlyTheShape()
    {
        Assert.True(Rg.IsValid("120300012", "SP", NoCheck));
        Assert.False(Rg.IsValid("1203000", "SP", NoCheck));
        Assert.True(Rg.IsValid("27998112", "RJ", NoCheck));
        Assert.True(Rg.IsValid("M27998112", "MG", NoCheck));
        Assert.True(Rg.IsValid("AB-C 12 3", "AC", NoCheck));
        Assert.False(Rg.IsValid("AB_C", "AC", NoCheck));
        Assert.False(Rg.IsValid("   ", "AC", NoCheck));
    }

    [Fact]
    public void IsValidRaisesUnsupportedForOtherUfsWhateverTheValue()
    {
        BrasilInterfaceException e = Thrown(() => Rg.IsValid("ABC123", "AC"));
        Assert.Equal(ErrorKind.Unsupported, e.Kind);
        Assert.Equal("rg.isValid", e.Function);
        Assert.Equal("rg.R9", e.Rule);
        Assert.Equal(ErrorKind.Unsupported, Thrown(() => Rg.IsValid(null, "AC")).Kind);
    }

    [Fact]
    public void IsValidTakesNullOptionsAsNotGiven()
    {
        Assert.True(Rg.IsValid("120300011", "SP", null));
        Assert.Equal("rg.R9", Thrown(() => Rg.IsValid("x", "AC", null)).Rule);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("S")]
    [InlineData("XX")]
    [InlineData("S\u00C3")]
    [InlineData("1P")]
    public void AnUnknownUfIsInvalidArgumentNamingTheUf(string? uf)
    {
        BrasilInterfaceException e = Thrown(() => Rg.Format("120300011", uf));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("uf", e.Field);
        Assert.Equal("C-NORM-9", e.Rule);
        Assert.Equal(ErrorKind.InvalidArgument, Thrown(() => Rg.IsValid("x", uf)).Kind);
        Assert.Equal(ErrorKind.InvalidArgument, Thrown(() => Rg.Parse("x", uf)).Kind);
    }

    [Theory]
    [InlineData("120300011", "SP", "12.030.001-1")]
    [InlineData(" 12-030 001 1 ", " sp ", "12.030.001-1")]
    [InlineData("00001994x", "SP", "00.001.994-X")]
    [InlineData("27998111", "RJ", "2.799.811-1")]
    [InlineData("M-27.998.111", "MG", "M27998111")]
    [InlineData("27998111", "MG", "M27998111")]
    [InlineData("ab-c123", "AC", "ABC123")]
    public void FormatMasksEachUf(string value, string uf, string formatted) =>
        Assert.Equal(formatted, Rg.Format(value, uf));

    [Theory]
    [InlineData("12.030.001-1", "SP", "120300011")]
    [InlineData("00001994x", "SP", "00001994X")]
    [InlineData("2.799.811-1", "RJ", "27998111")]
    [InlineData("27998111", "MG", "M27998111")]
    [InlineData("ab-c123", "AC", "ABC123")]
    public void ParseGivesTheCanonicalForm(string value, string uf, string canonical) =>
        Assert.Equal(canonical, Rg.Parse(value, uf));

    [Fact]
    public void FormatAndParseDoNotCheckTheCheckDigit()
    {
        Assert.Equal("12.030.001-2", Rg.Format("120300012", "SP"));
        Assert.Equal("27998112", Rg.Parse("27998112", "RJ"));
    }

    [Theory]
    [InlineData("12030001", "SP", "rg.R2")] // 8 characters
    [InlineData("1203000X1", "SP", "rg.R2")] // X before the last place
    [InlineData("2799811", "RJ", "rg.R4")] // 7 digits
    [InlineData("2799811", "MG", "rg.R6")] // 7 digits
    [InlineData("M2799811", "MG", "rg.R6")] // M and 7 digits
    [InlineData("AB_C", "AC", "rg.R8")] // a separator that is not one of the three
    [InlineData("", "AC", "rg.R8")]
    [InlineData("   ", "AC", "rg.R8")]
    [InlineData(null, "SP", "rg.R2")]
    public void FormatAndParseNameTheRuleOfTheUf(string? value, string uf, string rule)
    {
        BrasilInterfaceException e = Thrown(() => Rg.Format(value, uf));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("rg.format", e.Function);
        Assert.Equal(rule, e.Rule);
        e = Thrown(() => Rg.Parse(value, uf));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("rg.parse", e.Function);
        Assert.Equal(rule, e.Rule);
    }

    [Fact]
    public void AnOverLongValueIsNotAValueForTheUf()
    {
        Assert.Equal("rg.R2", Thrown(() => Rg.Parse(new string('1', 300), "SP")).Rule);
        Assert.Equal("rg.R8", Thrown(() => Rg.Format(new string('a', 300), "AC")).Rule);
    }

    [Fact]
    public void GenerateDrawsTheUfAndItsCheckDigitIsValid()
    {
        foreach (string uf in new[] { "SP", "RJ", "MG" })
        {
            for (int i = 0; i < 200; i++)
            {
                string plain = Rg.Generate(new Rg.GenerateOptions { Uf = uf });
                Assert.True(Rg.IsValid(plain, uf));
                Assert.Equal(plain, Rg.Parse(plain, uf));
                string masked = Rg.Generate(new Rg.GenerateOptions { Uf = uf, Formatted = true });
                Assert.True(Rg.IsValid(masked, uf));
                Assert.Equal(masked, Rg.Format(Rg.Parse(masked, uf), uf));
            }
        }
    }

    [Fact]
    public void GenerateWithoutUfDrawsSpRjAndMg()
    {
        var drawn = new HashSet<string>();
        for (int i = 0; i < 200; i++)
        {
            string v = Rg.Generate();
            string uf = v.Length == 8 ? "RJ" : v[0] == 'M' ? "MG" : "SP";
            Assert.True(Rg.IsValid(v, uf));
            drawn.Add(uf);
        }

        Assert.Equal(3, drawn.Count);
    }

    [Fact]
    public void GenerateChecksTheUf()
    {
        Assert.NotNull(Rg.Generate(null));
        BrasilInterfaceException bad = Thrown(() => Rg.Generate(new Rg.GenerateOptions { Uf = "XX" }));
        Assert.Equal(ErrorKind.InvalidArgument, bad.Kind);
        Assert.Equal("uf", bad.Field);
        Assert.Equal("C-NORM-9", bad.Rule);
        BrasilInterfaceException other = Thrown(() => Rg.Generate(new Rg.GenerateOptions { Uf = "AC" }));
        Assert.Equal(ErrorKind.Unsupported, other.Kind);
        Assert.Equal("rg.generate", other.Function);
        Assert.Equal("rg.R10", other.Rule);
    }

    [Fact]
    public void GenerateTrimsTheUf() =>
        Assert.StartsWith("M", Rg.Generate(new Rg.GenerateOptions { Uf = " mg " }), StringComparison.Ordinal);

    [Theory]
    [InlineData("X12345678", "SP", "rg.R2")]
    [InlineData("MM1234567", "MG", "rg.R6")]
    public void ParseNamesTheRuleOfAValueTheUfForbids(string value, string uf, string rule) =>
        Assert.Equal(rule, Assert.Throws<BrasilInterfaceException>(() => Rg.Parse(value, uf)).Rule);
}
