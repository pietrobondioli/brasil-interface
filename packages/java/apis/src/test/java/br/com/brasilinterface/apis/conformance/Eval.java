package br.com.brasilinterface.apis.conformance;

import br.com.brasilinterface.apis.Boundary;
import br.com.brasilinterface.apis.BrasilInterfaceApiException;
import java.io.BufferedWriter;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Scanner;
import java.util.Set;
import org.jspecify.annotations.Nullable;

/**
 * The eval program (tools/conformance/PROTOCOL.md) for the apis package: one JSON request per stdin
 * line, one JSON response per stdout line. Only BrasilInterfaceApiException becomes {@code error}.
 */
public final class Eval {
  private Eval() {}

  /** Answers each request line on stdin with one response line on stdout. */
  public static void main(String[] args) throws IOException {
    Writer out = new BufferedWriter(new OutputStreamWriter(System.out, StandardCharsets.UTF_8));
    try (Scanner in = new Scanner(System.in, StandardCharsets.UTF_8).useDelimiter("\n")) {
      serve(in, out);
    } finally {
      out.close();
    }
  }

  /** Answers each line of {@code in}, whose delimiter is the newline: a CR is part of the line. */
  static void serve(Scanner in, Writer out) throws IOException {
    while (in.hasNext()) {
      String line = in.next();
      if (!line.isBlank()) {
        out.write(respond(line));
        out.write('\n');
        out.flush();
      }
    }
  }

  /** The response line for one request line. */
  static String respond(String line) {
    Map<String, Object> reply = new LinkedHashMap<>();
    try {
      Map<?, ?> request = (Map<?, ?>) Objects.requireNonNull(Json.parse(line));
      String fn = string(request, "fn");
      List<?> args = arguments(request);
      List<String> params =
          Generated.params(fn)
              .orElseThrow(() -> new IllegalArgumentException("unknown function: " + fn));
      if (args.size() > params.size()) {
        String counts = params.size() + " arguments, got " + args.size();
        reply.put("refused", fn + " takes " + counts);
      } else {
        reply.put("returns", send(fn, params, args, options(request, fn), List.of()));
      }
    } catch (Adapter.NotText e) {
      reply.put("refused", e.getMessage());
    } catch (BrasilInterfaceApiException e) {
      Map<String, Object> error = new LinkedHashMap<>();
      error.put("kind", e.getKind().name().toLowerCase(Locale.ROOT));
      error.put("function", e.getFunction());
      error.put("message", e.getMessage());
      error.put("rule", e.getRule());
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

  /**
   * The call. An argument that is not text goes as the empty text, which every function refuses, so
   * an error of an option or of another argument still comes first (C-SIG-12). {@code unsent} names
   * the arguments that already went so.
   */
  private static @Nullable Object send(
      String fn, List<String> params, List<?> args, Map<?, ?> options, List<String> unsent) {
    try {
      return Generated.dispatch(fn, args, options);
    } catch (Adapter.NotText refusal) {
      List<@Nullable Object> sent = new ArrayList<>(args);
      sent.set(refusal.index, "");
      List<String> names = new ArrayList<>(unsent);
      names.add(params.get(refusal.index));
      try {
        send(fn, params, sent, options, names);
      } catch (BrasilInterfaceApiException e) {
        if (e.getField().filter(field -> !names.contains(field)).isPresent()) {
          e.addSuppressed(refusal);
          throw e;
        }
      }
      throw refusal;
    }
  }

  private static String string(Map<?, ?> request, String key) {
    return Objects.requireNonNull((String) request.get(key), key);
  }

  private static List<?> arguments(Map<?, ?> request) {
    Object args = request.get("args");
    return args == null ? new ArrayList<>() : (List<?>) args;
  }

  /**
   * The options of a request. Left out or null means none (DEC-334). Anything else that is not a
   * JSON object, or a key the function does not declare, is {@code invalid_argument} (C-OPT-1).
   */
  private static Map<?, ?> options(Map<?, ?> request, String fn) {
    if (request.get("options") == null) {
      return new LinkedHashMap<>();
    }
    if (!(request.get("options") instanceof Map<?, ?> options)) {
      throw Boundary.invalid(fn, "options", "C-OPT-1", "options must be a JSON object");
    }
    Set<String> declared = Generated.optionKeys(fn);
    for (Object key : options.keySet()) {
      if (!declared.contains(key)) {
        throw Boundary.invalid(fn, (String) key, "C-OPT-1", "unknown option " + key);
      }
    }
    return options;
  }
}
