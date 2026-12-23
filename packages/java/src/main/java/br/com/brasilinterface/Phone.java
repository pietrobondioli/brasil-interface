package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** Brazilian phone numbers under the Anatel plan (phone.R1 to phone.R12). Test data only. */
public final class Phone {
  // Separators (C-NORM-3): parentheses, hyphen and space. `+` is never a separator (phone.R2).
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape("()- ", false, Pattern.compile("[0-9]{10,11}"), "phone.R1");
  private static final String FIXED_MASK = "dd dddd-dddd";
  private static final String MOBILE_MASK = "dd ddddd-dddd";
  private static final String MOBILE_FIRST = "789";
  private static final String FIXED_FIRST = "23456";
  private static final List<String> DDDS = List.copyOf(Data.PHONE_AREA_CODES.keySet());

  /** The series of CNG service numbers (phone.R15). */
  private static final List<String> SERVICE_SERIES = List.of("300", "303", "500", "800", "900");

  private Phone() {}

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

      /** Returns {@code DD 9NNNN-NNNN} instead of 11 digits. Default false. */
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
   * Whether the value is a valid phone number: a DDD from the table and a subscriber number of the
   * right shape (phone.R1 to phone.R6, R8). Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return validDigits(value).isPresent();
  }

  /** Whether the value is a valid fixed number: {@code isValid} with 10 digits (phone.R13). */
  public static boolean isValidLandline(@Nullable String value) {
    return validDigits(value).filter(s -> s.length() == 10).isPresent();
  }

  /** Whether the value is a valid mobile number: {@code isValid} with 11 digits (phone.R14). */
  public static boolean isValidMobile(@Nullable String value) {
    return validDigits(value).filter(s -> s.length() == 11).isPresent();
  }

  /**
   * Whether the value is a CNG service number: 10 digits after trim and separators, in series 300,
   * 303, 500, 800 or 900 (phone.R15). No DDD check; a 3-digit utility code is not one (phone.R16).
   */
  public static boolean isValidService(@Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .filter(s -> s.length() == 10 && SERVICE_SERIES.contains(s.substring(0, 3)))
        .isPresent();
  }

  /**
   * Formats as {@code DD NNNN-NNNN} (fixed) or {@code DD NNNNN-NNNN} (mobile). Checks the shape and
   * the subscriber rule only, not the DDD (phone.R10).
   */
  public static String format(@Nullable String value) {
    String s = shapeOk("phone.format", value);
    return Digits.mask(s.length() == 10 ? FIXED_MASK : MOBILE_MASK, s);
  }

  /**
   * The canonical form (digits only, DDD and subscriber) of a value that passes the shape and
   * subscriber checks of {@link #format}, without the DDD check (phone.R11).
   */
  public static String parse(@Nullable String value) {
    return shapeOk("phone.parse", value);
  }

  /**
   * Removes a leading {@code +55} and the blanks after it (phone.R9). Any other value comes back
   * trimmed and unchanged. Throws {@code INVALID_INPUT} for an empty value, or one with nothing
   * after {@code +55}.
   */
  public static String removeInternationalDialingCode(@Nullable String value) {
    String fn = "phone.removeInternationalDialingCode";
    String t =
        Normalise.bounded(value)
            .filter(s -> !s.isEmpty())
            .orElseThrow(() -> r9(fn, "value is empty"));
    if (!t.startsWith("+55")) {
      return t;
    }
    String rest = Normalise.trim(t.substring(3));
    if (rest.isEmpty()) {
      throw r9(fn, "nothing after +55");
    }
    return rest;
  }

  /** A random mobile number: a DDD from the table and a subscriber starting with 9 (phone.R12). */
  public static String generate() {
    return generate(GenerateOptions.builder().build());
  }

  /**
   * A random mobile number, masked when {@code formatted} is set (phone.R12). Test data only: a
   * generated number can belong to a real person.
   */
  public static String generate(@Nullable GenerateOptions options) {
    boolean formatted = options != null && options.formatted;
    String s = DDDS.get(Digits.randomIndex(DDDS.size())) + "9" + Digits.random(8, Digits.DIGITS);
    return formatted ? Digits.mask(MOBILE_MASK, s) : s;
  }

  /**
   * The canonical form of a valid number: a DDD from the table and a subscriber of the right shape.
   */
  private static Optional<String> validDigits(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(Phone::valid);
  }

  /** The canonical form of a value that passes the shape and the subscriber rule (phone.R4, R5). */
  private static String shapeOk(String fn, @Nullable String value) {
    String s = requireShape(fn, value);
    if (!subscriberOk(s)) {
      String rule = s.length() == 11 ? "phone.R4" : "phone.R5";
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, fn, rule, fn + ": subscriber shape is wrong");
    }
    return s;
  }

  /** The DDD is in the table (phone.R3) and the subscriber rule holds (phone.R4, phone.R5). */
  private static boolean valid(String s) {
    return Data.PHONE_AREA_CODES.containsKey(s.substring(0, 2)) && subscriberOk(s);
  }

  /** Mobile: 9 digits starting 7 to 9 (R4). Fixed: 8 digits starting 2 to 6 (R5). */
  private static boolean subscriberOk(String s) {
    char first = s.charAt(2);
    return s.length() == 11 ? MOBILE_FIRST.indexOf(first) >= 0 : FIXED_FIRST.indexOf(first) >= 0;
  }

  /**
   * The canonical form, or {@code INVALID_INPUT} naming phone.R2 for a plus sign and phone.R1 for
   * any other shape error (C-ERR-3).
   */
  private static String requireShape(String fn, @Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT,
                    fn,
                    Normalise.bounded(value).orElse("").indexOf('+') >= 0 ? "phone.R2" : "phone.R1",
                    fn + ": value has the wrong shape"));
  }

  private static BrasilInterfaceException r9(String fn, String detail) {
    return new BrasilInterfaceException(
        ErrorKind.INVALID_INPUT, fn, "phone.R9", fn + ": " + detail);
  }
}
