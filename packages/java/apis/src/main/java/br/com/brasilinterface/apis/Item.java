package br.com.brasilinterface.apis;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.function.Function;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * One object of a reply, read field by field. A field that is missing or has the wrong type is
 * upstream (ibge.R12).
 */
final class Item {
  private static final double MAX_SAFE = 9_007_199_254_740_991.0;
  // The key that wraps a number's text (Json.numbersAsText): a JSON escape in the body, the
  // character here.
  static final String NUMBER_KEY = "\u0001";
  private static final Pattern COUNT = Pattern.compile("[0-9]{1,16}");
  private static final long MAX_COUNT = 9_007_199_254_740_991L; // 2^53 - 1 (bcbFocus.R3)
  private static final Pattern SHORT_DECIMAL = Pattern.compile("-?[0-9]+(?:\\.[0-9]+)?");
  private final String fn;
  private final Map<?, ?> fields;

  /** The object {@code value}, or {@code upstream} when it is not an object. */
  Item(String fn, Object value) {
    if (!(value instanceof Map<?, ?> map)) {
      throw Http.mismatch(fn);
    }
    this.fn = fn;
    this.fields = map;
  }

  /** The records of a list reply. Anything but a JSON array is {@code upstream} (C-ERR-2). */
  static <T> List<T> listOf(String fn, Object body, Function<Item, T> read) {
    if (!(body instanceof List<?> items)) {
      throw Http.mismatch(fn);
    }
    List<T> out = new ArrayList<>();
    for (Object raw : items) {
      out.add(read.apply(new Item(fn, raw)));
    }
    return out;
  }

  /** The object field {@code name}. */
  Item item(String name) {
    return new Item(fn, field(name));
  }

  /** The list of object field {@code name}. */
  List<Item> items(String name) {
    if (!(field(name) instanceof List<?> items)) {
      throw Http.mismatch(fn);
    }
    List<Item> out = new ArrayList<>();
    for (Object item : items) {
      out.add(new Item(fn, item));
    }
    return out;
  }

  /** The text field {@code name}. */
  String text(String name) {
    return textOf(fn, field(name));
  }

  /**
   * The text field {@code name} of exactly {@code count} digits, once {@code drop} is removed
   * (brasilApi.R4, R12, R14).
   */
  String digits(String name, int count, String drop) {
    String value = text(name).replace(drop, "");
    if (!value.matches("[0-9]{" + count + "}")) {
      throw Http.mismatch(fn);
    }
    return value;
  }

  /** The text field {@code name}, or empty when the reply sends null. */
  Optional<String> optText(String name) {
    return nullField(name) ? Optional.empty() : Optional.of(text(name));
  }

  /** The whole-number field {@code name}, or empty when the reply sends null. */
  Optional<Long> optLong(String name) {
    return nullField(name) ? Optional.empty() : Optional.of(longOf(fn, field(name)));
  }

  /**
   * The number field {@code name} in short decimal form: {@code 13.75}, {@code 13} for {@code
   * 13.0}, never an exponent (brasilApi.R18).
   */
  String decimal(String name) {
    String text = numberText(field(name));
    if (text == null || !SHORT_DECIMAL.matcher(text).matches()) {
      throw Http.mismatch(fn);
    }
    return text.contains(".") ? shortDecimal(text) : text;
  }

  /** As {@link #decimal(String)}, or empty when the reply sends null (bcbPtax.R4, bcbFocus.R3). */
  Optional<String> optDecimal(String name) {
    return nullField(name) ? Optional.empty() : Optional.of(decimal(name));
  }

  /**
   * The count {@code name}: a whole number from 0 to 2^53 - 1, from its decimal text (so {@code
   * 118.0} is 118), or empty when the reply sends null (bcbFocus.R3).
   */
  Optional<Long> optWhole(String name) {
    if (nullField(name)) {
      return Optional.empty();
    }
    String text = decimal(name);
    if (!COUNT.matcher(text).matches() || Long.parseLong(text) > MAX_COUNT) {
      throw Http.mismatch(fn);
    }
    return Optional.of(Long.parseLong(text));
  }

  /**
   * A decimal with a point, without its trailing zeros and then its point: 13.50 is 13.5, 13.0 is
   * 13.
   */
  private static String shortDecimal(String text) {
    int end = text.length();
    while (text.charAt(end - 1) == '0') {
      end--;
    }
    String trimmed = text.substring(0, end);
    return trimmed.endsWith(".") ? trimmed.substring(0, trimmed.length() - 1) : trimmed;
  }

  /** The text of a number that keeps its text (Json.numbersAsText), or null for any other value. */
  private static @Nullable String numberText(Object value) {
    if (!(value instanceof Map<?, ?> map) || map.size() != 1) {
      return null;
    }
    return map.get(NUMBER_KEY) instanceof String text ? text : null;
  }

  /** The list of text field {@code name}. */
  List<String> texts(String name) {
    if (!(field(name) instanceof List<?> items)) {
      throw Http.mismatch(fn);
    }
    List<String> out = new ArrayList<>();
    for (Object item : items) {
      out.add(textOf(fn, item));
    }
    return out;
  }

  /** The {@code id}, as text. The API writes it as a number or as text. */
  String id() {
    Object id = field("id");
    if (id instanceof Double d && d == Math.rint(d) && Math.abs(d) <= MAX_SAFE) {
      return String.valueOf(d.longValue());
    }
    return textOf(fn, id);
  }

  /** A field, or {@link Json#NONE} when the object has none: no reply shape accepts that. */
  private Object field(String name) {
    return Optional.<Object>ofNullable(fields.get(name)).orElse(Json.NONE);
  }

  /** Whether the field is null. A field the object does not have is upstream (C-ERR-2). */
  private boolean nullField(String name) {
    if (!fields.containsKey(name)) {
      throw Http.mismatch(fn);
    }
    return field(name) == Json.NONE;
  }

  private static String textOf(String fn, Object value) {
    if (value instanceof String s) {
      return s;
    }
    throw Http.mismatch(fn);
  }

  private static long longOf(String fn, Object value) {
    if (value instanceof Double d && d == Math.rint(d) && Math.abs(d) <= MAX_SAFE) {
      return d.longValue();
    }
    throw Http.mismatch(fn);
  }
}
