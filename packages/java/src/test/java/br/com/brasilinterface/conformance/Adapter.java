package br.com.brasilinterface.conformance;

import br.com.brasilinterface.Boundary;
import java.lang.reflect.RecordComponent;
import java.math.BigInteger;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.stream.Collectors;
import org.jspecify.annotations.Nullable;

/**
 * JSON to Java conversions for the generated dispatch. An argument that is not text, where the
 * function takes a String, is {@link NotText}; an option of the wrong type is {@code
 * invalid_argument} naming it.
 */
final class Adapter {
  /** The rule of a record field of the wrong type. The one record argument is PixCodeInput. */
  private static final String RULE_FIELD = "pixCode.R34";

  private Adapter() {}

  /** The argument at {@code index} is not text, which a Java String cannot hold (C-NORM-1). */
  static final class NotText extends RuntimeException {
    private static final long serialVersionUID = 1L;

    /** The position of the argument. */
    final int index;

    NotText(int index) {
      super("not representable: argument " + index + " is a String in Java");
      this.index = index;
    }
  }

  /** The text argument at {@code index}. Null stays null: the library refuses it by its rule. */
  static @Nullable String text(List<?> args, int index) {
    Object value = args.get(index);
    if (value == null || value instanceof String) {
      return (String) value;
    }
    throw new NotText(index);
  }

  /**
   * The whole-number argument at {@code index}. A whole float (2.0, 1e20) or a number past the long
   * range saturates at the ends of the range. Any other value is -1, which no function takes, so
   * the library's own rule answers (DEC-336).
   */
  static long number(List<?> args, int index) {
    Object value = args.get(index);
    if (value instanceof BigInteger big) {
      return big.signum() < 0 ? Long.MIN_VALUE : Long.MAX_VALUE;
    }
    if (value instanceof Double real && real.doubleValue() == Math.rint(real.doubleValue())) {
      return (long) real.doubleValue();
    }
    return value instanceof Long whole ? whole : -1;
  }

  /** A JSON object argument at {@code index}. It may name only the components of {@code record}. */
  static Map<?, ?> object(String fn, List<?> args, int index, Class<?> record) {
    if (!(args.get(index) instanceof Map<?, ?> json)) {
      throw Boundary.invalid(fn, "fields", RULE_FIELD, "fields is not an object");
    }
    Set<String> names =
        Arrays.stream(record.getRecordComponents())
            .map(RecordComponent::getName)
            .collect(Collectors.toSet());
    for (Object key : json.keySet()) {
      if (!names.contains(key)) {
        throw Boundary.invalid(fn, (String) key, "C-OPT-1", "unknown field " + key);
      }
    }
    return json;
  }

  /** A required text field of a JSON object. One that is missing, null or not text is refused. */
  static String field(Map<?, ?> json, String fn, String key) {
    return string(json, fn, key)
        .orElseThrow(() -> Boundary.invalid(fn, key, RULE_FIELD, key + " is required"));
  }

  /** An optional text field, or empty when the request leaves it out or sends null. */
  static Optional<String> string(Map<?, ?> json, String fn, String key) {
    Object value = json.get(key);
    if (value != null && !(value instanceof String)) {
      throw Boundary.invalid(fn, key, RULE_FIELD, key + " is not text");
    }
    return Optional.ofNullable((String) value);
  }

  /** An optional text option, or empty when the request leaves it out or sends null (C-OPT-2). */
  static Optional<String> string(String fn, Map<?, ?> options, String key) {
    return option(fn, options, key, String.class);
  }

  /**
   * The UF argument at {@code index}. One that is not text becomes the empty text, so the library
   * refuses it by its own rule (DEC-333).
   */
  static String uf(List<?> args, int index) {
    return args.get(index) instanceof String s ? s : "";
  }

  /** The {@code uf} option: not text is the empty text, as for an argument (DEC-333). */
  static Optional<String> uf(Map<?, ?> options) {
    return Optional.ofNullable(options.get("uf")).map(v -> v instanceof String s ? s : "");
  }

  /** A boolean option, or empty when the request leaves it out or sends null (DEC-334). */
  static Optional<Boolean> flag(String fn, Map<?, ?> options, String key) {
    return option(fn, options, key, Boolean.class);
  }

  /**
   * An enum option from its JSON string, or empty when left out or null (C-OPT-2). The string is
   * exact, lower case; one that names no variant crashes.
   */
  static <E extends Enum<E>> Optional<E> choice(
      String fn, Map<?, ?> options, String key, Class<E> type) {
    return string(fn, options, key)
        .map(
            text ->
                Arrays.stream(type.getEnumConstants())
                    .filter(e -> e.name().toLowerCase(Locale.ROOT).equals(text))
                    .findFirst()
                    .orElseThrow());
  }

  /** The option as a {@code type}. A value of any other JSON type is {@code invalid_argument}. */
  private static <T> Optional<T> option(String fn, Map<?, ?> options, String key, Class<T> type) {
    Object value = options.get(key);
    if (value != null && !type.isInstance(value)) {
      throw Boundary.invalid(fn, key, "C-OPT-2", key + " has the wrong type");
    }
    return Optional.ofNullable(value).map(type::cast);
  }

  /** The JSON value of an optional library value: its content, or null when it is empty. */
  static <T> @Nullable T orNull(Optional<T> value) {
    return value.orElse(null);
  }
}
