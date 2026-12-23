package br.com.brasilinterface.apis.conformance;

import br.com.brasilinterface.apis.Boundary;
import br.com.brasilinterface.apis.ClientOptions;
import java.math.BigInteger;
import java.time.Duration;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.jspecify.annotations.Nullable;

/**
 * JSON to Java conversions for the generated dispatch. An argument of the wrong JSON type crashes;
 * an option of the wrong type is {@code invalid_argument} naming it.
 */
final class Adapter {
  private Adapter() {}

  /** The string argument at {@code index}. */
  static String text(List<?> args, int index) {
    return (String) args.get(index);
  }

  /**
   * The UF argument at {@code index}. One that is not text becomes the empty text, so the library
   * refuses it by its own rule (DEC-333).
   */
  static String uf(List<?> args, int index) {
    return args.get(index) instanceof String s ? s : "";
  }

  /** The whole-number argument at {@code index}. */
  static long number(List<?> args, int index) {
    Object value = args.get(index);
    if (value instanceof BigInteger big) {
      return big.signum() < 0 ? Long.MIN_VALUE : Long.MAX_VALUE;
    }
    if (value instanceof Double whole && whole.doubleValue() == Math.rint(whole.doubleValue())) {
      return (long) whole.doubleValue();
    }
    return (Long) value;
  }

  /**
   * The client options of a request. The protocol counts the timeout in seconds (C-NET-2). Null
   * means the default, as in the builder.
   */
  static ClientOptions clientOptions(String fn, Map<?, ?> options) {
    ClientOptions.Builder builder = ClientOptions.builder();
    option(fn, options, "baseUrl", String.class).ifPresent(builder::baseUrl);
    option(fn, options, "timeout", Number.class)
        .map(seconds -> Duration.ofNanos(Math.round(seconds.doubleValue() * 1e9)))
        .ifPresent(builder::timeout);
    option(fn, options, "userAgent", String.class).ifPresent(builder::userAgent);
    return builder.build();
  }

  /**
   * An enum option, or empty when left out or null. The JSON value is the constant's name in
   * camelCase (VIA_CEP is viaCep). Any other value is {@code invalid_argument} (C-OPT-2).
   */
  static <E extends Enum<E>> Optional<E> choice(
      String fn, Map<?, ?> options, String key, Class<E> type) {
    return option(fn, options, key, String.class)
        .map(
            text ->
                Arrays.stream(type.getEnumConstants())
                    .filter(e -> wire(e).equals(text))
                    .findFirst()
                    .orElseThrow(
                        () -> Boundary.invalid(fn, key, "C-OPT-2", key + " names no value")));
  }

  /** The JSON name of an enum constant: VIA_CEP is viaCep. */
  private static String wire(Enum<?> constant) {
    StringBuilder out = new StringBuilder();
    boolean afterUnderscore = false;
    for (char c : constant.name().toCharArray()) {
      if (c == '_') {
        afterUnderscore = true;
      } else {
        out.append(afterUnderscore ? Character.toUpperCase(c) : Character.toLowerCase(c));
        afterUnderscore = false;
      }
    }
    return out.toString();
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
