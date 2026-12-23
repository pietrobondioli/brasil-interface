using Xunit;

namespace BrasilInterface.Tests;

/// <summary>date.convertToWords: the words of an existing date, and the raise for any other value (date.R21, R22).</summary>
public class DateWordsTests
{
    [Theory]
    [InlineData("2024-01-01", "primeiro de janeiro de dois mil e vinte e quatro")]
    [InlineData("0001-01-01", "primeiro de janeiro de um")]
    public void WritesTheDate(string value, string words) => Assert.Equal(words, BrDate.ConvertToWords(value));

    [Theory]
    [InlineData(null)]
    [InlineData("2024-04-31")]
    public void RaisesInvalidInputForAnythingElse(string? value) =>
        Assert.Equal(ErrorKind.InvalidInput, Assert.Throws<BrasilInterfaceException>(() => BrDate.ConvertToWords(value)).Kind);
}
