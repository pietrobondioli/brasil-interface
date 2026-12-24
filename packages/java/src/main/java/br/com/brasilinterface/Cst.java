package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** ICMS CST: an origin digit from Table A (0 to 8) and a Table B code in force (cst.R1 to R5). */
public final class Cst {
  // R1 and R3 (origin, digit 0 to 8) and R4 (taxation, the 15 codes of Table B in force). Spaces
  // are removed anywhere (R2, C-NORM-3).
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(
          " ",
          false,
          Pattern.compile("[0-8](?:00|02|10|15|20|30|40|41|50|51|53|60|61|70|90)"),
          "cst.R5");

  private Cst() {}

  /**
   * Whether the value is an ICMS CST in force (cst.R5). Never throws because of the value; a null
   * value gives {@code false}.
   */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).isPresent();
  }
}
