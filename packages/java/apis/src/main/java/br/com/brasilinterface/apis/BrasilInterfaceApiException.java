package br.com.brasilinterface.apis;

import java.time.Duration;
import java.util.Optional;

/**
 * The one error type of this package (C-ERR-4). {@link #getFunction()} is the spec id, for example
 * {@code ibge.listStates}.
 */
public final class BrasilInterfaceApiException extends RuntimeException {
  private static final long serialVersionUID = 1L;
  private static final Duration NO_WAIT = Duration.ofSeconds(-1);

  private final ApiErrorKind kind;
  private final String function;
  private final String rule;
  // Empty and negative for none: Optional is not serializable.
  private final String field;
  private final Duration retryAfter;

  BrasilInterfaceApiException(
      ApiErrorKind kind,
      String function,
      String rule,
      String message,
      Optional<String> field,
      Optional<Duration> retryAfter) {
    super(message);
    this.kind = kind;
    this.function = function;
    this.rule = rule;
    this.field = field.orElse("");
    this.retryAfter = retryAfter.orElse(NO_WAIT);
  }

  BrasilInterfaceApiException(
      ApiErrorKind kind, String function, String rule, String message, Throwable cause) {
    super(message, cause);
    this.kind = kind;
    this.function = function;
    this.rule = rule;
    this.field = "";
    this.retryAfter = NO_WAIT;
  }

  /** The stable error kind (C-ERR-2). */
  public ApiErrorKind getKind() {
    return kind;
  }

  /** The spec id of the function that raised the error, for example {@code ibge.listStates}. */
  public String getFunction() {
    return function;
  }

  /** The spec id of the rule that failed, for example {@code bcbSgs.R7}. Always set (C-ERR-3). */
  public String getRule() {
    return rule;
  }

  /**
   * The spec name of the argument or option that is wrong, or empty for an error that does not name
   * one. Always set for {@code INVALID_ARGUMENT} (C-ERR-3).
   */
  public Optional<String> getField() {
    return Optional.of(field).filter(name -> !name.isEmpty());
  }

  /** On {@code RATE_LIMITED}, how long the API asked to wait, when it said so. */
  public Optional<Duration> getRetryAfter() {
    return Optional.of(retryAfter).filter(wait -> !wait.isNegative());
  }
}
