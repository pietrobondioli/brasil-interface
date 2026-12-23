using Xunit;

namespace BrasilInterface.Tests;

/// <summary>cep, email and licensePlate: the branches the spec cases do not reach, and the kind, function and rule of each raise.</summary>
public class CepEmailLicensePlateTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Fact]
    public void CepFormatRaisesInvalidInputWithItsRule()
    {
        BrasilInterfaceException e = Thrown(() => Cep.Format("1310100"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cep.format", e.Function);
        Assert.Equal("cep.R1", e.Rule);
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => Cep.Format(null)).Kind);
    }

    [Fact]
    public void CepRejectsNullValuesAndNullOptions()
    {
        Assert.False(Cep.IsValid(null));
        BrasilInterfaceException e = Thrown(() => Cep.Generate(null));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("cep.generate", e.Function);
        Assert.Equal("options", e.Field);
        Assert.NotNull(e.Rule);
    }

    [Fact]
    public void CepGeneratesEightDigitsMaskedOnlyWhenAsked()
    {
        Assert.Matches("^[0-9]{8}$", Cep.Generate());
        Assert.Matches("^[0-9]{5}-[0-9]{3}$", Cep.Generate(new Cep.GenerateOptions { Formatted = true }));
    }

    [Theory]
    [InlineData("pietro@example.com", true)]
    [InlineData("  user@example.com  ", true)]
    [InlineData("user@-example.com", false)]
    [InlineData("user@example.com.", false)]
    [InlineData("", false)]
    public void EmailFollowsTheWhatwgSyntax(string value, bool expected) =>
        Assert.Equal(expected, Email.IsValid(value));

    [Fact]
    public void EmailRejectsNullAndCountsTheCapBeforeTheTrim()
    {
        Assert.False(Email.IsValid(null));
        Assert.True(Email.IsValid(new string('a', 251) + "@b.co"));
        Assert.False(Email.IsValid(new string('a', 252) + "@b.co"));
    }

    [Theory]
    [InlineData("ABC1D23", true)]
    [InlineData("ZZZ1Z99", true)]
    [InlineData("abc-1234", true)]
    [InlineData("ABC1234", true)]
    [InlineData("AB1C234", false)]
    [InlineData("ABC123", false)]
    [InlineData(null, false)]
    public void LicensePlateIsValidInEitherFormat(string? value, bool expected) =>
        Assert.Equal(expected, LicensePlate.IsValid(value));

    [Fact]
    public void LicensePlateFormatMasksLegacyOnly()
    {
        Assert.Equal("ABC-1234", LicensePlate.Format("ABC1234"));
        Assert.Equal("ABC1D23", LicensePlate.Format("abc1d23"));
        BrasilInterfaceException e = Thrown(() => LicensePlate.Format("AB1C234"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("licensePlate.format", e.Function);
        Assert.Equal("licensePlate.R4", e.Rule);
        Assert.Equal("licensePlate.R1", Thrown(() => LicensePlate.Format(null)).Rule);
    }

    [Theory]
    [InlineData("ABC/1234", "licensePlate.R2")]
    [InlineData("abc/1234", "licensePlate.R2")]
    [InlineData("AB\u00C7!D23", "licensePlate.R2")]
    [InlineData("ABC\u00C71234", "licensePlate.R3")]
    [InlineData("ABC123", "licensePlate.R1")]
    public void LicensePlateErrorsNameTheRuleTheValueBreaks(string value, string rule) =>
        Assert.Equal(rule, Thrown(() => LicensePlate.Format(value)).Rule);

    [Fact]
    public void LicensePlateParseReturnsTheCanonicalPlateWithoutMask()
    {
        Assert.Equal("ABC1D23", LicensePlate.Parse("abc-1d23"));
        Assert.Equal("ABC1234", LicensePlate.Parse("ABC 1234"));
        Assert.Equal("ABC1D23", LicensePlate.Parse(" ABC1D23 "));
    }

    [Theory]
    [InlineData("AB\u00C7!D23", "licensePlate.R2")]
    [InlineData("ABC/1234", "licensePlate.R2")]
    [InlineData("ABC1\u00C723", "licensePlate.R3")]
    [InlineData("ABC123", "licensePlate.R1")]
    [InlineData("abc123", "licensePlate.R1")]
    [InlineData("ABC-12", "licensePlate.R1")]
    [InlineData("ABC 12", "licensePlate.R1")]
    [InlineData("abc\u00E9123", "licensePlate.R3")]
    [InlineData("ABC1DE3", "licensePlate.R4")]
    [InlineData("AB1C234", "licensePlate.R4")]
    public void LicensePlateParseNamesTheRuleTheValueBreaks(string value, string rule)
    {
        BrasilInterfaceException e = Thrown(() => LicensePlate.Parse(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("licensePlate.parse", e.Function);
        Assert.Equal(rule, e.Rule);
    }

    [Theory]
    [InlineData("01310/100", "cep.R2")]
    [InlineData("01310-10a", "cep.R3")]
    [InlineData("1310100", "cep.R1")]
    public void CepErrorsNameTheRuleTheValueBreaks(string value, string rule) =>
        Assert.Equal(rule, Thrown(() => Cep.Format(value)).Rule);

    [Fact]
    public void LicensePlateGetFormatNamesTheFormatOrRaises()
    {
        Assert.Equal("mercosul", LicensePlate.GetFormat("ABC1D23").Format);
        Assert.Equal("legacy", LicensePlate.GetFormat("ABC1234").Format);
        BrasilInterfaceException e = Thrown(() => LicensePlate.GetFormat("AB1C234"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("licensePlate.R9", e.Rule);
        Assert.Equal("licensePlate.R1", Thrown(() => LicensePlate.GetFormat(null)).Rule);
    }

    [Fact]
    public void LicensePlateConvertsTheSecondDigitToALetter()
    {
        Assert.Equal("ABC1A34", LicensePlate.ConvertToMercosul("ABC1034"));
        Assert.Equal("ABC1J34", LicensePlate.ConvertToMercosul("ABC1934"));
        Assert.Equal("ABC1D23", LicensePlate.ConvertToMercosul("ABC1D23"));
        BrasilInterfaceException e = Thrown(() => LicensePlate.ConvertToMercosul("AB1C234"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("licensePlate.convertToMercosul", e.Function);
        Assert.Equal("licensePlate.R12", e.Rule);
        Assert.Equal("licensePlate.R1", Thrown(() => LicensePlate.ConvertToMercosul(null)).Rule);
    }

    [Fact]
    public void LicensePlateGenerateDrawsEachFormatAndMasksOnlyLegacy()
    {
        Assert.Matches("^[A-Z]{3}[0-9][A-Z][0-9]{2}$", LicensePlate.Generate());
        Assert.Matches("^[A-Z]{3}[0-9]{4}$", LicensePlate.Generate(new LicensePlate.GenerateOptions { PlateFormat = PlateFormat.Legacy }));
        Assert.Matches("^[A-Z]{3}-[0-9]{4}$", LicensePlate.Generate(new LicensePlate.GenerateOptions { PlateFormat = PlateFormat.Legacy, Formatted = true }));
        Assert.Matches("^[A-Z]{3}[0-9][A-Z][0-9]{2}$", LicensePlate.Generate(new LicensePlate.GenerateOptions { Formatted = true }));
        BrasilInterfaceException e = Thrown(() => LicensePlate.Generate(null));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("licensePlate.generate", e.Function);
        Assert.Equal("options", e.Field);
    }
}
