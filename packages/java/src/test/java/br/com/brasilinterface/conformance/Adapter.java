package br.com.brasilinterface.conformance;

import br.com.brasilinterface.Boundary;
import java.lang.reflect.RecordComponent;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.stream.Collectors;
import org.jspecify.annotations.Nullable;

/** JSON to Java conversions for the generated dispatch. A value of the wrong JSON type crashes. */
final class Adapter {
  private Adapter() {}

  /** The string argument at {@code index}. */
  static String text(List<?> args, int index) {
    return (String) args.get(index);
  }

  /** The whole-number argument at {@code index}. */
  static long number(List<?> args, int index) {
    return (Long) args.get(index);
  }

  /** A JSON object argument at {@code index}. It may name only the components of {@code record}. */
  static Map<?, ?> object(String fn, List<?> args, int index, Class<?> record) {
    Map<?, ?> json = (Map<?, ?>) args.get(index);
    Set<String> names =
        Arrays.stream(record.getRecordComponents())
            .map(RecordComponent::getName)
            .collect(Collectors.toSet());
    for (Object key : json.keySet()) {
      if (!names.contains(key)) {
        throw Boundary.invalid(fn, (String) key, "unknown field " + key);
      }
    }
    return json;
  }

  /**
   * A required text field of a JSON object. A missing or null field is empty text, which no rule
   * takes.
   */
  static String field(Map<?, ?> json, String key) {
    Object value = json.get(key);
    return value == null ? "" : (String) value;
  }

  /** An optional text field, or empty when the request leaves it out or sends null. */
  static Optional<String> string(Map<?, ?> options, String key) {
    return Optional.ofNullable((String) options.get(key));
  }

  /** A boolean option, or empty when the request leaves it out. */
  static Optional<Boolean> flag(Map<?, ?> options, String key) {
    return Optional.ofNullable((Boolean) options.get(key));
  }

  /** An enum option from its JSON string (lower case), or empty when left out. */
  static <E extends Enum<E>> Optional<E> choice(Map<?, ?> options, String key, Class<E> type) {
    return string(options, key).map(v -> Enum.valueOf(type, v.toUpperCase(Locale.ROOT)));
  }

  /** The JSON value of an optional library value: its content, or null when it is empty. */
  static <T> @Nullable T orNull(Optional<T> value) {
    return value.orElse(null);
  }
}
