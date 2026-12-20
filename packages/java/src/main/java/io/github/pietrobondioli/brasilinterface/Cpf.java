package io.github.pietrobondioli.brasilinterface;

import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;

/** CPF, the Receita Federal number of a natural person (cpf.R1 to cpf.R11). Test data only. */
public final class Cpf {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(" .-", false, Pattern.compile("[0-9]{11}"));
  private static final String MASK = "ddd.ddd.ddd-dd";
  private static final int[] W1 = {10, 9, 8, 7, 6, 5, 4, 3, 2};
  private static final int[] W2 = {11, 10, 9, 8, 7, 6, 5, 4, 3, 2};

  // Fiscal region (position 9) to UFs, cpf.R6. Regions 5 to 8 are unconfirmed in the source.
  private static final Map<Character, List<String>> REGIONS =
      Map.of(
          '0', List.of("RS"),
          '1', List.of("DF", "GO", "MS", "MT", "TO"),
          '2', List.of("AC", "AM", "AP", "PA", "RO", "RR"),
          '3', List.of("CE", "MA", "PI"),
          '4', List.of("AL", "PB", "PE", "RN"),
          '5', List.of("BA", "SE"),
          '6', List.of("MG"),
          '7', List.of("ES", "RJ"),
          '8', List.of("SP"),
          '9', List.of("PR", "SC"));

  private Cpf() {}

  /** Options for {@link #format(String, FormatOptions)}. */
  public record FormatOptions(boolean obfuscate) {
    public static Builder builder() {
      return new Builder();
    }

    /** Builds a {@link FormatOptions}. Every option defaults as documented on its setter. */
    public static final class Builder {
      private boolean obfuscate;

      private Builder() {}

      /** Replaces positions 1-3 and 10-11 with {@code *} (cpf.R8). Default false. */
      public Builder obfuscate(boolean value) {
        this.obfuscate = value;
        return this;
      }

      public FormatOptions build() {
        return new FormatOptions(obfuscate);
      }
    }
  }

  /** Options for {@link #generate(GenerateOptions)}. */
  public record GenerateOptions(boolean formatted) {
    public static Builder builder() {
      return new Builder();
    }

    /** Builds a {@link GenerateOptions}. Every option defaults as documented on its setter. */
    public static final class Builder {
      private boolean formatted;

      private Builder() {}

      /** Returns the masked form {@code ddd.ddd.ddd-dd}. Default false. */
      public Builder formatted(boolean value) {
        this.formatted = value;
        return this;
      }

      public GenerateOptions build() {
        return new GenerateOptions(formatted);
      }
    }
  }

  /** The result of {@link #getInfo(String)}. {@code states} is empty when the region has none. */
  public record CpfInfo(String fiscalRegion, List<String> states) {
    public CpfInfo {
      states = List.copyOf(states);
    }
  }

  /** Whether the value is a valid CPF (cpf.R1 to cpf.R5). Never throws for a bad value. */
  public static boolean isValid(String value) {
    return Normalise.canonical(value, SHAPE).filter(Cpf::valid).isPresent();
  }

  /** Formats as {@code 000.000.000-00} (cpf.R7). Checks the shape only. */
  public static String format(String value) {
    return format(value, FormatOptions.builder().build());
  }

  /** Formats as {@code 000.000.000-00}, optionally obfuscated (cpf.R8). Checks the shape only. */
  public static String format(String value, FormatOptions options) {
    String s = Normalise.require("cpf.format", value, SHAPE);
    boolean obfuscate = options != null && options.obfuscate();
    return Digits.mask(MASK, obfuscate ? "***" + s.substring(3, 9) + "**" : s);
  }

  /** The canonical 11-digit form (cpf.R9). Checks the shape only. */
  public static String parse(String value) {
    return Normalise.require("cpf.parse", value, SHAPE);
  }

  /** A random valid CPF in canonical form. Test data only: it can belong to a real person. */
  public static String generate() {
    return generate(GenerateOptions.builder().build());
  }

  /** A random valid CPF, masked when {@code formatted} is set (cpf.R10). Test data only. */
  public static String generate(GenerateOptions options) {
    boolean formatted = options != null && options.formatted();
    String s;
    do {
      s = build();
    } while (Digits.allSame(s));
    return formatted ? Digits.mask(MASK, s) : s;
  }

  /** The fiscal region of a valid CPF (cpf.R6). */
  public static CpfInfo getInfo(String value) {
    String s = Normalise.require("cpf.getInfo", value, SHAPE);
    if (!valid(s)) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_CHECK_DIGIT, "cpf.getInfo", "cpf.getInfo: check digits do not match");
    }
    char region = s.charAt(8);
    return new CpfInfo(String.valueOf(region), REGIONS.getOrDefault(region, List.of()));
  }

  /** Check digits match (R3, R4) and the digits are not all the same (R5). */
  private static boolean valid(String s) {
    return !Digits.allSame(s) && checkDigitsOk(s);
  }

  private static boolean checkDigitsOk(String s) {
    int dv1 = Digits.mod11(Digits.weightedSum(s, 0, W1));
    int dv2 = Digits.mod11(Digits.weightedSum(s, 0, W2));
    return dv1 == Digits.value(s.charAt(9)) && dv2 == Digits.value(s.charAt(10));
  }

  /**
   * Nine random base digits plus both check digits. May be all the same; the caller rejects that.
   */
  private static String build() {
    String base = Digits.random(9, Digits.DIGITS);
    int dv1 = Digits.mod11(Digits.weightedSum(base, 0, W1));
    String head = base + dv1;
    return head + Digits.mod11(Digits.weightedSum(head, 0, W2));
  }
}
