package br.com.brasilinterface.apis;

/** The JSON boundary's own check (C-OPT-1), raised by the clients' error type. */
public final class Boundary {
  private Boundary() {}

  /** The invalid_argument error for a key or options value the function does not take. */
  public static BrasilInterfaceApiException invalid(
      String fn, String field, String rule, String message) {
    return Http.invalidArgument(fn, field, rule, fn + ": " + message);
  }
}
