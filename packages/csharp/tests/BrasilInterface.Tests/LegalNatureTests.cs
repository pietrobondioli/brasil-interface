using Xunit;

namespace BrasilInterface.Tests;

/// <summary>legalNature: the table lookup, the NNN-D mask, the canonical form, the lists, and the kind, function and rule of each raise.</summary>
public class LegalNatureTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("206-2")]
    [InlineData("2062")]
    [InlineData(" 2 06-2 ")]
    [InlineData("\u00A02062\u3000")]
    public void IsValidAcceptsACodeWithOrWithoutTheHyphen(string value) => Assert.True(LegalNature.IsValid(value));

    [Fact]
    public void TheCapCountsCodePointsBeforeTheTrim()
    {
        Assert.True(LegalNature.IsValid("2062" + new string(' ', 252)));
        Assert.False(LegalNature.IsValid(new string(' ', 253) + "2062"));
    }

    [Theory]
    [InlineData("1000")]
    [InlineData("0000")]
    [InlineData("2062x")]
    [InlineData("206.2")]
    [InlineData("206-")]
    [InlineData("20622")]
    [InlineData("206")]
    [InlineData("\uFF12\uFF10\uFF16\uFF12")]
    [InlineData("2\n062")]
    [InlineData("")]
    [InlineData("2_062")]
    public void IsValidIsFalseForAnyCodeOutsideTheTable(string value) => Assert.False(LegalNature.IsValid(value));

    [Fact]
    public void IsValidIsFalseForNullOrOverCap()
    {
        Assert.False(LegalNature.IsValid(null));
        Assert.False(LegalNature.IsValid(string.Concat(Enumerable.Repeat("2062", 65))));
    }

    [Fact]
    public void GetReturnsTheRecordAndTheCategoryOfACode()
    {
        Assert.Equal(
            new LegalNatureInfo("2062", "Sociedade Empresária Limitada", "2"),
            LegalNature.Get("2062"));
        Assert.Equal("1015", LegalNature.Get("101-5")?.Code);
    }

    [Fact]
    public void GetAndGetDescriptionAreNullOutsideTheTable()
    {
        Assert.Null(LegalNature.Get("1000"));
        Assert.Null(LegalNature.Get(null));
        Assert.Null(LegalNature.GetDescription("206"));
        Assert.Equal("Sociedade Empresária Limitada", LegalNature.GetDescription("206-2"));
    }

    [Fact]
    public void FormatPrintsTheHyphenAndChecksOnlyTheShape()
    {
        Assert.Equal("206-2", LegalNature.Format("2062"));
        Assert.Equal("100-0", LegalNature.Format("1000"));
        BrasilInterfaceException e = Thrown(() => LegalNature.Format("206.2"));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("legalNature.format", e.Function);
        Assert.Equal("legalNature.R8", e.Rule);
        Assert.Equal("legalNature.R8", Thrown(() => LegalNature.Format(null)).Rule);
        Assert.Equal("legalNature.R8", Thrown(() => LegalNature.Format(new string('2', 257))).Rule);
    }

    [Fact]
    public void ParseGivesTheFourDigitsAndNamesR8ForAWrongShape()
    {
        Assert.Equal("2062", LegalNature.Parse("206-2"));
        BrasilInterfaceException e = Thrown(() => LegalNature.Parse("20622"));
        Assert.Equal("legalNature.parse", e.Function);
        Assert.Equal("legalNature.R8", e.Rule);
    }

    [Fact]
    public void GenerateGivesOneCodeOfTheTable()
    {
        for (int i = 0; i < 20; i++)
        {
            Assert.True(LegalNature.IsValid(LegalNature.Generate()));
        }
    }

    [Fact]
    public void ListGivesTheNinetyTwoRecordsInCodeOrder()
    {
        var codes = LegalNature.List().Select(row => row.Code).ToList();
        Assert.Equal(92, codes.Count);
        Assert.Equal(codes.OrderBy(code => code, StringComparer.Ordinal), codes);
    }

    [Fact]
    public void ListByCategoryGivesOneCategoryAndTrimsIt()
    {
        Assert.Equal(32, LegalNature.ListByCategory("1").Count);
        Assert.Equal(6, LegalNature.ListByCategory(" 4 ").Count);
        Assert.Equal(32, LegalNature.ListByCategory(new string(' ', 256) + "1").Count);
        Assert.All(LegalNature.ListByCategory("5"), row => Assert.Equal("5", row.Category));
    }

    [Theory]
    [InlineData("0")]
    [InlineData("6")]
    [InlineData("")]
    [InlineData("15")]
    [InlineData("1.0")]
    [InlineData("\u0661")]
    public void ListByCategoryRejectsAnythingThatIsNotOneToFiveAsInvalidArgument(string value)
    {
        BrasilInterfaceException e = Thrown(() => LegalNature.ListByCategory(value));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("legalNature.listByCategory", e.Function);
        Assert.Equal("legalNature.R10", e.Rule);
        Assert.Equal("category", e.Field);
    }

    [Fact]
    public void ListByCategoryRejectsNullAsInvalidArgument()
    {
        BrasilInterfaceException e = Thrown(() => LegalNature.ListByCategory(null));
        Assert.Equal(ErrorKind.InvalidArgument, e.Kind);
        Assert.Equal("category", e.Field);
    }
}
