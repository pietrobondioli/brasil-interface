using Xunit;

namespace BrasilInterface.Tests;

/// <summary>cbo: the six digits or NNNN-NN with spaces, the list check, the cap, the rule of each raise, and the table.</summary>
public class CboTests
{
    private static BrasilInterfaceException Thrown(Action action) => Assert.Throws<BrasilInterfaceException>(action);

    [Theory]
    [InlineData("612510")]
    [InlineData("6125-10")]
    [InlineData(" 6 1 2 5 1 0 ")]
    [InlineData("6125 - 10")]
    public void IsValidAcceptsSixDigitsAndTheHyphenatedFormWithSpacesAnywhere(string value) => Assert.True(Cbo.IsValid(value));

    [Theory]
    [InlineData("6125.10", "cbo.R2")]
    [InlineData("612-510", "cbo.R2")]
    [InlineData("6125-1-0", "cbo.R2")]
    [InlineData("-612510", "cbo.R2")]
    [InlineData("6125_10", "cbo.R2")]
    [InlineData("6125\u00A710", "cbo.R2")] // a section sign
    [InlineData("61251", "cbo.R1")]
    [InlineData("6125100", "cbo.R1")]
    [InlineData("61251A", "cbo.R1")]
    [InlineData("\uFF16125" + "10", "cbo.R1")] // a full-width digit
    [InlineData("6125\u00E910", "cbo.R1")] // an accent
    [InlineData("6125-1", "cbo.R1")]
    [InlineData("\u00B212510", "cbo.R1")] // a superscript two is a number, so R1
    [InlineData("", "cbo.R1")]
    public void MalformedValuesNameTheRuleTheyBreak(string value, string rule)
    {
        Assert.False(Cbo.IsValid(value));
        Assert.Null(Cbo.Get(value));
        BrasilInterfaceException e = Thrown(() => Cbo.Parse(value));
        Assert.Equal(ErrorKind.InvalidInput, e.Kind);
        Assert.Equal("cbo.parse", e.Function);
        Assert.Equal(rule, e.Rule);
        Assert.Equal(rule, Thrown(() => Cbo.Format(value)).Rule);
    }

    [Fact]
    public void NullIsInvalidInputWithTheShapeRule()
    {
        Assert.False(Cbo.IsValid(null));
        Assert.Null(Cbo.Get(null));
        Assert.Equal("cbo.R1", Thrown(() => Cbo.Parse(null)).Rule);
    }

    [Fact]
    public void FormatGivesTheHyphenatedFormAndParseTheSixDigits()
    {
        Assert.Equal("6125-10", Cbo.Format("612510"));
        Assert.Equal("6125-10", Cbo.Format(" 6125-10 "));
        Assert.Equal("612510", Cbo.Parse(" 6125-10 "));
    }

    [Fact]
    public void TheCapCountsBeforeTheTrim()
    {
        Assert.True(Cbo.IsValid(new string(' ', 250) + "010105"));
        Assert.False(Cbo.IsValid(new string(' ', 251) + "010105"));
        Assert.Equal("cbo.R1", Thrown(() => Cbo.Parse(new string(' ', 251) + "010105")).Rule);
    }

    [Fact]
    public void GetReturnsTheRecordAndNullForAnAbsentCode()
    {
        CboInfo? info = Cbo.Get("6125-10");
        Assert.NotNull(info);
        Assert.Equal("612510", info.Code);
        Assert.False(string.IsNullOrEmpty(info.Title));
        Assert.Null(Cbo.Get("999999"));
    }

    [Fact]
    public void TheTableHasEveryRowAndEachIsFound()
    {
        string[] rows = CboCboData.Rows.Split('\n', StringSplitOptions.RemoveEmptyEntries);
        Assert.Equal(2694, rows.Length);
        foreach (string row in rows)
        {
            string[] cells = row.Split('|');
            CboInfo? info = Cbo.Get(cells[0]);
            Assert.NotNull(info);
            Assert.Equal(cells[1], info.Title);
            Assert.True(Cbo.IsValid(cells[0]));
        }
    }
}
