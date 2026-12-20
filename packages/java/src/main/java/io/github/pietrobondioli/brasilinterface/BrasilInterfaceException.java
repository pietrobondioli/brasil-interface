package io.github.pietrobondioli.brasilinterface;

/**
 * The one error type of this package (C-ERR-4). {@link #getFunction()} is the spec id, for example
 * {@code cpf.format}.
 */
public final class BrasilInterfaceException extends RuntimeException {
  private static final long serialVersionUID = 1L;

  private final ErrorKind kind;
  private final String function;

  BrasilInterfaceException(ErrorKind kind, String function, String message) {
    super(message);
    this.kind = kind;
    this.function = function;
  }

  /** The stable error kind (C-ERR-1). */
  public ErrorKind getKind() {
    return kind;
  }

  /** The spec id of the function that raised the error, for example {@code cpf.format}. */
  public String getFunction() {
    return function;
  }
}
