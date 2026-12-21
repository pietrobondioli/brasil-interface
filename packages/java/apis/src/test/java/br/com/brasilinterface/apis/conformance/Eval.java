package br.com.brasilinterface.apis.conformance;

import br.com.brasilinterface.apis.BrasilInterfaceApiException;
import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.OutputStreamWriter;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;

/**
 * The eval program (tools/conformance/PROTOCOL.md) for the apis package: one JSON request per stdin
 * line, one JSON response per stdout line. Only BrasilInterfaceApiException becomes {@code error}.
 */
public final class Eval {
  private Eval() {}

  /** Answers each request line on stdin with one response line on stdout. */
  public static void main(String[] args) throws IOException {
    Writer out = new BufferedWriter(new OutputStreamWriter(System.out, StandardCharsets.UTF_8));
    try (BufferedReader in =
        new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8))) {
      for (String line = in.readLine(); line != null; line = in.readLine()) {
        if (!line.isBlank()) {
          out.write(respond(line));
          out.write('\n');
          out.flush();
        }
      }
    } finally {
      out.close();
    }
  }

  /** The response line for one request line. */
  static String respond(String line) {
    Map<String, Object> reply = new LinkedHashMap<>();
    try {
      Map<?, ?> request = (Map<?, ?>) Objects.requireNonNull(Json.parse(line));
      Object ret = Generated.dispatch(string(request, "fn"), arguments(request), options(request));
      reply.put("returns", ret);
    } catch (BrasilInterfaceApiException e) {
      Map<String, Object> error = new LinkedHashMap<>();
      error.put("kind", e.getKind().name().toLowerCase(Locale.ROOT));
      error.put("function", e.getFunction());
      error.put("message", e.getMessage());
      error.put("rule", e.getRule().orElse(null));
      error.put("field", e.getField().orElse(null));
      // Whole seconds, as the other packages write them (C-NET-3).
      e.getRetryAfter()
          .ifPresent(d -> error.put("retryAfter", Math.round(d.getSeconds() + d.getNano() / 1e9)));
      reply.put("error", error);
    } catch (RuntimeException | Error e) {
      reply.put("crash", e.toString());
    }
    return Json.write(reply);
  }

  private static String string(Map<?, ?> request, String key) {
    return Objects.requireNonNull((String) request.get(key), key);
  }

  private static List<?> arguments(Map<?, ?> request) {
    Object args = request.get("args");
    return args == null ? new ArrayList<>() : (List<?>) args;
  }

  private static Map<?, ?> options(Map<?, ?> request) {
    Object options = request.get("options");
    return options == null ? new LinkedHashMap<>() : (Map<?, ?>) options;
  }
}
