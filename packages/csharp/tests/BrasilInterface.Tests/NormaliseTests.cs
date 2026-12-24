using Xunit;

namespace BrasilInterface.Tests;

public class NormaliseTests
{
    [Fact]
    public void TrimsUnicodeWhiteSpaceButNotByteOrderMark()
    {
        Assert.True(Cpf.IsValid(" 17286809725　"));
        Assert.False(Cpf.IsValid("﻿17286809725"));
    }

    [Fact]
    public void TrimsEveryUnicodeWhiteSpaceAndNothingElse()
    {
        const string whiteSpace = "\t\n\v\f\r \u0085\u00A0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200A\u2028\u2029\u202F\u205F\u3000";
        const string notWhiteSpace = "\u0008\u000E\u0084\u0086\u00A1\u167F\u1FFF\u200B\u202A\u2030\u205E\u2FFF\u3001\uFEFF";
        foreach (char c in whiteSpace)
        {
            Assert.True(Cpf.IsValid(c + "17286809725" + c), $"U+{(int)c:X4} should be trimmed");
        }

        foreach (char c in notWhiteSpace)
        {
            Assert.False(Cpf.IsValid(c + "17286809725"), $"U+{(int)c:X4} should not be trimmed");
        }
    }

    [Fact]
    public void RejectsUnicodeDigits()
    {
        Assert.False(Cpf.IsValid("１７２８６８０９７２５"));
    }

    [Fact]
    public void LengthCapCountsCodePointsBeforeTrim()
    {
        string padded = new string(' ', 300) + "17286809725";
        Assert.False(Cpf.IsValid(padded));
        Assert.Throws<BrasilInterfaceException>(() => Cpf.Parse(padded));
    }

    [Fact]
    public void BrokenRuleFoldsLettersOfUpperShapes()
    {
        var shape = new Shape("", true, Digits.AlnumUpper, [4], "x.R1", new Steps("x.R2", "x.R3", "x.R5"));
        Assert.Equal("x.R5", Normalise.BrokenRule("ab1", shape)); // folds to AB1, a length of 3
        Assert.Equal("x.R2", Normalise.BrokenRule("ab!2", shape));
    }

    [Fact]
    public void CanonicalFoldsOnlyAsciiLettersOfUpperShapes()
    {
        Assert.Equal("AZB", Normalise.Canonical("azb", new Shape("", true, "AZB", [], "x.R1")));
        Assert.Null(Normalise.Canonical("a", new Shape("", false, "AB", [], "x.R1")));
    }

    [Fact]
    public void BrokenRuleDoesNotFoldLettersOfAShapeThatIsNotUpper()
    {
        Assert.Equal("x.R3", Normalise.BrokenRule("a", new Shape("", false, "AB", [], "x.R1", new Steps("x.R2", "x.R3", "x.R4"))));
    }

    [Fact]
    public void FoldCollapsesEachRunOfSpacesToOne()
    {
        Assert.Equal("a b", Normalise.Fold("a   b"));
        Assert.Equal("ab", Normalise.Fold("ab"));
    }

    [Fact]
    public void AnEmptyCellIsNullAndAnyOtherCellIsKept()
    {
        Assert.Null(Normalise.NullIfEmpty(""));
        Assert.Equal("x", Normalise.NullIfEmpty("x"));
    }

    [Fact]
    public void TheCapAllowsTwoHundredAndFiftySixCodePointsAndCountsAPairOnce()
    {
        Assert.Equal(Cpf.Format("17286809725"), Cpf.Format(new string(' ', 245) + "17286809725"));
        Assert.Throws<BrasilInterfaceException>(() => Cpf.Format(new string(' ', 246) + "17286809725"));

        var emoji = new System.Text.StringBuilder();
        for (int i = 0; i < 200; i++)
        {
            emoji.Append("\U0001F600");
        }

        Assert.Equal("caepf.R2", Assert.Throws<BrasilInterfaceException>(() => Caepf.Format(emoji.ToString())).Rule);

        emoji.Clear();
        for (int i = 0; i < 256; i++)
        {
            emoji.Append("\U0001F600");
        }

        Assert.Equal("caepf.R2", Assert.Throws<BrasilInterfaceException>(() => Caepf.Format(emoji.ToString())).Rule);
    }

    [Fact]
    public void NullIsNotAValue()
    {
        Assert.False(Cpf.IsValid(null));
        Assert.Throws<BrasilInterfaceException>(() => Cpf.Parse(null));
    }
}
