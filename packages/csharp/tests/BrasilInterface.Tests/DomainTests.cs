using System.Collections.Generic;
using Xunit;

namespace BrasilInterface.Tests;

public class CpfTests
{
    [Fact]
    public void FormatNamesTheShapeRuleAndGetInfoNamesTheAllSameRule()
    {
        Assert.Equal("cpf.R1", Assert.Throws<BrasilInterfaceException>(() => Cpf.Format("1234")).Rule);
        BrasilInterfaceException e = Assert.Throws<BrasilInterfaceException>(() => Cpf.GetInfo("11111111111"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cpf.R5", e.Rule);
    }

    private static readonly string[] DfGoMsMtTo = ["DF", "GO", "MS", "MT", "TO"];

    [Theory]
    [InlineData("886.771.867-35")]
    [InlineData("17286809725")]
    [InlineData("  172.868.097-25  ")]
    public void IsValidAcceptsSeparatorsAndSpaces(string value) => Assert.True(Cpf.IsValid(value));

    [Theory]
    [InlineData("17286809726")] // check digit
    [InlineData("11111111111")] // all the same digit
    [InlineData("172.868.097-2a")]
    [InlineData(null)]
    public void IsValidIsFalseForBadValues(string? value) => Assert.False(Cpf.IsValid(value));

    [Fact]
    public void IsValidNeedsTheFirstCheckDigitToo()
    {
        Assert.False(Cpf.IsValid("91642478735")); // first check digit wrong
    }

    [Fact]
    public void FormatObfuscatesPositions1to3And10to11() =>
        Assert.Equal("***.868.097-**", Cpf.Format("17286809725", new Cpf.FormatOptions { Obfuscate = true }));

    [Fact]
    public void FormatRejectsBadShapeWithInvalidInput()
    {
        var e = Assert.Throws<BrasilInterfaceException>(() => Cpf.Format("123"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cpf.format", e.Function);
    }

    [Fact]
    public void FormatTakesNullOptionsAsNotGiven() =>
        Assert.Equal(Cpf.Format("17286809725", new Cpf.FormatOptions()), Cpf.Format("17286809725", null));

    [Fact]
    public void GenerateIsAlwaysValid()
    {
        for (int i = 0; i < 200; i++)
        {
            Assert.True(Cpf.IsValid(Cpf.Generate()));
        }

        Assert.True(Cpf.IsValid(Cpf.Generate(new Cpf.GenerateOptions { Formatted = true })));
    }

    [Fact]
    public void GenerateRedrawsAllTheSameDigit()
    {
        // Nine zeros give 00000000000, which is all the same digit (cpf.R5), so the next nine draws are used.
        var draws = TestRandom.Script(0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9);
        Assert.Equal("12345678909", Cpf.Generate(new Cpf.GenerateOptions(), draws));
    }

    [Fact]
    public void GetInfoReturnsFiscalRegionStates()
    {
        CpfInfo info = Cpf.GetInfo("00000000191");
        Assert.Equal("1", info.FiscalRegion);
        Assert.Equal(DfGoMsMtTo, info.States);
    }

    [Fact]
    public void GetInfoRejectsBadCheckDigitWithInvalidCheckDigit()
    {
        var e = Assert.Throws<BrasilInterfaceException>(() => Cpf.GetInfo("17286809726"));
        Assert.Equal(ErrorKind.InvalidCheckDigit, e.Kind);
        Assert.Equal("cpf.R4", e.Rule);
    }

    [Fact]
    public void GetInfoNamesTheFirstCheckDigitThatIsWrong()
    {
        var e = Assert.Throws<BrasilInterfaceException>(() => Cpf.GetInfo("91642478735"));
        Assert.Equal("cpf.R3", e.Rule);
    }
}

public class CnpjTests
{
    [Fact]
    public void AlphanumericLowerCaseIsFoldedBeforeCheck()
    {
        Assert.True(Cnpj.IsValid("12.ABC.345/01DE-35"));
        Assert.Equal("12ABC34501DE35", Cnpj.Parse("12abc34501de35"));
        Assert.Equal("12.ABC.345/01DE-35", Cnpj.Format("12ABC34501DE35"));
    }

    [Fact]
    public void FirstCheckDigitIsCheckedToo()
    {
        Assert.False(Cnpj.IsValid("12ABC34501DE25")); // first check digit wrong
    }

    [Fact]
    public void Positions13To14MustBeDigits()
    {
        Assert.False(Cnpj.IsValid("12ABC34501DEA5"));
    }

    [Fact]
    public void GenerateIsAlwaysValid()
    {
        for (int i = 0; i < 200; i++)
        {
            Assert.True(Cnpj.IsValid(Cnpj.Generate()));
        }
    }

    [Fact]
    public void GenerateFormattedUsesTheMask()
    {
        string formatted = Cnpj.Generate(new Cnpj.GenerateOptions { Formatted = true });
        Assert.Matches(@"\A[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}/[0-9A-Z]{4}-\d{2}\z", formatted);
        Assert.True(Cnpj.IsValid(formatted));
    }

    [Fact]
    public void GenerateTakesNullOptionsAsNotGiven() => Assert.True(Cnpj.IsValid(Cnpj.Generate(null)));

    [Fact]
    public void GetInfoSplitsRootBranchAndCheckDigits()
    {
        Assert.Equal(new CnpjInfo("12ABC345", "01DE", "35"), Cnpj.GetInfo("12.ABC.345/01DE-35"));
        Assert.Equal(new CnpjInfo("82694276", "0001", "81"), Cnpj.GetInfo("82694276000181"));
    }

    [Fact]
    public void GetInfoNamesTheRuleOfTheWrongCheckDigit()
    {
        var r6 = Assert.Throws<BrasilInterfaceException>(() => Cnpj.GetInfo("12ABC34501DE36"));
        Assert.Equal(ErrorKind.InvalidCheckDigit, r6.Kind);
        Assert.Equal("cnpj.getInfo", r6.Function);
        Assert.Equal("cnpj.R6", r6.Rule);
        var r5 = Assert.Throws<BrasilInterfaceException>(() => Cnpj.GetInfo("82694276000191"));
        Assert.Equal(ErrorKind.InvalidCheckDigit, r5.Kind);
        Assert.Equal("cnpj.R5", r5.Rule);
    }

    [Fact]
    public void GetInfoChecksTheShapeBeforeTheCheckDigits()
    {
        var e = Assert.Throws<BrasilInterfaceException>(() => Cnpj.GetInfo("12ABC34501DE3"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cnpj.R1", e.Rule);
    }
    [Fact]
    public void ALetterInTheCheckDigitsIsRuleR1() =>
        Assert.Equal("cnpj.R1", Assert.Throws<BrasilInterfaceException>(() => Cnpj.Parse("12ABC3450001A9")).Rule);
}

public class IeTests
{
    [Fact]
    public void FormatNamesTheShapeRuleOfSaoPaulo() =>
        Assert.Equal("ie.R2", Assert.Throws<BrasilInterfaceException>(() => Ie.Format("1234", "SP")).Rule);

    [Fact]
    public void GenerateTreatsNullOptionsAsAbsent() => Assert.False(string.IsNullOrEmpty(Ie.Generate(null)));

    private static readonly string[] UfsOnHold =
    [
        "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB",
        "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SE", "TO",
    ];

    [Fact]
    public void GenerateIsValidForEveryDrawInBothForms()
    {
        var plainOptions = new Ie.GenerateOptions { Uf = "SP" };
        var maskedOptions = new Ie.GenerateOptions { Uf = "SP", Formatted = true };
        for (int i = 0; i < 2000; i++)
        {
            string plain = Ie.Generate(plainOptions);
            Assert.Matches(@"\A\d{12}\z", plain);
            Assert.True(Ie.IsValid(plain, "SP"));
            string masked = Ie.Generate(maskedOptions);
            Assert.Matches(@"\A\d{3}\.\d{3}\.\d{3}\.\d{3}\z", masked);
            Assert.True(Ie.IsValid(masked, "SP"));
        }
    }

    [Fact]
    public void GenerateDrawsASupportedUfWhenUfIsAbsent()
    {
        for (int i = 0; i < 200; i++)
        {
            string value = Ie.Generate();
            Assert.Matches(@"\A\d{12}\z", value);
            Assert.True(Ie.IsValid(value, "SP"));
        }
    }

    [Fact]
    public void GenerateVariesAcrossDraws()
    {
        var values = new HashSet<string>();
        for (int i = 0; i < 2000; i++)
        {
            values.Add(Ie.Generate(new Ie.GenerateOptions { Uf = "SP" }));
        }
        Assert.True(values.Count > 1990, $"{values.Count} distinct values");
    }

    [Theory]
    [MemberData(nameof(UfsOnHoldData))]
    public void GenerateRaisesUnsupportedForEveryUfOnHold(string uf)
    {
        var e = Assert.Throws<BrasilInterfaceException>(() => Ie.Generate(new Ie.GenerateOptions { Uf = uf }));
        Assert.Equal(ErrorKind.Unsupported, e.Kind);
        Assert.Equal("ie.R1", e.Rule);
    }

    public static TheoryData<string> UfsOnHoldData()
    {
        var data = new TheoryData<string>();
        foreach (string uf in UfsOnHold)
        {
            data.Add(uf);
        }

        return data;
    }

    [Fact]
    public void GenerateRaisesInvalidArgumentNamingTheUfForACodeOutsideTheTwentySeven()
    {
        var e = Assert.Throws<BrasilInterfaceException>(() => Ie.Generate(new Ie.GenerateOptions { Uf = "XX" }));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("ie.generate", e.Function);
        Assert.Equal("uf", e.Field);
    }

    [Fact]
    public void GenerateTakesNullOptionsAsNotGiven() => Assert.NotNull(Ie.Generate(null));
}

public class PisTests
{
    [Fact]
    public void FormatNamesTheLengthRule() =>
        Assert.Equal("pis.R1", Assert.Throws<BrasilInterfaceException>(() => Pis.Format("1234")).Rule);

    [Fact]
    public void IsValidRejectsAllZeros()
    {
        Assert.True(Pis.IsValid("100.27230.88-8"));
        Assert.False(Pis.IsValid("00000000000"));
    }

    [Fact]
    public void FormatUsesTheMask()
    {
        Assert.Equal("100.27230.88-8", Pis.Format("10027230888"));
    }

    [Fact]
    public void GenerateFormattedUsesTheMask()
    {
        string formatted = Pis.Generate(new Pis.GenerateOptions { Formatted = true });
        Assert.Matches(@"\A\d{3}\.\d{5}\.\d{2}-\d\z", formatted);
        Assert.True(Pis.IsValid(formatted));
    }

    [Fact]
    public void GenerateRedrawsAllZerosAndKeepsTheDraw()
    {
        // Ten zeros give 00000000000, which is not a PIS (R6), so the next ten draws are used.
        var draws = TestRandom.Script(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 0);
        Assert.Equal("12345678900", Pis.Generate(new Pis.GenerateOptions(), draws));
    }

    [Fact]
    public void GenerateIsAlwaysValid()
    {
        for (int i = 0; i < 200; i++)
        {
            Assert.True(Pis.IsValid(Pis.Generate()));
        }
    }
}

public class CnhTests
{
    [Fact]
    public void ParseNamesTheLengthRule() =>
        Assert.Equal("cnh.R1", Assert.Throws<BrasilInterfaceException>(() => Cnh.Parse("1234567890")).Rule);

    [Theory]
    [InlineData("52361898337")]
    [InlineData("51000004282")]
    public void IsValidUsesTheCustomCheckDigits(string value) => Assert.True(Cnh.IsValid(value));

    [Theory]
    [InlineData("52361898330")]
    [InlineData("00000000000")]
    public void IsValidRejectsBadDigitsAndAllSame(string value) => Assert.False(Cnh.IsValid(value));

    [Fact]
    public void GenerateIsAlwaysValid()
    {
        for (int i = 0; i < 200; i++)
        {
            Assert.True(Cnh.IsValid(Cnh.Generate()));
        }
    }

    [Fact]
    public void GenerateRedrawsAllTheSameDigit()
    {
        // Nine zeros give 00000000000, which is all the same digit (R6), so the next nine draws are used.
        var draws = TestRandom.Script(0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9);
        Assert.Equal("12345678900", Cnh.Generate(draws));
    }
}

public class VoterIdTests
{
    [Fact]
    public void ParseNamesTheLengthRuleAndGetInfoNamesTheUfAndCheckDigitRules()
    {
        Assert.Equal("voterId.R1", Assert.Throws<BrasilInterfaceException>(() => VoterId.Parse("12345")).Rule);
        Assert.Equal("voterId.R4", Assert.Throws<BrasilInterfaceException>(() => VoterId.GetInfo("123456780000")).Rule);
        BrasilInterfaceException dv = Assert.Throws<BrasilInterfaceException>(() => VoterId.GetInfo("102345670389"));
        Assert.Equal("voterId.R6", dv.Rule);
        Assert.Equal("voterId.getInfo", dv.Function);
    }

    [Fact]
    public void GetInfoReturnsUfAndRejectsBadCheckDigitWithInvalidCheckDigit()
    {
        Assert.Equal("RJ", VoterId.GetInfo("102345670388").Uf);
        var e = Assert.Throws<BrasilInterfaceException>(() => VoterId.GetInfo("102345670389"));
        Assert.Equal(ErrorKind.InvalidCheckDigit, e.Kind);
    }

    [Fact]
    public void PermissiveAcceptsZeroForSpAndMgRemainderZero()
    {
        Assert.True(VoterId.IsValid("100000010108"));
        Assert.False(VoterId.IsValid("100000010108", new VoterId.IsValidOptions { Mode = Mode.Strict }));
    }

    [Fact]
    public void IsValidIsTrueInBothModesForStrictExamples()
    {
        Assert.True(VoterId.IsValid("102345670388"));
        Assert.True(VoterId.IsValid("102345670388", new VoterId.IsValidOptions { Mode = Mode.Strict }));
    }

    [Fact]
    public void UnknownModeIsInvalidArgument()
    {
        var e = Assert.Throws<BrasilInterfaceException>(
            () => VoterId.IsValid("102345670388", new VoterId.IsValidOptions { Mode = (Mode)7 }));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("voterId.isValid", e.Function);
    }

    [Fact]
    public void UfCodeOutsideRangeIsInvalid()
    {
        Assert.False(VoterId.IsValid("102345670088"));
    }

    [Fact]
    public void GenerateIsValidInStrictMode()
    {
        for (int i = 0; i < 200; i++)
        {
            Assert.True(VoterId.IsValid(VoterId.Generate(), new VoterId.IsValidOptions { Mode = Mode.Strict }));
        }
    }
    [Fact]
    public void GetInfoNamesTheRuleOfAWrongFirstCheckDigit() =>
        Assert.Equal("voterId.R5", Assert.Throws<BrasilInterfaceException>(() => VoterId.GetInfo("102345670399")).Rule);

    [Fact]
    public void AnUnknownModeIsInvalidArgumentNamingTheMode()
    {
        BrasilInterfaceException e = Assert.Throws<BrasilInterfaceException>(() => VoterId.IsValid("102345670389", new VoterId.IsValidOptions { Mode = (Mode)99 }));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("voterId.isValid", e.Function);
        Assert.Equal("mode", e.Field);
        Assert.Equal("C-OPT-2", e.Rule);
    }
}

public class RenavamTests
{
    [Fact]
    public void SpacesInsideTheCodeAreIgnored()
    {
        string code = Renavam.Generate();
        Assert.True(Renavam.IsValid(code.Insert(4, " ")));
    }

    [Fact]
    public void NineDigitCodesArePaddedToEleven()
    {
        Assert.True(Renavam.IsValid("63977791104"));
        Assert.True(Renavam.IsValid("123456789"));
    }

    [Fact]
    public void OtherLengthsAreInvalid()
    {
        Assert.False(Renavam.IsValid("6397779110"));
        Assert.False(Renavam.IsValid("639777911044"));
    }

    [Fact]
    public void GenerateIsAlwaysValid()
    {
        for (int i = 0; i < 200; i++)
        {
            Assert.True(Renavam.IsValid(Renavam.Generate()));
        }
    }
}
