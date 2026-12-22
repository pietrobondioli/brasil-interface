package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * The ISBN-13: 13 digits with the GS1 prefix 978 or 979 and a mod-10 check digit (isbn.R1 to R5).
 * ISBN-10 is out (DEC-115).
 */
public final class Isbn {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape("- ", false, Pattern.compile("[0-9]{13}"), "isbn.R1");

  private Isbn() {}

  /** The parts of an ISBN-13: the canonical digits, the prefix and the check digit (R8). */
  public record IsbnInfo(String canonical, String prefix, String checkDigit) {}

  /**
   * Whether the value is an ISBN-13 with a 978 or 979 prefix and the right check digit (isbn.R1 to
   * R5). Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(Isbn::checksOk).isPresent();
  }

  /** The 13 digits with no hyphens. Checks the shape only (C-SIG-2). */
  public static String format(@Nullable String value) {
    return Normalise.require("isbn.format", value, SHAPE);
  }

  /** The 13-digit canonical form. Checks the shape only (C-SIG-2). */
  public static String parse(@Nullable String value) {
    return Normalise.require("isbn.parse", value, SHAPE);
  }

  /**
   * The parts of a valid ISBN-13. Throws {@code INVALID_INPUT} for a prefix other than 978 or 979
   * (isbn.R3), and {@code INVALID_CHECK_DIGIT} when the prefix is right and the check digit is
   * wrong (isbn.R4).
   */
  public static IsbnInfo getInfo(@Nullable String value) {
    String s = Normalise.require("isbn.getInfo", value, SHAPE);
    if (!prefixOk(s)) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT,
          "isbn.getInfo",
          "isbn.R3",
          "isbn.getInfo: prefix is not 978 or 979");
    }
    if (!checksOk(s)) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_CHECK_DIGIT,
          "isbn.getInfo",
          "isbn.R4",
          "isbn.getInfo: wrong check digit");
    }
    return new IsbnInfo(s, s.substring(0, 3), s.substring(12));
  }

  private static boolean prefixOk(String s) {
    return s.startsWith("978") || s.startsWith("979");
  }

  private static boolean checksOk(String s) {
    return prefixOk(s) && checkDigit(s) == Digits.value(s.charAt(12));
  }

  /**
   * The check digit: the first 12 digits weighted 1 and 3 alternately from the left, then (10 - S
   * mod 10) mod 10, so a zero sum gives 0 (isbn.R4).
   */
  private static int checkDigit(String s) {
    int sum = 0;
    for (int i = 0; i < 12; i++) {
      sum += Digits.value(s.charAt(i)) * (i % 2 == 0 ? 1 : 3);
    }
    return (10 - sum % 10) % 10;
  }
}
