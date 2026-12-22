package br.com.brasilinterface;

/** The JSON boundary's own check (C-OPT-1), raised by the library's error type. */
public final class Boundary {
  private Boundary() {}

  /** The invalid_argument error for a key or options value the function does not take. */
  public static BrasilInterfaceException invalid(
      String fn, String field, String rule, String message) {
    return BrasilInterfaceException.badArgument(fn, field, rule, fn + ": " + message);
  }
}
