package br.com.brasilinterface.apis;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * One object of a reply, read field by field. A field that is missing or has the wrong type is
 * upstream (ibge.R12).
 */
final class Item {
  private static final double MAX_SAFE = 9_007_199_254_740_991.0;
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

  /** The object field {@code name}. */
  Item item(String name) {
    return new Item(fn, field(name));
  }

  /** The text field {@code name}. */
  String text(String name) {
    return textOf(fn, field(name));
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

  private static String textOf(String fn, Object value) {
    if (value instanceof String s) {
      return s;
    }
    throw Http.mismatch(fn);
  }
}
