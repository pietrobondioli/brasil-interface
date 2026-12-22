package br.com.brasilinterface;

import java.util.Optional;

/**
 * The one error type of this package (C-ERR-4). {@link #getFunction()} is the spec id, for example
 * {@code cpf.format}.
 */
public final class BrasilInterfaceException extends RuntimeException {
  private static final long serialVersionUID = 1L;

  private final ErrorKind kind;
  private final String function;
  private final String rule;
  private final String field; // empty for none: Optional is not serializable

  BrasilInterfaceException(ErrorKind kind, String function, String rule, String message) {
    this(kind, function, rule, message, "");
  }

  private BrasilInterfaceException(
      ErrorKind kind, String function, String rule, String message, String field) {
    super(message);
    this.kind = kind;
    this.function = function;
    this.rule = rule;
    this.field = field;
  }

  /**
   * The error for a bad argument, option or record field. {@code field} is its spec name, so no
   * call can leave it out (C-ERR-3).
   */
  static BrasilInterfaceException badArgument(
      String function, String field, String rule, String message) {
    return new BrasilInterfaceException(ErrorKind.INVALID_ARGUMENT, function, rule, message, field);
  }

  /** The stable error kind (C-ERR-1). */
  public ErrorKind getKind() {
    return kind;
  }

  /** The spec id of the function that raised the error, for example {@code cpf.format}. */
  public String getFunction() {
    return function;
  }

  /** The spec id of the rule that failed, for example {@code cpf.R3}. Always set (C-ERR-3). */
  public String getRule() {
    return rule;
  }

  /**
   * The spec name of the argument, option or record field that is wrong, or empty for an error that
   * does not name one. Always set for {@code INVALID_ARGUMENT} (C-ERR-3).
   */
  public Optional<String> getField() {
    return Optional.of(field).filter(name -> !name.isEmpty());
  }
}
