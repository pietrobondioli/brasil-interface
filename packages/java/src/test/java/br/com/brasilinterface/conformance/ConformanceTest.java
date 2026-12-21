package br.com.brasilinterface.conformance;

import static java.nio.charset.StandardCharsets.UTF_8;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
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
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestFactory;

/**
 * Every spec case through {@link Eval#respond}, the handler the eval program uses, compared the way
 * tools/conformance/run.py {@code check()} compares. Property cases stay with the shared runner.
 */
class ConformanceTest {
  @TestFactory
  Stream<DynamicTest> everyCase() throws IOException {
    // Same skips as run.py: the na_tags of this package, and property cases.
    Map<?, ?> conf = asMap(Json.parse(Files.readString(Path.of("conformance.json"), UTF_8)));
    List<?> naTags = (List<?>) Objects.requireNonNull(conf.get("na_tags"));
    List<DynamicTest> tests = new ArrayList<>();
    for (Path file : caseFiles()) {
      Map<?, ?> doc = asMap(Json.parse(Files.readString(file, UTF_8)));
      if (!"core".equals(doc.get("package"))) {
        continue;
      }
      List<?> cases = (List<?>) Objects.requireNonNull(doc.get("cases"));
      for (Object item : cases) {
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

  private static void check(Map<?, ?> c) {
    Map<String, Object> request = new LinkedHashMap<>();
    request.put("fn", c.get("fn"));
    request.put("args", c.get("args"));
    request.put("options", c.containsKey("options") ? c.get("options") : Map.of());
    Map<?, ?> got = asMap(Json.parse(Eval.respond(Json.write(request))));
    Map<?, ?> expect = asMap(c.get("expect"));
    String fn = (String) c.get("fn");
    if (expect.containsKey("error")) {
      Map<?, ?> error = asMap(expect.get("error"));
      Map<?, ?> seen = asMap(got.get("error"));
      assertEquals(Set.of("error"), got.keySet());
      assertEquals(error.get("kind"), seen.get("kind"));
      assertEquals(fn, seen.get("function"));
      // The C-ERR-3 fields (run.py misshapen): a message, a rule (null for now), a field for
      // invalid_argument.
      assertTrue(seen.keySet().containsAll(Set.of("message", "rule", "field")));
      assertTrue(String.valueOf(seen.get("message")).length() > 0);
      assertNull(seen.get("rule"));
      assertEquals("invalid_argument".equals(seen.get("kind")), seen.get("field") != null);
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

  /** The directory spec/cases, found in the nearest ancestor of the working directory. */
  private static List<Path> caseFiles() throws IOException {
    Path dir = Path.of("").toAbsolutePath();
    while (!Files.isDirectory(dir.resolve("spec/cases"))) {
      dir = Objects.requireNonNull(dir.getParent(), "spec/cases not found above the test");
    }
    try (Stream<Path> files = Files.list(dir.resolve("spec/cases"))) {
      return files.filter(p -> p.toString().endsWith(".json")).sorted().toList();
    }
  }

  private static Map<?, ?> asMap(@Nullable Object value) {
    return (Map<?, ?>) Objects.requireNonNull(value);
  }
}
