package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * CNPJ, the company number, including the alphanumeric form (cnpj.R1 to cnpj.R13). Test data only.
 */
public final class Cnpj {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(" ./-", true, Pattern.compile("[0-9A-Z]{12}[0-9]{2}"), "cnpj.R1");
  private static final String MASK = "dd.ddd.ddd/dddd-dd";
  private static final int[] W1 = {5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2};
  private static final int[] W2 = {6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2};

  private Cnpj() {}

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

      /** Returns the masked form {@code dd.ddd.ddd/dddd-dd}. Default false. */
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

  /** Whether the value is a valid CNPJ (cnpj.R1 to cnpj.R7). Never throws for a bad value. */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(Cnpj::checkDigitsOk).isPresent();
  }

  /** Formats as {@code AA.AAA.AAA/AAAA-DD} (cnpj.R9). Checks the shape only. */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, Normalise.require("cnpj.format", value, SHAPE));
  }

  /** The canonical 14-character form (cnpj.R10). Checks the shape only. */
  public static String parse(@Nullable String value) {
    return Normalise.require("cnpj.parse", value, SHAPE);
  }

  /** A random valid CNPJ in canonical form. Test data only: it can belong to a real company. */
  public static String generate() {
    return generate(GenerateOptions.builder().build());
  }

  /** A random valid CNPJ, masked when {@code formatted} is set (cnpj.R11). Test data only. */
  public static String generate(GenerateOptions options) {
    boolean formatted = options != null && options.formatted;
    String s = build();
    return formatted ? Digits.mask(MASK, s) : s;
  }

  private static boolean checkDigitsOk(String s) {
    int dv1 = Digits.mod11(Digits.weightedSum(s, 0, W1));
    int dv2 = Digits.mod11(Digits.weightedSum(s, 0, W2));
    return dv1 == Digits.value(s.charAt(12)) && dv2 == Digits.value(s.charAt(13));
  }

  /** Twelve random characters from {@code 0-9A-Z} (DEC-44) plus both check digits. */
  private static String build() {
    String base = Digits.random(12, Digits.ALNUM_UPPER);
    int dv1 = Digits.mod11(Digits.weightedSum(base, 0, W1));
    String head = base + dv1;
    return head + Digits.mod11(Digits.weightedSum(head, 0, W2));
  }
}
