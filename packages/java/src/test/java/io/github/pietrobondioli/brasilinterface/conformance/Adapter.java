package io.github.pietrobondioli.brasilinterface.conformance;

import java.util.List;
import java.util.Locale;
import java.util.Map;

/** JSON to Java conversions for the generated dispatch. A value of the wrong JSON type crashes. */
final class Adapter {
  private Adapter() {}

  /** The string argument at {@code index}. */
  static String text(List<?> args, int index) {
    return (String) args.get(index);
  }

  /** A boolean option, or {@code fallback} when the request leaves it out. */
  static boolean flag(Map<?, ?> options, String key, boolean fallback) {
    Object value = options.get(key);
    return value == null ? fallback : (Boolean) value;
  }

  /** An enum option from its JSON string (lower case), or {@code fallback} when left out. */
  static <E extends Enum<E>> E choice(Map<?, ?> options, String key, Class<E> type, E fallback) {
    Object value = options.get(key);
    if (value == null) {
      return fallback;
    }
    return Enum.valueOf(type, ((String) value).toUpperCase(Locale.ROOT));
  }
}
