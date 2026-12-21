package br.com.brasilinterface.apis.conformance;

import br.com.brasilinterface.apis.ClientOptions;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.Optional;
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

  /** The client options of a request. The protocol counts the timeout in seconds (C-NET-2). */
  static ClientOptions clientOptions(Map<?, ?> options) {
    ClientOptions.Builder builder = ClientOptions.builder();
    if (options.get("baseUrl") != null) {
      builder.baseUrl((String) options.get("baseUrl"));
    }
    if (options.get("timeout") != null) {
      double seconds = ((Number) options.get("timeout")).doubleValue();
      builder.timeout(Duration.ofNanos(Math.round(seconds * 1e9)));
    }
    if (options.get("userAgent") != null) {
      builder.userAgent((String) options.get("userAgent"));
    }
    return builder.build();
  }

  /** The JSON value of an optional library value: its content, or null when it is empty. */
  static <T> @Nullable T orNull(Optional<T> value) {
    return value.orElse(null);
  }
}
