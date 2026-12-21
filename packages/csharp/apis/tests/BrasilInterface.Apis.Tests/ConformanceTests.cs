using System.Collections.Concurrent;
using System.Diagnostics;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using BrasilInterface.Apis.Eval;
using Xunit;

namespace BrasilInterface.Apis.Tests;

/// <summary>
/// Every apis case through <see cref="Program.RespondAsync"/>, judged as tools/conformance/run.py judges it. The network
/// cases run against tools/replay/server.py, started here as a subprocess; the runner does the same.
/// </summary>
public class ConformanceTests
{
    private static readonly Lazy<(Process Server, string Url)> Replay = new(StartReplay);

    /// <summary>The repository root: the parent of spec/cases.</summary>
    private static readonly string Root = Path.GetFullPath(Path.Combine(Ancestor("spec/cases"), "..", ".."));

    [Fact]
    public async Task EveryApisCaseMatchesItsExpectation()
    {
        HashSet<string> naTags = NaTags();
        var failures = new ConcurrentBag<string>();
        var cases = ApisCases().Where(c => !c.Tags.Overlaps(naTags)).ToList();
        await Task.WhenAll(cases.Select(async c =>
        {
            string? reason = await CheckAsync(c).ConfigureAwait(true);
            if (reason is not null)
            {
                failures.Add($"{c.Id}: {reason}");
            }
        }));
        Assert.Empty(failures);
        Assert.NotEmpty(cases);
    }

    private sealed record Case(string Id, string Fn, string Domain, string? Fixture, JsonElement Json, HashSet<string> Tags);

    private static IEnumerable<Case> ApisCases()
    {
        foreach (string file in Directory.EnumerateFiles(Path.Combine(Root, "spec/cases"), "*.json").Concat(Directory.EnumerateFiles(Path.Combine(Root, "tools/replay/cases"), "*.json")))
        {
            using JsonDocument doc = JsonDocument.Parse(File.ReadAllText(file));
            if (doc.RootElement.GetProperty("package").GetString() != "apis" || doc.RootElement.TryGetProperty("property", out _))
            {
                continue;
            }

            foreach (JsonElement c in doc.RootElement.GetProperty("cases").EnumerateArray())
            {
                if (c.GetProperty("expect").TryGetProperty("property", out _))
                {
                    continue;
                }

                HashSet<string> tags = c.TryGetProperty("tags", out JsonElement t) ? t.EnumerateArray().Select(x => x.GetString() ?? "").ToHashSet() : [];
                string fn = c.GetProperty("fn").GetString() ?? "";
                string? fixture = c.TryGetProperty("fixture", out JsonElement f) ? f.GetString() : null;
                yield return new Case(c.GetProperty("id").GetString() ?? "", fn, fn.Split('.')[0], fixture, c.Clone(), tags);
            }
        }
    }

    /// <summary>The fixture of a case that sends no request: it keeps its own options.baseUrl and is not replayed.</summary>
    private const string NoRequest = "sem-requisicao";

    /// <summary>Null when the case passes, else the reason. A network case is replayed, then its check must be empty.</summary>
    private static async Task<string?> CheckAsync(Case c)
    {
        JsonElement expect = c.Json.GetProperty("expect");
        var options = new JsonObject();
        if (c.Json.TryGetProperty("options", out JsonElement given) && given.ValueKind == JsonValueKind.Object)
        {
            options = JsonNode.Parse(given.GetRawText())!.AsObject();
        }

        string key = $"{c.Id}/{c.Domain}/{c.Fixture}";
        bool replayed = c.Fixture is not null && c.Fixture != NoRequest;
        if (replayed)
        {
            string slash = given.ValueKind == JsonValueKind.Object && given.TryGetProperty("baseUrl", out JsonElement b) && (b.GetString() ?? "").EndsWith('/') ? "/" : "";
            options["baseUrl"] = $"{Replay.Value.Url}/{key}{slash}";
        }

        var request = new JsonObject
        {
            ["fn"] = c.Fn,
            ["args"] = JsonNode.Parse(c.Json.GetProperty("args").GetRawText()),
            ["options"] = options,
        };
        JsonObject got = await Program.RespondAsync(request.ToJsonString()).ConfigureAwait(true);
        string? reason = Judge(c, expect, got);
        if (replayed)
        {
            using var http = new HttpClient();
            string harness = await http.GetStringAsync(new Uri($"{Replay.Value.Url}/_check/{key}")).ConfigureAwait(true);
            return harness.Length == 0 ? reason : harness;
        }

        return reason;
    }

    private static string? Judge(Case c, JsonElement expect, JsonObject got)
    {
        if (expect.TryGetProperty("error", out JsonElement error))
        {
            JsonNode? seen = got["error"];
            bool kindOk = seen?["kind"]?.GetValue<string>() == error.GetProperty("kind").GetString() && seen?["function"]?.GetValue<string>() == c.Fn;
            JsonNode? seenWait = seen?["retryAfter"];
            bool waitOk = !error.TryGetProperty("retryAfter", out JsonElement want)
                || (want.ValueKind == JsonValueKind.Number ? seenWait is not null && Math.Abs(seenWait.GetValue<long>() - want.GetInt64()) <= 2 : seenWait is null);
            return kindOk && waitOk && FiveFields(seen) && got.Count == 1 ? null : $"want error {error}, got {got}";
        }

        if (expect.TryGetProperty("matches", out JsonElement matches))
        {
            string text = got["returns"]?.GetValue<string>() ?? "";
            return got["returns"] is not null && Regex.IsMatch(text, $@"\A(?:{matches.GetString()})\z") ? null : $"{got} does not match";
        }

        var want2 = new JsonObject { ["returns"] = JsonNode.Parse(expect.GetProperty("returns").GetRawText()) };
        return JsonNode.DeepEquals(want2, got) ? null : $"want {want2}, got {got}";
    }

    /// <summary>The C-ERR-3 fields: a message, a rule and a field that are null or present, and a field on every invalid_argument.</summary>
    private static bool FiveFields(JsonNode? seen) =>
        seen is JsonObject e
        && e.ContainsKey("rule") && e["rule"] is null
        && e.ContainsKey("field")
        && !string.IsNullOrEmpty(e["message"]?.GetValue<string>())
        && (e["kind"]?.GetValue<string>() != "invalid_argument" || e["field"] is not null);

    private static (Process, string) StartReplay()
    {
        var info = new ProcessStartInfo("python3", ["-I", "tools/replay/server.py"])
        {
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            UseShellExecute = false,
            WorkingDirectory = Root,
        };
        Process server = Process.Start(info) ?? throw new InvalidOperationException("python3 did not start");
        string line = server.StandardOutput.ReadLine() ?? "";
        return (server, $"http://127.0.0.1:{line.Split(' ')[1]}");
    }

    private static HashSet<string> NaTags()
    {
        using JsonDocument doc = JsonDocument.Parse(File.ReadAllText(Path.Combine(Root, "packages/csharp/apis/conformance.json")));
        return doc.RootElement.GetProperty("na_tags").EnumerateArray().Select(tag => tag.GetString() ?? "").ToHashSet();
    }

    /// <summary>The path under the repository root (the directory that has spec/), or the nearest ancestor of the test binaries that has `relative`.</summary>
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
