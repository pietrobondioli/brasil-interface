package br.com.brasilinterface.apis;

import java.time.Duration;
import java.util.Optional;

/**
 * The one error type of this package (C-ERR-4). {@link #getFunction()} is the spec id, for example
 * {@code ibge.listStates}.
 */
public final class BrasilInterfaceApiException extends RuntimeException {
  private static final long serialVersionUID = 1L;

  private final ApiErrorKind kind;
  private final String function;
  private final transient Optional<Duration> retryAfter;

  BrasilInterfaceApiException(
      ApiErrorKind kind, String function, String message, Optional<Duration> retryAfter) {
    super(message);
    this.kind = kind;
    this.function = function;
    this.retryAfter = retryAfter;
  }

  BrasilInterfaceApiException(ApiErrorKind kind, String function, String message, Throwable cause) {
    super(message, cause);
    this.kind = kind;
    this.function = function;
    this.retryAfter = Optional.empty();
  }

  /** The stable error kind (C-ERR-2). */
  public ApiErrorKind getKind() {
    return kind;
  }

  /** The spec id of the function that raised the error. */
  public String getFunction() {
    return function;
  }

  /** On {@code RATE_LIMITED}, how long the API asked to wait, when it said so. */
  public Optional<Duration> getRetryAfter() {
    return retryAfter;
  }
}
