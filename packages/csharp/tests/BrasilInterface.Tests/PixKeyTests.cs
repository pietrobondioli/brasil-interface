using Xunit;

namespace BrasilInterface.Tests;

/// <summary>pixKey: the five key types, the rules a value fails, and the DDD table.</summary>
public class PixKeyTests
{
    [Theory]
    [InlineData("+5511987654321", "phone")]
    [InlineData("pix@bcb.gov.br", "email")]
    [InlineData("17286809725", "cpf")]
    [InlineData("82694276000181", "cnpj")]
    [InlineData("123e4567-e89b-12d3-a456-426614174000", "random")]
    public void GetInfoGivesTheTypeOfAValidKey(string value, string type) =>
        Assert.Equal(type, PixKey.GetInfo(value).Type);

    [Fact]
    public void GetInfoNamesTheRuleEachFormatBreaks()
    {
        string longEmail = "a@" + new string('b', 75) + ".com";
        var cases = new (string? Value, string Rule)[]
        {
            (null, "pixKey.R1"),
            ("1234567", "pixKey.R1"),
            ("+5523912345678", "pixKey.R2"),
            ("a b@c.com", "pixKey.R3"),
            (longEmail, "pixKey.R3"),
            ("17286809726", "pixKey.R4"),
            ("1234567890a", "pixKey.R4"),
            ("a1234567830", "pixKey.R4"),
            ("82694276000182", "pixKey.R5"),
            ("8269427600018a", "pixKey.R5"),
            (new string('x', 36), "pixKey.R6"),
            ("@c.com", "pixKey.R9"),
            ("a@b@c.com", "pixKey.R9"),
        };
        foreach ((string? value, string rule) in cases)
        {
            Assert.Equal(rule, Assert.Throws<BrasilInterfaceException>(() => PixKey.GetInfo(value)).Rule);
        }
    }

    [Theory]
    [InlineData("+5523987654321")]
    [InlineData("52998225725")]
    [InlineData("82694276000191")]
    [InlineData("1234567890123a")]
    [InlineData("11111111111")]
    [InlineData("a@@b")]
    [InlineData("pix@")]
    [InlineData(null)]
    public void IsValidRefusesAValueThatBreaksAFormat(string? value) => Assert.False(PixKey.IsValid(value));
}
