package br.com.brasilinterface.apis;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** A strict JSON reader for the replies. Numbers are Doubles; JSON null reads as {@link #NONE}. */
final class Json {
  /** What a body that is not JSON, or a JSON null, reads as: no reply shape accepts it. */
  static final Object NONE = new Object();

  /**
   * A JSON number as the text the body wrote, from {@link #parseKeepingNumbers}. A JSON string is
   * never one, so no body can fake it (brasilApi.R18).
   */
  record NumberText(String text) {}

  private static final Pattern NUMBER =
      Pattern.compile("-?(?:0|[1-9][0-9]*)(?:\\.[0-9]+)?(?:[eE][+-]?[0-9]+)?");
  private static final Pattern ESCAPE = Pattern.compile("\\\\(u[0-9a-fA-F]{4}|[\"\\\\/bfnrt])");

  // A deeper reply is not JSON of ours. The limit keeps a hostile one from ending the stack.
  private static final int MAX_DEPTH = 100;

  private final String text;
  private final boolean keepNumbers;
  private int at;
  private int depth;

  private Json(String text, boolean keepNumbers) {
    this.text = text;
    this.keepNumbers = keepNumbers;
  }

  /** The value of a whole body, or {@link #NONE} when it is not one JSON value. */
  static Object parseOrNone(String body) {
    return parse(body, false);
  }

  /**
   * As {@link #parseOrNone}, but each number is a {@link NumberText}, so the reader keeps the
   * digits of {@code 0.0000001} and of {@code 1e-3} (brasilApi.R18).
   */
  static Object parseKeepingNumbers(String body) {
    return parse(body, true);
  }

  private static Object parse(String body, boolean keepNumbers) {
    Json reader = new Json(body, keepNumbers);
    try {
      Object value = reader.value();
      reader.skipSpace();
      return reader.at == body.length() ? value : NONE;
    } catch (IllegalArgumentException e) {
      return NONE;
    }
  }

  private Object value() {
    skipSpace();
    if (depth == MAX_DEPTH) {
      throw new IllegalArgumentException("nested too deep");
    }
    depth++;
    Object read = valueAt(peek());
    depth--;
    return read;
  }

  private Object valueAt(char c) {
    return switch (c) {
      case '{' -> object();
      case '[' -> array();
      case '"' -> string();
      case 't' -> literal("true", Boolean.TRUE);
      case 'f' -> literal("false", Boolean.FALSE);
      case 'n' -> literal("null", NONE);
      default -> number();
    };
  }

  private Map<String, Object> object() {
    Map<String, Object> out = new LinkedHashMap<>();
    at++;
    skipSpace();
    if (take('}')) {
      return out;
    }
    do {
      skipSpace();
      String key = string();
      skipSpace();
      expect(':');
      out.put(key, value());
      skipSpace();
    } while (take(','));
    expect('}');
    return out;
  }

  private List<Object> array() {
    List<Object> out = new ArrayList<>();
    at++;
    skipSpace();
    if (take(']')) {
      return out;
    }
    do {
      out.add(value());
      skipSpace();
    } while (take(','));
    expect(']');
    return out;
  }

  private String string() {
    expect('"');
    StringBuilder out = new StringBuilder();
    while (true) {
      char c = peek();
      at++;
      if (c == '"') {
        return out.toString();
      }
      if (c < 0x20) {
        throw new IllegalArgumentException("control character");
      }
      if (c != '\\') {
        out.append(c);
        continue;
      }
      Matcher m = ESCAPE.matcher(text).region(at - 1, text.length());
      if (!m.lookingAt()) {
        throw new IllegalArgumentException("bad escape");
      }
      String code = m.group(1);
      out.append(
          code.charAt(0) == 'u' ? (char) Integer.parseInt(code.substring(1), 16) : unescape(code));
      at = m.end();
    }
  }

  private static char unescape(String code) {
    return switch (code.charAt(0)) {
      case 'b' -> '\b';
      case 'f' -> '\f';
      case 'n' -> '\n';
      case 'r' -> '\r';
      case 't' -> '\t';
      default -> code.charAt(0);
    };
  }

  private Object number() {
    Matcher m = NUMBER.matcher(text).region(at, text.length());
    if (!m.lookingAt()) {
      throw new IllegalArgumentException("not a value");
    }
    at = m.end();
    if (keepNumbers) {
      return new NumberText(m.group());
    }
    return Double.parseDouble(m.group());
  }

  private Object literal(String word, Object value) {
    if (!text.startsWith(word, at)) {
      throw new IllegalArgumentException("not a value");
    }
    at += word.length();
    return value;
  }

  private char peek() {
    if (at >= text.length()) {
      throw new IllegalArgumentException("unexpected end");
    }
    return text.charAt(at);
  }

  private boolean take(char c) {
    if (at < text.length() && text.charAt(at) == c) {
      at++;
      return true;
    }
    return false;
  }

  private void expect(char c) {
    if (!take(c)) {
      throw new IllegalArgumentException("expected " + c);
    }
  }

  private void skipSpace() {
    while (at < text.length() && " \t\n\r".indexOf(text.charAt(at)) >= 0) {
      at++;
    }
  }
}
