using Xunit;

namespace BrasilInterface.Tests;

public class NormaliseTests
{
    [Fact]
    public void TrimsUnicodeWhiteSpaceButNotByteOrderMark()
    {
        Assert.True(Cpf.IsValid(" 52998224725　"));
        Assert.False(Cpf.IsValid("﻿52998224725"));
    }

    [Fact]
    public void RejectsUnicodeDigits()
    {
        Assert.False(Cpf.IsValid("５２９９８２２４７２５"));
    }

    [Fact]
    public void LengthCapCountsCodePointsBeforeTrim()
    {
        string padded = new string(' ', 300) + "52998224725";
        Assert.False(Cpf.IsValid(padded));
        Assert.Throws<BrasilInterfaceException>(() => Cpf.Parse(padded));
    }

    [Fact]
    public void NullIsNotAValue()
    {
        Assert.False(Cpf.IsValid(null));
        Assert.Throws<BrasilInterfaceException>(() => Cpf.Parse(null));
    }
}
