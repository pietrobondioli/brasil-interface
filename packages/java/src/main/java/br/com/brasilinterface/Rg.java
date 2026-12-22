package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * RG, the state identity card. SP, RJ and MG have shape and check-digit rules (rg.R1 to R7); the
 * other UFs check the shape only (rg.R8).
 */
public final class Rg {
  private static final String[] CHECKED = {"SP", "RJ", "MG"};
  private static final String SEPARATORS = ". -";
  private static final Normalise.Shape SP_SHAPE =
      new Normalise.Shape(SEPARATORS, true, Pattern.compile("[0-9]{8}[0-9X]"), "rg.R2");
  private static final Normalise.Shape RJ_SHAPE =
      new Normalise.Shape(SEPARATORS, true, Pattern.compile("[0-9]{8}"), "rg.R4");
  private static final Normalise.Shape MG_SHAPE =
      new Normalise.Shape(SEPARATORS, true, Pattern.compile("M?[0-9]{8}"), "rg.R6");
  private static final Normalise.Shape OTHER_SHAPE =
      new Normalise.Shape(SEPARATORS, true, Pattern.compile("[A-Z0-9]+"), "rg.R8");
  private static final int[] SP_WEIGHTS = {2, 3, 4, 5, 6, 7, 8, 9};

  private Rg() {}

  /** Options for {@link #isValid(String, String, IsValidOptions)}. */
  public static final class IsValidOptions {
    private final boolean checkDigit;

    private IsValidOptions(boolean checkDigit) {
      this.checkDigit = checkDigit;
    }

    /** A builder with every option at its default. */
    public static Builder builder() {
      return new Builder();
    }

    /** Builds an {@link IsValidOptions}. Every option defaults as documented on its setter. */
    public static final class Builder {
      private boolean checkDigit = true;

      private Builder() {}

      /**
       * Whether to check the check digit (rg.R9). Only SP, RJ and MG have one, so true for another
       * UF raises {@code unsupported}. Default true (DEC-101).
       */
      public Builder checkDigit(boolean value) {
        this.checkDigit = value;
        return this;
      }

      /** Builds the options. */
      public IsValidOptions build() {
        return new IsValidOptions(checkDigit);
      }
    }
  }

  /** Options for {@link #generate(GenerateOptions)}. */
  public static final class GenerateOptions {
    private final @Nullable String uf;
    private final boolean formatted;

    private GenerateOptions(@Nullable String uf, boolean formatted) {
      this.uf = uf;
      this.formatted = formatted;
    }

    /** A builder with every option at its default. */
    public static Builder builder() {
      return new Builder();
    }

    /** Builds a {@link GenerateOptions}. Every option defaults as documented on its setter. */
    public static final class Builder {
      private @Nullable String uf;
      private boolean formatted;

      private Builder() {}

      /** The UF to make: SP, RJ or MG (rg.R10). Unset, one of the three is picked at random. */
      public Builder uf(String value) {
        this.uf = value;
        return this;
      }

      /** Returns the masked form where the UF has one. Default false. */
      public Builder formatted(boolean value) {
        this.formatted = value;
        return this;
      }

      /** Builds the options. */
      public GenerateOptions build() {
        return new GenerateOptions(uf, formatted);
      }
    }
  }

  /**
   * Whether the value has the shape of an RG of the UF, and for SP, RJ and MG its check digit
   * (rg.R1 to R7). Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value, @Nullable String uf) {
    return isValid(value, uf, IsValidOptions.builder().build());
  }

  /** As {@link #isValid(String, String)}, with the check digit option (rg.R9). */
  public static boolean isValid(
      @Nullable String value, @Nullable String uf, @Nullable IsValidOptions options) {
    IsValidOptions o = options != null ? options : IsValidOptions.builder().build();
    String code = Uf.of("rg.isValid", uf, "rg.R1");
    if (o.checkDigit && !hasCheckDigit(code)) {
      throw new BrasilInterfaceException(
          ErrorKind.UNSUPPORTED, "rg.isValid", "rg.R9", "rg.isValid: no check digit for " + code);
    }
    return Normalise.canonical(value, shape(code))
        .filter(s -> !o.checkDigit || checkDigitOk(code, s))
        .isPresent();
  }

  /** Formats the RG of the UF: SP {@code dd.ddd.ddd-d}, RJ {@code d.ddd.ddd-d}, MG unmasked. */
  public static String format(@Nullable String value, @Nullable String uf) {
    String code = Uf.of("rg.format", uf, "rg.R1");
    return mask(code, canonical("rg.format", code, value));
  }

  /** The canonical RG of the UF, MG with its {@code M} (rg.R2 to R8). Checks the shape only. */
  public static String parse(@Nullable String value, @Nullable String uf) {
    String code = Uf.of("rg.parse", uf, "rg.R1");
    return canonical("rg.parse", code, value);
  }

  /** A random SP, RJ or MG RG with its check digit (rg.R10). Test data only. */
  public static String generate() {
    return generate(GenerateOptions.builder().build());
  }

  /**
   * An RG of the UF given, or of SP, RJ or MG at random, masked when asked (rg.R10). Test data
   * only.
   */
  public static String generate(@Nullable GenerateOptions options) {
    GenerateOptions o = options != null ? options : GenerateOptions.builder().build();
    String uf =
        o.uf == null
            ? CHECKED[Digits.randomIndex(CHECKED.length)]
            : Uf.of("rg.generate", o.uf, "rg.R1");
    if (!hasCheckDigit(uf)) {
      throw new BrasilInterfaceException(
          ErrorKind.UNSUPPORTED, "rg.generate", "rg.R10", "rg.generate: only SP, RJ and MG");
    }
    String value = randomValue(uf);
    return o.formatted ? mask(uf, value) : value;
  }

  /** The canonical form of the value for its UF, or {@code invalid_input} with the UF's rule. */
  private static String canonical(String fn, String uf, @Nullable String value) {
    String s = Normalise.require(fn, value, shape(uf));
    return "MG".equals(uf) ? "M" + s.substring(s.length() - 8) : s;
  }

  /** The mask of the UF, when it has one (SP and RJ). */
  private static String mask(String uf, String s) {
    if ("SP".equals(uf)) {
      return Digits.mask("dd.ddd.ddd-d", s);
    }
    if ("RJ".equals(uf)) {
      return Digits.mask("d.ddd.ddd-d", s);
    }
    return s;
  }

  private static Normalise.Shape shape(String uf) {
    if ("SP".equals(uf)) {
      return SP_SHAPE;
    }
    if ("RJ".equals(uf)) {
      return RJ_SHAPE;
    }
    if ("MG".equals(uf)) {
      return MG_SHAPE;
    }
    return OTHER_SHAPE;
  }

  /** Whether the UF has a check digit: SP, RJ and MG. */
  private static boolean hasCheckDigit(String uf) {
    return "SP".equals(uf) || "RJ".equals(uf) || "MG".equals(uf);
  }

  /** The check digit of a canonical value of the UF (rg.R3, R5, R7). */
  private static boolean checkDigitOk(String uf, String s) {
    if ("SP".equals(uf)) {
      return s.charAt(8) == spCheckDigit(s.substring(0, 8));
    }
    String eight = s.substring(s.length() - 8);
    return eight.charAt(7) == rjCheckDigit(eight.substring(0, 7));
  }

  /**
   * The SP check character of eight digits: 11 minus the remainder, 11 as 0 and 10 as X (rg.R3).
   */
  private static char spCheckDigit(String eight) {
    int check = (11 - Digits.weightedSum(eight, 0, SP_WEIGHTS) % 11) % 11;
    return check == 10 ? 'X' : (char) ('0' + check);
  }

  /** The RJ and MG check digit of seven digits, weights 2,1 from the left (rg.R5, R7). */
  private static char rjCheckDigit(String seven) {
    int sum = 0;
    for (int i = 0; i < seven.length(); i++) {
      int p = Digits.value(seven.charAt(i)) * (i % 2 == 0 ? 2 : 1);
      sum += p < 10 ? p : p / 10 + p % 10;
    }
    return (char) ('0' + (10 - sum % 10) % 10);
  }

  /** A random canonical value of the UF, check digit included (rg.R10). */
  private static String randomValue(String uf) {
    if ("SP".equals(uf)) {
      String eight = Digits.random(8, Digits.DIGITS);
      return eight + spCheckDigit(eight);
    }
    String seven = Digits.random(7, Digits.DIGITS);
    String value = seven + rjCheckDigit(seven);
    return "MG".equals(uf) ? "M" + value : value;
  }
}
