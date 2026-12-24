using System.Text.Json;
using BrasilInterface.Apis.Eval;
using Xunit;

namespace BrasilInterface.Apis.Tests;

/// <summary>A JSON argument that is not a whole number reads as -1, the marker no function takes (DEC-336).</summary>
public class WholeArgTests
{
    [Theory]
    [InlineData("1.5")]
    [InlineData("\"7\"")]
    [InlineData("null")]
    public void ANonWholeArgumentReadsAsMinusOne(string json)
    {
        using var doc = JsonDocument.Parse("{\"args\":[" + json + "]}");
        Assert.Equal(-1, Args.Whole(doc.RootElement, 0));
    }
}
