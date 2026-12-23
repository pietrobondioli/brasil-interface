using Xunit;

namespace BrasilInterface.Tests;

/// <summary>classTrib: the table lookup, the CST of a code, and the null and over-long values.</summary>
public class ClassTribTests
{
    [Theory]
    [InlineData("000001")]
    [InlineData(" 410999 ")]
    [InlineData("41 0999")]
    [InlineData("000006")]
    public void IsValidAcceptsTheCodesOfTheTable(string value) => Assert.True(ClassTrib.IsValid(value));

    [Theory]
    [InlineData("000007")] // not on the page
    [InlineData("999999")]
    [InlineData("000-001")]
    [InlineData("000.001")]
    [InlineData("00001")]
    [InlineData("0000\u00e91")]
    [InlineData("")]
    public void IsValidIsFalseForAnyKeyOutsideTheTable(string value) => Assert.False(ClassTrib.IsValid(value));

    [Fact]
    public void IsValidIsFalseForANullOrAnOverLongValue()
    {
        Assert.False(ClassTrib.IsValid(null));
        Assert.False(ClassTrib.IsValid(new string('0', 257)));
    }

    [Fact]
    public void GetReturnsTheRecordWithItsCst()
    {
        Assert.Equal(
            new ClassTribInfo("550029", "Zona de Processamento de Exportação", "550", "2026-01-01", null),
            ClassTrib.Get("550029"));
        Assert.Equal("410999", ClassTrib.Get("41 0999")?.Code);
        Assert.Equal("410", ClassTrib.Get("41 0999")?.Cst);
    }

    [Theory]
    [InlineData("000007")]
    [InlineData("000-001")]
    [InlineData("")]
    public void GetGivesNullForAKeyWithNoRow(string value) => Assert.Null(ClassTrib.Get(value));

    [Fact]
    public void GetKeepsAnEndedCodeWithItsEndDate()
    {
        Assert.True(ClassTrib.IsValid("220001"));
        Assert.Equal("2025-05-05", ClassTrib.Get("220001")?.ValidFrom);
        Assert.Equal("2026-01-01", ClassTrib.Get("220001")?.ValidUntil);
    }

    [Fact]
    public void GetGivesNullForANullOrAnOverLongValue()
    {
        Assert.Null(ClassTrib.Get(null));
        Assert.Null(ClassTrib.Get(new string('0', 257)));
    }
}
