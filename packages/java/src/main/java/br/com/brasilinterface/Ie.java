package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** Inscricao Estadual, the state tax number. Only SP has rules (ie.R1 to ie.R8). */
public final class Ie {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(".-/ ", true, Pattern.compile("P?[0-9]{12}"), "ie.R2");
  private static final int COMMERCIAL_LENGTH = 12;
  private static final String COMMERCIAL_MASK = "ddd.ddd.ddd.ddd";
  private static final String RURAL_MASK = "d-dddddddd.d/ddd";
  private static final int[] W1 = {1, 3, 4, 5, 6, 7, 8, 10};
  private static final int[] W2 = {3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2};

  private Ie() {}

  /** Options for {@link #isValid(String, String, IsValidOptions)}. */
  public static final class IsValidOptions {
    private IsValidOptions() {}

    /** A builder with every option at its default. */
    public static Builder builder() {
      return new Builder();
    }

    /** Builds an {@link IsValidOptions}. */
    public static final class Builder {
      private Builder() {}

      /**
       * Permissive or strict. Both SP forms are current, so it changes nothing (ie.R8) and the
       * value is not kept. Default permissive.
       */
      public Builder mode(Mode value) {
        return this;
      }

      /** Builds the options. */
      public IsValidOptions build() {
        return new IsValidOptions();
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

      /** The UF to make, SP only (ie.R10). Unset, a supported UF is drawn. */
      public Builder uf(String value) {
        this.uf = value;
        return this;
      }

      /** Returns the masked form {@code ddd.ddd.ddd.ddd}. Default false. */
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
   * Whether the value is a valid SP state tax number (ie.R3 to ie.R5). Never throws for a bad
   * value.
   */
  public static boolean isValid(@Nullable String value, @Nullable String uf) {
    return isValid(value, uf, IsValidOptions.builder().build());
  }

  /** Whether the value is a valid SP state tax number. {@code mode} changes nothing (ie.R8). */
  public static boolean isValid(
      @Nullable String value, @Nullable String uf, IsValidOptions options) {
    requireSupported("ie.isValid", uf);
    return Normalise.canonical(value, SHAPE).filter(Ie::checkDigitsOk).isPresent();
  }

  /** Formats the SP number with its mask (ie.R6, R7). Checks the shape only. */
  public static String format(@Nullable String value, @Nullable String uf) {
    requireSupported("ie.format", uf);
    String s = Normalise.require("ie.format", value, SHAPE);
    return Digits.mask(s.length() == COMMERCIAL_LENGTH ? COMMERCIAL_MASK : RURAL_MASK, s);
  }

  /** The canonical SP number, digits only (ie.R6). Checks the shape only. */
  public static String parse(@Nullable String value, @Nullable String uf) {
    requireSupported("ie.parse", uf);
    return Normalise.require("ie.parse", value, SHAPE);
  }

  /** A random valid SP state tax number, commercial form, no UF given (ie.R10). Test data only. */
  public static String generate() {
    return generate(GenerateOptions.builder().build());
  }

  /**
   * A random valid SP state tax number, commercial form (ie.R10). Test data only: it can belong to
   * a real company. When a UF is given it is checked first: {@code INVALID_ARGUMENT} for a code
   * that is not one of the 27, {@code UNSUPPORTED} for a UF other than SP.
   */
  public static String generate(@Nullable GenerateOptions options) {
    GenerateOptions o = options != null ? options : GenerateOptions.builder().build();
    if (o.uf != null) {
      requireSupported("ie.generate", o.uf);
    }
    String head = Digits.random(8, Digits.DIGITS);
    String s = head + digit(head, 0, W1) + Digits.random(2, Digits.DIGITS);
    String full = s + digit(s, 0, W2);
    return o.formatted ? Digits.mask(COMMERCIAL_MASK, full) : full;
  }

  /**
   * The UF is one whose rules are written: SP (ie.R1). Runs before the value is read (C-SIG-12).
   */
  private static void requireSupported(String fn, @Nullable String uf) {
    if (!"SP".equals(Uf.of(fn, uf))) {
      throw new BrasilInterfaceException(
          ErrorKind.UNSUPPORTED, fn, "ie.R1", fn + ": only SP has rules");
    }
  }

  /** The last digit of the weighted sum mod 11, so remainder 10 gives 0 (ie.R3 to R5). */
  private static int digit(String s, int offset, int[] weights) {
    return Digits.weightedSum(s, offset, weights) % 11 % 10;
  }

  private static boolean checkDigitsOk(String s) {
    if (s.length() == COMMERCIAL_LENGTH) {
      return digit(s, 0, W1) == Digits.value(s.charAt(8))
          && digit(s, 0, W2) == Digits.value(s.charAt(11));
    }
    return digit(s, 1, W1) == Digits.value(s.charAt(9));
  }
}
