using Xunit;

namespace BrasilInterface.Tests;

public class CpfTests
{
    private static readonly string[] DfGoMsMtTo = ["DF", "GO", "MS", "MT", "TO"];

    [Theory]
    [InlineData("111.444.777-35")]
    [InlineData("52998224725")]
    [InlineData("  529.982.247-25  ")]
    public void IsValidAcceptsSeparatorsAndSpaces(string value) => Assert.True(Cpf.IsValid(value));

    [Theory]
    [InlineData("52998224726")] // check digit
    [InlineData("11111111111")] // all the same digit
    [InlineData("529.982.247-2a")]
    [InlineData(null)]
    public void IsValidIsFalseForBadValues(string? value) => Assert.False(Cpf.IsValid(value));

    [Fact]
    public void FormatObfuscatesPositions1to3And10to11() =>
        Assert.Equal("***.982.247-**", Cpf.Format("52998224725", new Cpf.FormatOptions { Obfuscate = true }));

    [Fact]
    public void FormatRejectsBadShapeWithInvalidInput()
    {
        var e = Assert.Throws<BrasilInterfaceException>(() => Cpf.Format("123"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cpf.format", e.Function);
    }

    [Fact]
    public void FormatRejectsNullOptionsWithInvalidArgument()
    {
        var e = Assert.Throws<BrasilInterfaceException>(() => Cpf.Format("52998224725", null!));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("cpf.format", e.Function);
    }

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
    public void GetInfoReturnsFiscalRegionStates()
    {
        CpfInfo info = Cpf.GetInfo("00000000191");
        Assert.Equal("1", info.FiscalRegion);
        Assert.Equal(DfGoMsMtTo, info.States);
    }

    [Fact]
    public void GetInfoRejectsBadCheckDigitWithInvalidCheckDigit()
    {
        var e = Assert.Throws<BrasilInterfaceException>(() => Cpf.GetInfo("52998224726"));
        Assert.Equal(ErrorKind.InvalidCheckDigit, e.Kind);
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
}

public class PisTests
{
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
    [Theory]
    [InlineData("62472927637")]
    [InlineData("54321987682")]
    public void IsValidUsesTheCustomCheckDigits(string value) => Assert.True(Cnh.IsValid(value));

    [Theory]
    [InlineData("62472927630")]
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
}

public class VoterIdTests
{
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
}

public class RenavamTests
{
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
