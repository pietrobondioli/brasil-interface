package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * CNJ process numbers {@code NNNNNNN-DD.AAAA.J.TR.OOOO} (legalProcess.R1 to legalProcess.R9). Test
 * data only.
 */
public final class LegalProcess {
  // Separators (C-NORM-3): hyphen, dot and space. `/` is not a separator.
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(
          "-. ",
          false,
          Pattern.compile("[0-9]{20}"),
          "legalProcess.R1",
          new Normalise.Steps(
              "legalProcess.R2", "legalProcess.R1", "legalProcess.R1", Normalise.DIGIT));
  private static final String MASK = "ddddddd-dd.dddd.d.dd.dddd";

  private LegalProcess() {}

  /**
   * What {@link #getInfo(String)} returns for a valid number (legalProcess.R11). Every field is
   * text, leading zeros kept.
   */
  public record LegalProcessInfo(
      String sequence, String checkDigits, String year, String branch, String court, String unit) {}

  /** Options for {@link #generate(GenerateOptions)}. */
  public static final class GenerateOptions {
    private final boolean formatted;

    private GenerateOptions(boolean formatted) {
      this.formatted = formatted;
    }

    /** A builder with every option at its default. */
    public static Builder builder() {
      return new Builder();
    }

    /** Builds a {@link GenerateOptions}. Every option defaults as documented on its setter. */
    public static final class Builder {
      private boolean formatted;

      private Builder() {}

      /** Returns the masked form {@code NNNNNNN-DD.AAAA.J.TR.OOOO}. Default false. */
      public Builder formatted(boolean value) {
        this.formatted = value;
        return this;
      }

      /** Builds the options. */
      public GenerateOptions build() {
        return new GenerateOptions(formatted);
      }
    }
  }

  /**
   * Whether the value is a CNJ process number with correct check digits (legalProcess.R1 to R6).
   * Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(LegalProcess::valid).isPresent();
  }

  /**
   * Formats as {@code NNNNNNN-DD.AAAA.J.TR.OOOO}. Checks the shape only, not the check digits
   * (legalProcess.R8).
   */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, Normalise.require("legalProcess.format", value, SHAPE));
  }

  /**
   * The canonical 20-digit form (legalProcess.R10). Checks the shape only, not the check digits.
   */
  public static String parse(@Nullable String value) {
    return Normalise.require("legalProcess.parse", value, SHAPE);
  }

  /**
   * Splits a valid number into its parts (legalProcess.R11). Throws for an invalid value and never
   * returns partial info: {@code INVALID_INPUT} for the wrong shape, {@code INVALID_CHECK_DIGIT}
   * when the mod 97 check fails (legalProcess.R12).
   */
  public static LegalProcessInfo getInfo(@Nullable String value) {
    String s = Normalise.require("legalProcess.getInfo", value, SHAPE);
    if (!valid(s)) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_CHECK_DIGIT,
          "legalProcess.getInfo",
          "legalProcess.R4",
          "legalProcess.getInfo: check digits do not match");
    }
    return new LegalProcessInfo(
        s.substring(0, 7),
        s.substring(7, 9),
        s.substring(9, 13),
        s.substring(13, 14),
        s.substring(14, 16),
        s.substring(16, 20));
  }

  /** A number with correct check digits. Test data only. */
  public static String generate() {
    return generate(GenerateOptions.builder().build());
  }

  /**
   * A number with correct check digits (legalProcess.R3, R9): the 18 base digits are uniform random
   * and DD is 98 minus the remainder. Masked when {@code formatted} is set. Test data only: a
   * generated number can match a real case.
   */
  public static String generate(@Nullable GenerateOptions options) {
    boolean formatted = options != null && options.formatted;
    String base = Digits.random(18, Digits.DIGITS);
    int dd = 98 - mod97(base + "00");
    String s = base.substring(0, 7) + (dd < 10 ? "0" : "") + dd + base.substring(7);
    return formatted ? Digits.mask(MASK, s) : s;
  }

  /** The check (legalProcess.R4): NNNNNNN AAAA J TR OOOO DD as one number, mod 97 equals 1. */
  private static boolean valid(String s) {
    return mod97(s.substring(0, 7) + s.substring(9) + s.substring(7, 9)) == 1;
  }

  /** Mod 97 of a digit string, one digit at a time, so the number never leaves int range. */
  private static int mod97(String digits) {
    int r = 0;
    for (int i = 0; i < digits.length(); i++) {
      r = (r * 10 + Digits.value(digits.charAt(i))) % 97;
    }
    return r;
  }
}
