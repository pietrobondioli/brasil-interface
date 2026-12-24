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
