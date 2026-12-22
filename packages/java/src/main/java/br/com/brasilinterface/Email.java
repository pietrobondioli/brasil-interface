package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** E-mail address by the WHATWG syntax, no existence check (email.R1 to email.R12). */
public final class Email {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(
          "",
          false,
          Pattern.compile(
              "[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
                  + "(?:\\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*"),
          "email.R3");

  private Email() {}

  /** Whether the value is an e-mail address by the WHATWG syntax (email.R1 to R9). */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).isPresent();
  }
}
