package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** PIS and PASEP, the worker number (pis.R1 to pis.R9). Test data only. */
public final class Pis {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(
          " .-",
          false,
          Pattern.compile("[0-9]{11}"),
          "pis.R1",
          new Normalise.Steps("pis.R2", "pis.R1", "pis.R1", Normalise.DIGIT));
  private static final String MASK = "ddd.ddddd.dd-d";
  private static final int[] W = {3, 2, 9, 8, 7, 6, 5, 4, 3, 2};

  private Pis() {}

  /** Options for {@link #generate(GenerateOptions)}. */
  public static final class GenerateOptions {
    private final boolean formatted;

    private GenerateOptions(boolean formatted) {
      this.formatted = formatted;
    }

    /** Options with only {@code formatted} set to true. */
    public static GenerateOptions formatted() {
      return builder().formatted(true).build();
    }

    /** A builder with every option at its default. */
    public static Builder builder() {
      return new Builder();
    }

    /** Builds a {@link GenerateOptions}. Every option defaults as documented on its setter. */
    public static final class Builder {
      private boolean formatted;

      private Builder() {}

      /** Returns the masked form {@code ddd.ddddd.dd-d}. Default false. */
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

  /** Whether the value is a valid PIS (pis.R1 to pis.R6). Never throws for a bad value. */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(Pis::valid).isPresent();
  }

  /** Formats as {@code XXX.XXXXX.XX-X} (pis.R7). Checks the shape only. */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, Normalise.require("pis.format", value, SHAPE));
  }

  /** The canonical 11-digit form (pis.R8). Checks the shape only. */
  public static String parse(@Nullable String value) {
    return Normalise.require("pis.parse", value, SHAPE);
  }

  /** A random valid PIS in canonical form. Test data only. */
  public static String generate() {
    return generate(GenerateOptions.builder().build());
  }

  /** A random valid PIS, masked when {@code formatted} is set (pis.R9). Test data only. */
  public static String generate(GenerateOptions options) {
    boolean formatted = options != null && options.formatted;
    String s;
    do {
      s = build();
    } while (Digits.allSame(s));
    return formatted ? Digits.mask(MASK, s) : s;
  }

  /** Check digit (R3, R4, R5) matches and the digits are not all zero (R6). */
  private static boolean valid(String s) {
    return !Digits.allSame(s) && checkDigitOk(s);
  }

  private static boolean checkDigitOk(String s) {
    return Digits.mod11(Digits.weightedSum(s, 0, W)) == Digits.value(s.charAt(10));
  }

  /** Ten random base digits plus the check digit. May be all zero; the caller rejects that. */
  private static String build() {
    String base = Digits.random(10, Digits.DIGITS);
    return base + Digits.mod11(Digits.weightedSum(base, 0, W));
  }
}
