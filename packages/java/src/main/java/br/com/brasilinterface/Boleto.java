package br.com.brasilinterface;

import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import java.util.function.ToIntFunction;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import org.jspecify.annotations.Nullable;

/**
 * Brazilian payment slips: a 44-digit barcode or a typed line, and what it says (boleto.R1 to R22).
 */
public final class Boleto {
  // R1, R2: 44 digits, or a line of 47 or 48. The kind (R3, R8) and the check digits come after.
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(
          ".- ",
          false,
          Pattern.compile("[0-9]{44}(?:[0-9]{3,4})?"),
          "boleto.R1",
          new Normalise.Steps("boleto.R2", "boleto.R2", "boleto.R1", Normalise.DIGIT));
  private static final int BARCODE = 44;
  private static final int BANK_LINE = 47;
  private static final int SLIP_LINE = 48;
  private static final long BASE = LocalDate.of(1997, 10, 7).toEpochDay(); // factor 0 (R13)
  private static final long RESTART =
      LocalDate.of(2025, 2, 22).toEpochDay(); // factor 1000 again (R19)
  private static final int CYCLE = 9000;
  // R26: a bancario barcode does not start with 8. No 9, so the bank is never 988 (R17).
  private static final String BANK_FIRST = "01234567";

  private Boleto() {}

  /**
   * Options for {@link #getInfo(String, GetInfoOptions)}. An absent {@code asOf} is the last known
   * cycle.
   */
  public static final class GetInfoOptions {
    private final Optional<String> asOf;

    private GetInfoOptions(Optional<String> asOf) {
      this.asOf = asOf;
    }

    /** A builder with every option at its default. */
    public static Builder builder() {
      return new Builder();
    }

    /** Builds a {@link GetInfoOptions}. */
    public static final class Builder {
      private Optional<String> asOf = Optional.empty();

      private Builder() {}

      /** The ISO date the 9000-day window of a due date is centred on. */
      public Builder asOf(@Nullable String value) {
        this.asOf = Optional.ofNullable(value);
        return this;
      }

      /** Builds the options. */
      public GetInfoOptions build() {
        return new GetInfoOptions(asOf);
      }
    }
  }

  /**
   * What a payment slip says. Optional fields are empty when the kind of slip has no such field.
   */
  public record BoletoInfo(
      String type,
      Optional<String> bankCode,
      Optional<String> currency,
      Optional<String> dueDate,
      Optional<String> amount,
      String freeField,
      Optional<String> segment,
      Optional<String> valueType,
      Optional<String> reference,
      Optional<String> companyId) {}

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

      /** Returns the digitable line, 47 digits masked, instead of the 44-digit barcode (R25). */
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
   * Whether the text is a payment slip whose check digits match (boleto.R1 to R12). Never throws
   * for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .filter(s -> kindRule(s) == null && wrongDigitRule(s) == null)
        .isPresent();
  }

  /**
   * The digitable line of a 44-digit barcode (R24, R25). Checks the shape only, not the check
   * digits.
   */
  public static String format(@Nullable String value) {
    String s = barcode("boleto.format", value);
    if (s.startsWith("8") && "6789".indexOf(s.charAt(2)) < 0) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT,
          "boleto.format",
          "boleto.R8",
          "boleto.format: the identifier of an arrecadacao barcode is not 6 to 9");
    }
    return ldOf(s);
  }

  /** A random bancario barcode of 44 digits. Test data only. */
  public static String generate() {
    return generate(GenerateOptions.builder().build());
  }

  /**
   * A random bancario barcode, or its digitable line when {@code formatted} is set (R4, R26). Test
   * data only.
   */
  public static String generate(@Nullable GenerateOptions options) {
    boolean formatted = options != null && options.formatted;
    String body =
        Digits.random(1, BANK_FIRST)
            + Digits.random(2, Digits.DIGITS)
            + "9"
            + Digits.random(1, "123456789")
            + Digits.random(38, Digits.DIGITS);
    String barcode = body.substring(0, 4) + bankDac(body) + body.substring(4);
    return formatted ? ldOf(barcode) : barcode;
  }

  /** The barcode only, 44 digits; no check digit is checked (boleto.R15). */
  public static String parse(@Nullable String value) {
    return barcode("boleto.parse", value);
  }

  /** The 44 digits of a barcode: the shape rules (R1, R2), then R15 for a payment line. */
  private static String barcode(String fn, @Nullable String value) {
    String s = Normalise.require(fn, value, SHAPE);
    if (s.length() != BARCODE) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT,
          fn,
          "boleto.R15",
          fn + ": value is a payment line, not a barcode");
    }
    return s;
  }

  /** The fields of a payment slip (boleto.R13 to R22). */
  public static BoletoInfo getInfo(@Nullable String value) {
    return getInfo(value, GetInfoOptions.builder().build());
  }

  /** The fields of a payment slip (boleto.R13 to R22). */
  public static BoletoInfo getInfo(@Nullable String value, GetInfoOptions options) {
    Optional<String> asOf = options == null ? Optional.empty() : options.asOf;
    checkAsOf(asOf);
    String s = Normalise.require("boleto.getInfo", value, SHAPE);
    String kind = kindRule(s);
    if (kind != null) {
      throw fail(ErrorKind.INVALID_INPUT, kind, "value is not a barcode or a payment line");
    }
    String digits = wrongDigitRule(s);
    if (digits != null) {
      throw fail(ErrorKind.INVALID_CHECK_DIGIT, digits, "check digits do not match");
    }
    String barcode = barcodeOf(s);
    if (barcode.startsWith("8")) {
      return slipInfo(barcode);
    }
    String bankCode = barcode.substring(0, 3);
    if ("988".equals(bankCode)) {
      throw fail(ErrorKind.UNSUPPORTED, "boleto.R17", "the fields of bank 988 are on hold");
    }
    return new BoletoInfo(
        "bancario",
        Optional.of(bankCode),
        Optional.of(barcode.substring(3, 4)),
        dueDate(Integer.parseInt(barcode.substring(5, 9)), windowStart(asOf)),
        Optional.of(amountOf(barcode.substring(9, 19))),
        barcode.substring(19),
        Optional.empty(),
        Optional.empty(),
        Optional.empty(),
        Optional.empty());
  }

  /**
   * The rule the kind of a value breaks, or null: a line of the wrong length (R3), an identifier
   * outside 6 to 9 (R8).
   */
  private static @Nullable String kindRule(String s) {
    boolean slip = s.startsWith("8");
    if (s.length() == (slip ? BANK_LINE : SLIP_LINE)) {
      return "boleto.R3";
    }
    return slip && "6789".indexOf(s.charAt(2)) < 0 ? "boleto.R8" : null;
  }

  /** The rule of the first check digit that is wrong, or null (R4, R5, R9, R10). */
  private static @Nullable String wrongDigitRule(String s) {
    String barcode = barcodeOf(s);
    boolean bank = !s.startsWith("8");
    int dvAt = bank ? 4 : 3;
    String rest = barcode.substring(0, dvAt) + barcode.substring(dvAt + 1);
    int dv = Digits.value(barcode.charAt(dvAt));
    if (bank) {
      List<String> fields =
          s.length() == BANK_LINE
              ? List.of(s.substring(0, 10), s.substring(10, 21), s.substring(21, 32))
              : List.of();
      if (bankDac(rest) != dv) {
        return "boleto.R4";
      }
      return partsOk(fields, Boleto::mod10) ? null : "boleto.R5";
    }
    List<String> blocks =
        s.length() == SLIP_LINE
            ? List.of(s.substring(0, 12), s.substring(12, 24), s.substring(24, 36), s.substring(36))
            : List.of();
    ToIntFunction<String> check = blockCheck(s);
    if (check.applyAsInt(rest) != dv) {
      return "boleto.R9";
    }
    return partsOk(blocks, check) ? null : "boleto.R10";
  }

  /** The 44 digits of the barcode behind a line, or the barcode itself (R6, R10). */
  private static String barcodeOf(String s) {
    if (s.length() == SLIP_LINE) {
      return s.substring(0, 11) + s.substring(12, 23) + s.substring(24, 35) + s.substring(36, 47);
    }
    if (s.length() == BANK_LINE) {
      return s.substring(0, 4)
          + s.substring(32)
          + s.substring(4, 9)
          + s.substring(10, 20)
          + s.substring(21, 31);
    }
    return s;
  }

  /**
   * Mod-10 digit, weights 2 and 1 from the right, products above 9 summed by their digits (R5, R9).
   */
  private static int mod10(String s) {
    int sum = 0;
    for (int i = 0; i < s.length(); i++) {
      int product = Digits.value(s.charAt(s.length() - 1 - i)) * (i % 2 == 0 ? 2 : 1);
      sum += product > 9 ? product - 9 : product;
    }
    return (10 - sum % 10) % 10;
  }

  /** Weighted sum with weights 2 to 9 from the right, repeated (R4, R9). */
  private static int cyclicSum(String s) {
    int sum = 0;
    for (int i = 0; i < s.length(); i++) {
      sum += Digits.value(s.charAt(i)) * (2 + (s.length() - 1 - i) % 8);
    }
    return sum;
  }

  /** The DAC of a bancario barcode: 1 where mod 11 gives 0 (R4). */
  private static int bankDac(String s) {
    int dac = Digits.mod11(cyclicSum(s));
    return dac == 0 ? 1 : dac;
  }

  /**
   * The check of the arrecadacao blocks: mod 10 for identifiers 6 and 7, mod 11 otherwise (R8,
   * R10).
   */
  private static ToIntFunction<String> blockCheck(String s) {
    return "67".indexOf(s.charAt(2)) >= 0 ? Boleto::mod10 : p -> Digits.mod11(cyclicSum(p));
  }

  /**
   * The digitable line of a 44-digit barcode: four blocks of an arrecadacao with their check digits
   * (R24), or the bancario layout (R25).
   */
  private static String ldOf(String s) {
    if (s.startsWith("8")) {
      ToIntFunction<String> check = blockCheck(s);
      return List.of(0, 11, 22, 33).stream()
          .map(at -> s.substring(at, at + 11))
          .map(block -> block + "-" + check.applyAsInt(block))
          .collect(Collectors.joining(" "));
    }
    String a = s.substring(0, 4) + s.substring(19, 24);
    String b = s.substring(24, 34);
    String c = s.substring(34, 44);
    return Digits.mask("ddddd.ddddd", a + mod10(a))
        + " "
        + Digits.mask("ddddd.dddddd", b + mod10(b))
        + " "
        + Digits.mask("ddddd.dddddd", c + mod10(c))
        + " "
        + s.charAt(4)
        + " "
        + s.substring(5, 19);
  }

  /** Every part ends in the digit {@code check} gives for the rest of it. */
  private static boolean partsOk(List<String> parts, ToIntFunction<String> check) {
    return parts.stream()
        .allMatch(
            p ->
                check.applyAsInt(p.substring(0, p.length() - 1))
                    == Digits.value(p.charAt(p.length() - 1)));
  }

  /** Digits of centavos as an amount with two decimal places (R16, R22). */
  private static String amountOf(String cents) {
    String whole = cents.substring(0, cents.length() - 2).replaceFirst("^0+(?=[0-9])", "");
    return whole + "." + cents.substring(cents.length() - 2);
  }

  /**
   * The due date of a factor (R13, R18 to R20): the one in the 9000 days that start at {@code
   * from}.
   */
  private static Optional<String> dueDate(int factor, long from) {
    if (factor == 0) {
      return Optional.empty();
    }
    if (factor < 1000) {
      throw fail(
          ErrorKind.INVALID_INPUT, "boleto.R20", "the due-date factor is not 0000 or 1000 to 9999");
    }
    long day = from + Math.floorMod(factor - (from - BASE), CYCLE);
    if (!IsoDate.inRange(day)) {
      throw BrasilInterfaceException.badArgument(
          "boleto.getInfo",
          "asOf",
          "boleto.R19",
          "boleto.getInfo: asOf puts the due date outside years 0001 to 9999");
    }
    return Optional.of(IsoDate.isoDate(day));
  }

  /** Throws when {@code asOf} is not an ISO date (C-OPT-2). */
  private static void checkAsOf(Optional<String> asOf) {
    if (asOf.isPresent() && IsoDate.parseDay(asOf.get()).isEmpty()) {
      throw BrasilInterfaceException.badArgument(
          "boleto.getInfo", "asOf", "C-OPT-2", "boleto.getInfo: asOf is not an ISO date");
    }
  }

  /**
   * The first day of the window a due date is in: around {@code asOf}, or the last known cycle
   * (R19).
   */
  private static long windowStart(Optional<String> asOf) {
    return asOf.isEmpty() ? RESTART : IsoDate.parseDay(asOf.get()).getAsLong() - CYCLE / 2 + 1;
  }

  /** The fields of an arrecadacao barcode (R21, R22). */
  private static BoletoInfo slipInfo(String barcode) {
    String segment = barcode.substring(1, 2);
    String valueType = barcode.substring(2, 3);
    String value = barcode.substring(4, 15);
    boolean isAmount = "68".contains(valueType);
    int companyEnd = "6".equals(segment) ? 23 : 19;
    return new BoletoInfo(
        "arrecadacao",
        Optional.empty(),
        Optional.empty(),
        Optional.empty(),
        isAmount ? Optional.of(amountOf(value)) : Optional.empty(),
        barcode.substring(companyEnd),
        Optional.of(segment),
        Optional.of(valueType),
        isAmount ? Optional.empty() : Optional.of(value),
        Optional.of(barcode.substring(15, companyEnd)));
  }

  private static BrasilInterfaceException fail(ErrorKind kind, String rule, String message) {
    return new BrasilInterfaceException(kind, "boleto.getInfo", rule, "boleto.getInfo: " + message);
  }
}
