package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * Vehicle identification number, the chassi (vin.R1 to vin.R9). Strict mode also checks the 9th
 * position.
 */
public final class Vin {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(" ", true, Pattern.compile("[A-HJ-NPR-Z0-9]{17}"), "vin.R1");
  // Model year codes (vin.R4): no U, Z or 0.
  private static final String MODEL_YEARS = "ABCDEFGHJKLMNPRSTVWXY123456789";
  // Transliteration (vin.R8): the letters that have a value, and their values in the same order.
  private static final String LETTERS = "ABCDEFGHJKLMNPRSTUVWXYZ";
  private static final String LETTER_VALUES = "12345678" + "12345" + "7" + "923456789";
  private static final int[] WEIGHTS = {8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2};

  private Vin() {}

  /** Options for {@link #isValid(String, IsValidOptions)}. */
  public static final class IsValidOptions {
    private final Mode mode;

    private IsValidOptions(Mode mode) {
      this.mode = mode;
    }

    /** A builder with every option at its default. */
    public static Builder builder() {
      return new Builder();
    }

    /** Builds an {@link IsValidOptions}. Every option defaults as documented on its setter. */
    public static final class Builder {
      private Mode mode = Mode.PERMISSIVE;

      private Builder() {}

      /** {@link Mode#STRICT} also checks the 9th position (vin.R6). Default permissive (DEC-65). */
      public Builder mode(Mode value) {
        this.mode = value == null ? Mode.PERMISSIVE : value;
        return this;
      }

      /** Builds the options. */
      public IsValidOptions build() {
        return new IsValidOptions(mode);
      }
    }
  }

  /**
   * Whether the value is a valid VIN in permissive mode (vin.R1 to R5). Never throws for a bad
   * value.
   */
  public static boolean isValid(@Nullable String value) {
    return isValid(value, IsValidOptions.builder().build());
  }

  /**
   * Whether the value is a valid VIN in {@code options.mode} (vin.R1 to R8). Never throws for a bad
   * value.
   */
  public static boolean isValid(@Nullable String value, IsValidOptions options) {
    Mode mode = options == null ? Mode.PERMISSIVE : options.mode;
    return Normalise.canonical(value, SHAPE)
        .filter(s -> MODEL_YEARS.indexOf(s.charAt(9)) >= 0)
        .filter(s -> mode == Mode.PERMISSIVE || checkDigitOk(s))
        .isPresent();
  }

  /** The 9th position is the check digit (vin.R6, R7): weighted sum mod 11, 10 written as X. */
  private static boolean checkDigitOk(String s) {
    int sum = 0;
    for (int i = 0; i < WEIGHTS.length; i++) {
      sum += value(s.charAt(i)) * WEIGHTS[i];
    }
    int r = sum % 11;
    char expected = r == 10 ? 'X' : (char) ('0' + r);
    return s.charAt(8) == expected;
  }

  /** The value of one character (vin.R8): a digit is its own number, a letter its table value. */
  private static int value(char c) {
    return c <= '9' ? Digits.value(c) : LETTER_VALUES.charAt(LETTERS.indexOf(c)) - '0';
  }
}
