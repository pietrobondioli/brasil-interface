package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** CSOSN, the tax situation code of the Simples Nacional: one of the 10 codes of Annex III-A. */
public final class Csosn {
  // The 10 codes of Annex III-A (R3). Spaces are removed anywhere (R2, C-NORM-3). The CRT is not
  // checked (R4).
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(
          " ", false, Pattern.compile("(?:101|102|103|201|202|203|300|400|500|900)"), "csosn.R3");

  private Csosn() {}

  /**
   * Whether the value is one of the 10 CSOSN codes of Annex III-A (csosn.R5). Never throws because
   * of the value.
   */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).isPresent();
  }
}
