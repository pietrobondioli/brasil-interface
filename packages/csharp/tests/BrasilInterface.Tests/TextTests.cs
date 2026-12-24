using Xunit;

namespace BrasilInterface.Tests;

/// <summary>text.capitalize and text.removeAccents: the letter table, the length cap and the raise of each rule.</summary>
public class TextTests
{
    [Fact]
    public void TheCapIs256CodePointsAndEveryRefusalNamesTextR5()
    {
        Assert.Equal(256, Text.Capitalize(new string('a', 256)).Length);
        foreach (string? value in new string?[] { null, new string('a', 257), "a" + (char)0xD800 })
        {
            Assert.Equal("text.R5", Assert.Throws<BrasilInterfaceException>(() => Text.Capitalize(value)).Rule);
        }
    }

    private const string Astral = "\U00010428";

    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("josé da silva", "José da silva")]
    [InlineData("ápice", "Ápice")]
    [InlineData("ação", "Ação")]
    [InlineData("çá", "Çá")]
    [InlineData("ı", "ı")]
    [InlineData("ßa", "ßa")]
    [InlineData("1a", "1a")]
    [InlineData("  x", "  x")]
    [InlineData("", "")]
    public void CapitalizesOnlyTheFirstLetter(string value, string expected) => Assert.Equal(expected, Text.Capitalize(value));

    [Fact]
    public void LeavesAFirstCharacterThatIsNotALetterOfTheTable()
    {
        Assert.Equal(Astral + "a", Text.Capitalize(Astral + "a"));
    }

    [Theory]
    [InlineData("ação", "acao")]
    [InlineData("AÇÃO", "ACAO")]
    [InlineData("áàâãäçôéêíóõúü", "aaaaacoeeioouu")]
    [InlineData("ÁÀÂÃÄÇÉÊÍÓÔÕÚÜ", "AAAAACEEIOOOUU")]
    [InlineData("ı ß ñ", "ı ß ñ")]
    [InlineData("", "")]
    public void RemovesTheAccentsOfThePortugueseLetters(string value, string expected) => Assert.Equal(expected, Text.RemoveAccents(value));

    [Fact]
    public void KeepsAstralCharactersAndCapsTheLengthAtTwoHundredFiftySixCodePoints()
    {
        Assert.Equal("a" + Astral, Text.RemoveAccents("a" + Astral));
        Assert.Equal(new string('A', 1) + new string('a', 255), Text.Capitalize(new string('a', 256)));
        Assert.Equal(string.Concat(System.Linq.Enumerable.Repeat(Astral, 256)), Text.Capitalize(string.Concat(System.Linq.Enumerable.Repeat(Astral, 256))));
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => Text.Capitalize(new string('a', 257))).Kind);
        Assert.Equal(ErrorKind.InvalidInput, Thrown(() => Text.RemoveAccents(string.Concat(System.Linq.Enumerable.Repeat(Astral, 257)))).Kind);
    }

    [Fact]
    public void RaisesTextRuleFiveForNullAndNamesTheFunction()
    {
        BrasilInterfaceException capitalize = Thrown(() => Text.Capitalize(null));
        Assert.Equal("text.capitalize", capitalize.Function);
        Assert.Equal("text.R5", capitalize.Rule);
        BrasilInterfaceException remove = Thrown(() => Text.RemoveAccents(null));
        Assert.Equal("text.removeAccents", remove.Function);
        Assert.Equal("text.R5", remove.Rule);
    }

    // A Fact, not a Theory: xUnit serializes InlineData during discovery and turns a lone surrogate into U+FFFD.
    [Fact]
    public void ALoneSurrogateIsNotText()
    {
        foreach (string value in new[] { "\uD800a", "a\uDC00", "a\uD800" })
        {
            Assert.Equal(ErrorKind.InvalidInput, Assert.Throws<BrasilInterfaceException>(() => Text.Capitalize(value)).Kind);
            Assert.Equal(ErrorKind.InvalidInput, Assert.Throws<BrasilInterfaceException>(() => Text.RemoveAccents(value)).Kind);
        }
    }

    [Fact]
    public void AValidSurrogatePairIsText() => Assert.Equal("\U0001F600", Text.Capitalize("\U0001F600"));
}
