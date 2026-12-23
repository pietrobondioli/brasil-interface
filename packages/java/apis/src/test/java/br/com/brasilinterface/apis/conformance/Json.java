package br.com.brasilinterface.apis.conformance;

import java.math.BigInteger;
import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import org.jspecify.annotations.Nullable;

/**
 * A small JSON reader and writer for the eval program. Objects, arrays, strings, numbers, literals.
 */
final class Json {
  private final String src;
  private int pos;

  private Json(String src) {
    this.src = src;
  }

  /** Parses one JSON value that spans the whole text. Objects keep their key order. */
  static @Nullable Object parse(String text) {
    Json p = new Json(text);
    @Nullable Object value = p.value();
    p.skipWhitespace();
    if (p.pos != text.length()) {
      throw new IllegalArgumentException("trailing data at " + p.pos);
    }
    return value;
  }

  /** Writes a value as one line of JSON. Maps, lists, strings, booleans, numbers and null. */
  static String write(Object value) {
    StringBuilder out = new StringBuilder();
    write(out, value);
    return out.toString();
  }

  private static void write(StringBuilder out, Object value) {
    if (value == null) {
      out.append("null");
    } else if (value instanceof String s) {
      quote(out, s);
    } else if (value instanceof Boolean || value instanceof Number) {
      out.append(value);
    } else if (value instanceof Map<?, ?> map) {
      out.append('{');
      String sep = "";
      for (Map.Entry<?, ?> e : map.entrySet()) {
        out.append(sep);
        quote(out, (String) e.getKey());
        out.append(':');
        write(out, e.getValue());
        sep = ",";
      }
      out.append('}');
    } else if (value instanceof Collection<?> items) {
      out.append('[');
      String sep = "";
      for (Object item : items) {
        out.append(sep);
        write(out, item);
        sep = ",";
      }
      out.append(']');
    } else {
      throw new IllegalArgumentException("not JSON: " + value.getClass());
    }
  }

  private @Nullable Object value() {
    skipWhitespace();
    char c = peek();
    return switch (c) {
      case '{' -> object();
      case '[' -> array();
      case '"' -> string();
      case 't' -> literal("true", Boolean.TRUE);
      case 'f' -> literal("false", Boolean.FALSE);
      case 'n' -> literal("null", null);
      default -> number();
    };
  }

  private Map<String, Object> object() {
    Map<String, Object> out = new LinkedHashMap<>();
    expect('{');
    skipWhitespace();
    if (peek() == '}') {
      pos++;
      return out;
    }
    while (true) {
      skipWhitespace();
      String key = string();
      skipWhitespace();
      expect(':');
      out.put(key, value());
      skipWhitespace();
      if (next() == '}') {
        return out;
      }
      pos--;
      expect(',');
    }
  }

  private List<Object> array() {
    List<Object> out = new ArrayList<>();
    expect('[');
    skipWhitespace();
    if (peek() == ']') {
      pos++;
      return out;
    }
    while (true) {
      out.add(value());
      skipWhitespace();
      if (next() == ']') {
        return out;
      }
      pos--;
      expect(',');
    }
  }

  private String string() {
    expect('"');
    StringBuilder out = new StringBuilder();
    while (true) {
      char c = next();
      if (c == '"') {
        return out.toString();
      }
      if (c != '\\') {
        out.append(c);
      } else {
        escape(out, next());
      }
    }
  }

  private void escape(StringBuilder out, char e) {
    switch (e) {
      case '"', '\\', '/' -> out.append(e);
      case 'b' -> out.append('\b');
      case 'f' -> out.append('\f');
      case 'n' -> out.append('\n');
      case 'r' -> out.append('\r');
      case 't' -> out.append('\t');
      case 'u' -> unicode(out);
      default -> throw new IllegalArgumentException("bad escape at " + pos);
    }
  }

  private void unicode(StringBuilder out) {
    out.append((char) Integer.parseInt(src.substring(pos, pos + 4), 16));
    pos += 4;
  }

  private Object number() {
    int start = pos;
    while (pos < src.length() && "+-.eE0123456789".indexOf(src.charAt(pos)) >= 0) {
      pos++;
    }
    String text = src.substring(start, pos);
    if (text.isEmpty()) {
      throw new IllegalArgumentException("unexpected character at " + pos);
    }
    boolean fractional = text.indexOf('.') >= 0 || text.indexOf('e') >= 0 || text.indexOf('E') >= 0;
    if (fractional) {
      return Double.parseDouble(text);
    }
    // A whole number past the long range (a 20-digit case argument) stays exact as a BigInteger.
    try {
      return Long.parseLong(text);
    } catch (NumberFormatException e) {
      return new BigInteger(text);
    }
  }

  private @Nullable Object literal(String word, @Nullable Object value) {
    if (!src.startsWith(word, pos)) {
      throw new IllegalArgumentException("bad literal at " + pos);
    }
    pos += word.length();
    return value;
  }

  private void skipWhitespace() {
    while (pos < src.length() && " \t\r\n".indexOf(src.charAt(pos)) >= 0) {
      pos++;
    }
  }

  private char peek() {
    if (pos >= src.length()) {
      throw new IllegalArgumentException("unexpected end of input");
    }
    return src.charAt(pos);
  }

  private char next() {
    char c = peek();
    pos++;
    return c;
  }

  private void expect(char c) {
    if (next() != c) {
      throw new IllegalArgumentException("expected '" + c + "' at " + (pos - 1));
    }
  }

  private static void quote(StringBuilder out, String s) {
    out.append('"');
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i);
      if (c == '"' || c == '\\') {
        out.append('\\').append(c);
      } else if (c < 0x20) {
        out.append(String.format(Locale.ROOT, "\\u%04x", (int) c));
      } else {
        out.append(c);
      }
    }
    out.append('"');
  }
}
