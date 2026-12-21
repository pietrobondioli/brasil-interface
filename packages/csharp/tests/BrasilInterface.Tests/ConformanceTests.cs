using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using BrasilInterface.Eval;
using Xunit;

namespace BrasilInterface.Tests;

/// <summary>
/// Every spec case through <see cref="Program.Respond"/>, the handler the eval program uses, judged as
/// tools/conformance/run.py judges it. Property cases stay with the shared runner, and so do the cases
/// tagged with this unit's `na_tags` (conformance.json).
/// </summary>
public class ConformanceTests
{
    /// <summary>(case id, the case as JSON) for every core case in spec/cases that the shared runner does not skip.</summary>
    public static IEnumerable<object[]> Cases()
    {
        HashSet<string> naTags = NaTags();
        foreach (string file in Directory.EnumerateFiles(Ancestor("spec/cases"), "*.json").Order(StringComparer.Ordinal))
        {
            using JsonDocument doc = JsonDocument.Parse(File.ReadAllText(file));
            if (doc.RootElement.GetProperty("package").GetString() != "core")
            {
                continue;
            }

            foreach (JsonElement c in doc.RootElement.GetProperty("cases").EnumerateArray())
            {
                bool naTagged = c.TryGetProperty("tags", out JsonElement tags)
                    && tags.EnumerateArray().Any(tag => naTags.Contains(tag.GetString() ?? ""));
                if (!naTagged && !c.GetProperty("expect").TryGetProperty("property", out _))
                {
                    yield return [c.GetProperty("id").GetString() ?? "", c.GetRawText()];
                }
            }
        }
    }

    [Theory]
    [MemberData(nameof(Cases))]
    public void RespondMatchesTheExpectation(string id, string caseJson)
    {
        using JsonDocument doc = JsonDocument.Parse(caseJson);
        JsonElement c = doc.RootElement;
        string fn = c.GetProperty("fn").GetString() ?? "";
        JsonElement expect = c.GetProperty("expect");

        var request = new JsonObject
        {
            ["fn"] = fn,
            ["args"] = JsonNode.Parse(c.GetProperty("args").GetRawText()),
            ["options"] = JsonNode.Parse(c.TryGetProperty("options", out JsonElement options) ? options.GetRawText() : "{}"),
        };
        JsonObject got = Program.Respond(request.ToJsonString());

        if (expect.TryGetProperty("error", out JsonElement error))
        {
            string kind = error.GetProperty("kind").GetString() ?? "";
            JsonObject? reply = got["error"]?.AsObject();
            Assert.Single(got);
            Assert.NotNull(reply);
            Assert.Equal(kind, reply["kind"]?.GetValue<string>());
            Assert.Equal(fn, reply["function"]?.GetValue<string>());
            string message = reply["message"]?.GetValue<string>() ?? "";
            Assert.StartsWith($"{fn}: ", message, StringComparison.Ordinal);
            Assert.True(message.Length > fn.Length + 2, $"{id}: no text after the function name");
            Assert.True(reply.ContainsKey("rule") && reply["rule"] is null, $"{id}: rule is not null");
            Assert.True(reply.ContainsKey("field"), $"{id}: no field");
            if (kind == "invalid_argument")
            {
                Assert.Matches(@"\A[a-z][A-Za-z0-9]*\z", reply["field"]?.GetValue<string>() ?? "");
            }
        }
        else if (expect.TryGetProperty("matches", out JsonElement matches))
        {
            string text = got["returns"]?.GetValue<string>() ?? "";
            Assert.True(
                got["returns"] is not null && Regex.IsMatch(text, $@"\A(?:{matches.GetString()})\z"),
                $"{id}: {got} does not match /{matches.GetString()}/");
        }
        else
        {
            var want = new JsonObject { ["returns"] = JsonNode.Parse(expect.GetProperty("returns").GetRawText()) };
            Assert.True(JsonNode.DeepEquals(want, got), $"{id}: want {want}, got {got}");
        }
    }

    private static HashSet<string> NaTags()
    {
        using JsonDocument doc = JsonDocument.Parse(File.ReadAllText(Ancestor("conformance.json")));
        return doc.RootElement.GetProperty("na_tags").EnumerateArray().Select(tag => tag.GetString() ?? "").ToHashSet();
    }

    /// <summary>The nearest ancestor of the test binaries that has `relative`. Stryker runs tests from a sandbox under the repo.</summary>
    private static string Ancestor(string relative)
    {
        for (DirectoryInfo? dir = new(AppContext.BaseDirectory); dir is not null; dir = dir.Parent)
        {
            if (File.Exists(Path.Combine(dir.FullName, relative)) || Directory.Exists(Path.Combine(dir.FullName, relative)))
            {
                return Path.Combine(dir.FullName, relative);
            }
        }

        throw new FileNotFoundException($"{relative} not found above the test binaries");
    }
}
