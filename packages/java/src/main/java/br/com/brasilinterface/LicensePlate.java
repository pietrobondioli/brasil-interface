package br.com.brasilinterface;

import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** Vehicle plate, Mercosul or old format, 7 characters, no check digit (licensePlate.R1 to R13). */
public final class LicensePlate {
  private static final String LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
  private static final Pattern MERCOSUL = Pattern.compile("[A-Z]{3}[0-9][A-Z][0-9]{2}");
  private static final Pattern PLATE =
      Pattern.compile(MERCOSUL.pattern() + "|" + "[A-Z]{3}[0-9]{4}");
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape("- ", true, PLATE, "licensePlate.R1");

  private LicensePlate() {}

  /** Options for {@link #generate(GenerateOptions)}. */
  public static final class GenerateOptions {
    private final boolean formatted;
    private final PlateFormat plateFormat;

    private GenerateOptions(boolean formatted, PlateFormat plateFormat) {
      this.formatted = formatted;
      this.plateFormat = plateFormat;
    }

    /** A builder with every option at its default. */
    public static Builder builder() {
      return new Builder();
    }

    /** Builds a {@link GenerateOptions}. Every option defaults as documented on its setter. */
    public static final class Builder {
      private boolean formatted;
      private PlateFormat plateFormat = PlateFormat.MERCOSUL;

      private Builder() {}

      /** Returns the masked form, {@code AAA-1111} for old plates. Default false. */
      public Builder formatted(boolean value) {
        this.formatted = value;
        return this;
      }

      /** The format to make, {@link PlateFormat#MERCOSUL} by default (licensePlate.R13). */
      public Builder plateFormat(PlateFormat value) {
        this.plateFormat = value;
        return this;
      }

      /** Builds the options. */
      public GenerateOptions build() {
        return new GenerateOptions(formatted, plateFormat);
      }
    }
  }

  /** The format of a valid plate: {@code mercosul} or {@code legacy} (licensePlate.R9). */
  public record LicensePlateFormat(String format) {}

  /** Whether the value is a valid plate in either format (licensePlate.R1 to R7). */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).isPresent();
  }

  /** Formats as {@code AAA1A11} or {@code AAA-1111} (licensePlate.R8). Checks the shape only. */
  public static String format(@Nullable String value) {
    return mask(canonical("licensePlate.format", value));
  }

  /** The format of a valid plate (licensePlate.R9). */
  public static LicensePlateFormat getFormat(@Nullable String value) {
    String plate = canonical("licensePlate.getFormat", value);
    return new LicensePlateFormat(MERCOSUL.matcher(plate).matches() ? "mercosul" : "legacy");
  }

  /** An old plate in the Mercosul form: the second digit becomes a letter (licensePlate.R10). */
  public static String convertToMercosul(@Nullable String value) {
    String plate = canonical("licensePlate.convertToMercosul", value);
    if (MERCOSUL.matcher(plate).matches()) {
      return plate;
    }
    // Position 5 is the second digit: 0 becomes A, 9 becomes J (licensePlate.R10).
    char letter = (char) ('A' + Digits.value(plate.charAt(4)));
    return plate.substring(0, 4) + letter + plate.substring(5);
  }

  /** A random valid plate in canonical form. Test data only (licensePlate.R13). */
  public static String generate() {
    return generate(GenerateOptions.builder().build());
  }

  /** A random valid plate in the chosen format, masked when {@code formatted} is set. */
  public static String generate(@Nullable GenerateOptions options) {
    GenerateOptions o = options == null ? GenerateOptions.builder().build() : options;
    String plate = build(o.plateFormat);
    return o.formatted ? mask(plate) : plate;
  }

  /** The canonical 7-character form of a valid plate, with no mask (licensePlate.R14). */
  public static String parse(@Nullable String value) {
    return canonical("licensePlate.parse", value);
  }

  /** The canonical form, or {@code invalid_input} naming the rule the value fails. */
  private static String canonical(String fn, @Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT, fn, failedRule(value), fn + ": wrong shape"));
  }

  /**
   * The first rule a value fails, in the ts brokenRule order: a symbol anywhere (R2), then a letter
   * or digit outside ASCII (R3), then the length (R1), else the shape (R4), as ts gives for both
   * formats.
   */
  private static String failedRule(@Nullable String value) {
    Optional<String> trimmed = Normalise.bounded(value);
    if (trimmed.isEmpty()) {
      return "licensePlate.R1";
    }
    String bare = trimmed.get().replaceAll("[- ]", "");
    if (bare.codePoints().anyMatch(c -> !isLetterOrNumber(c))) {
      return "licensePlate.R2";
    }
    if (bare.chars().anyMatch(c -> c >= 128)) {
      return "licensePlate.R3";
    }
    if (bare.length() != 7) {
      return "licensePlate.R1";
    }
    return "licensePlate.R4";
  }

  /** A letter or a number of any script, as ts {@code \p{L}\p{N}}: superscripts count. */
  private static boolean isLetterOrNumber(int c) {
    int type = Character.getType(c);
    return Character.isLetter(c)
        || type == Character.DECIMAL_DIGIT_NUMBER
        || type == Character.LETTER_NUMBER
        || type == Character.OTHER_NUMBER;
  }

  /** The display mask (licensePlate.R8): old plates get a hyphen after the letters. */
  private static String mask(String plate) {
    return MERCOSUL.matcher(plate).matches()
        ? plate
        : plate.substring(0, 3) + "-" + plate.substring(3);
  }

  /** Three letters, then the digits and letters of the chosen format. */
  private static String build(PlateFormat format) {
    String letters = Digits.random(3, LETTERS);
    if (format == PlateFormat.LEGACY) {
      return letters + Digits.random(4, Digits.DIGITS);
    }
    return letters
        + Digits.random(1, Digits.DIGITS)
        + Digits.random(1, LETTERS)
        + Digits.random(2, Digits.DIGITS);
  }
}
