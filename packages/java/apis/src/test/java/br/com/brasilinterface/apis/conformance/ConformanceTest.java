package br.com.brasilinterface.apis.conformance;

import static java.nio.charset.StandardCharsets.UTF_8;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.stream.Stream;
import org.jspecify.annotations.Nullable;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestFactory;

/**
 * Every apis case through {@link Eval#respond}, compared the way tools/conformance/run.py {@code
 * check()} compares. A case with a fixture runs against the replay server (tools/replay), and its
 * {@code /_check} verdict must be empty.
 */
class ConformanceTest {
  private static @Nullable Process replay;
  private static String replayUrl = "";

  @BeforeAll
  static void startReplay() throws IOException {
    Process process =
        new ProcessBuilder("python3", "-I", root().resolve("tools/replay/server.py").toString())
            .redirectError(ProcessBuilder.Redirect.INHERIT)
            .start();
    String line =
        new BufferedReader(new InputStreamReader(process.getInputStream(), UTF_8)).readLine();
    assertTrue(line != null && line.startsWith("LISTENING "), () -> "replay server said " + line);
    replayUrl = "http://127.0.0.1:" + line.substring("LISTENING ".length());
    replay = process;
  }

  @AfterAll
  static void stopReplay() throws IOException {
    Process process = Objects.requireNonNull(replay);
    // The server ends when its stdin closes.
    process.getOutputStream().close();
  }

  @TestFactory
  Stream<DynamicTest> everyCase() throws IOException {
    // Same skips as run.py: the na_tags of this package, and property cases.
    Map<?, ?> conf = asMap(Json.parse(Files.readString(Path.of("conformance.json"), UTF_8)));
    List<?> naTags = (List<?>) Objects.requireNonNull(conf.get("na_tags"));
    List<DynamicTest> tests = new ArrayList<>();
    for (Path file : caseFiles()) {
      Map<?, ?> doc = asMap(Json.parse(Files.readString(file, UTF_8)));
      if (!"apis".equals(doc.get("package"))) {
        continue;
      }
      for (Object item : (List<?>) Objects.requireNonNull(doc.get("cases"))) {
        Map<?, ?> c = asMap(item);
        List<?> tags = c.containsKey("tags") ? (List<?>) c.get("tags") : List.of();
        if (Collections.disjoint(naTags, tags) && !asMap(c.get("expect")).containsKey("property")) {
          tests.add(DynamicTest.dynamicTest((String) c.get("id"), () -> check(c)));
        }
      }
    }
    return tests.stream();
  }

  @Test
  void reportsUnknownFunctionAsCrash() {
    Object reply = Json.parse(Eval.respond("{\"fn\":\"nope.fn\"}"));
    assertEquals(
        Map.of("crash", "java.lang.IllegalArgumentException: unknown function: nope.fn"), reply);
  }

  private static void check(Map<?, ?> c) throws IOException, InterruptedException {
    Map<String, Object> request = new LinkedHashMap<>();
    request.put("fn", c.get("fn"));
    request.put("args", c.get("args"));
    String fn = (String) Objects.requireNonNull(c.get("fn"));
    Map<String, Object> options = new LinkedHashMap<>();
    if (c.get("options") instanceof Map<?, ?> given) {
      given.forEach((k, v) -> options.put((String) k, v));
    }
    String key = c.get("id") + "/" + fn.substring(0, fn.indexOf('.')) + "/" + c.get("fixture");
    // A sem-requisicao case names its own baseUrl: it must fail before any request reaches it.
    boolean ownUrl = "sem-requisicao".equals(c.get("fixture")) && options.containsKey("baseUrl");
    if (c.containsKey("fixture") && !ownUrl) {
      options.put(
          "baseUrl",
          replayUrl
              + "/"
              + key
              + (String.valueOf(options.get("baseUrl")).endsWith("/") ? "/" : ""));
    }
    request.put("options", options);
    Map<?, ?> got = asMap(Json.parse(Eval.respond(Json.write(request))));
    if (c.containsKey("fixture")) {
      // The replay's own verdict comes first, as run.py reports it.
      HttpRequest verdict =
          HttpRequest.newBuilder(URI.create(replayUrl + "/_check/" + key)).build();
      String body =
          HttpClient.newHttpClient().send(verdict, HttpResponse.BodyHandlers.ofString()).body();
      assertEquals("", body, () -> "replay verdict for " + key);
    }
    Map<?, ?> expect = asMap(c.get("expect"));
    if (expect.containsKey("error")) {
      Map<?, ?> error = asMap(expect.get("error"));
      assertEquals(Set.of("error"), got.keySet());
      Map<?, ?> seen = asMap(got.get("error"));
      assertEquals(error.get("kind"), seen.get("kind"));
      assertEquals(fn, seen.get("function"));
      // The C-ERR-3 fields (run.py misshapen): a message, a rule, a field for invalid_argument.
      assertTrue(seen.keySet().containsAll(Set.of("message", "rule", "field")));
      assertTrue(String.valueOf(seen.get("message")).length() > 0);
      assertNotNull(seen.get("rule"));
      // C-ERR-3: an invalid_argument names its field. An invalid_input may name one (run.py).
      if ("invalid_argument".equals(seen.get("kind"))) {
        assertNotNull(seen.get("field"));
      }
      // Whole seconds, within one second as run.py allows (RETRY_AFTER_SLACK).
      if (error.get("retryAfter") instanceof Number wantAfter
          && seen.get("retryAfter") instanceof Number seenAfter) {
        assertTrue(Math.abs(wantAfter.doubleValue() - seenAfter.doubleValue()) <= 1, "retryAfter");
      } else if (error.containsKey("retryAfter")) {
        assertEquals(error.get("retryAfter"), seen.get("retryAfter"));
      }
    } else if (expect.containsKey("matches")) {
      Object returns = got.get("returns");
      String regex = (String) expect.get("matches");
      assertTrue(
          returns instanceof String s && Pattern.compile(regex).matcher(s).matches(),
          () -> "got " + got + ", want a match of /" + regex + "/");
    } else {
      assertEquals(Collections.singletonMap("returns", expect.get("returns")), got);
    }
  }

  /** Both case directories of the shared runner: spec/cases and tools/replay/cases. */
  private static List<Path> caseFiles() throws IOException {
    List<Path> files = new ArrayList<>();
    for (String dir : List.of("spec/cases", "tools/replay/cases")) {
      try (Stream<Path> found = Files.list(root().resolve(dir))) {
        found.filter(p -> p.toString().endsWith(".json")).sorted().forEach(files::add);
      }
    }
    return files;
  }

  /** The repository root: the nearest ancestor of the working directory that holds spec/cases. */
  private static Path root() {
    Path dir = Path.of("").toAbsolutePath();
    while (!Files.isDirectory(dir.resolve("spec/cases"))) {
      dir = Objects.requireNonNull(dir.getParent(), "spec/cases not found above the test");
    }
    return dir;
  }

  private static Map<?, ?> asMap(@Nullable Object value) {
    return (Map<?, ?>) Objects.requireNonNull(value);
  }
}
