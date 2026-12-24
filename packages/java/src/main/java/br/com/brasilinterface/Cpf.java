package br.com.brasilinterface;

import java.util.List;
import java.util.Objects;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** CPF, the Receita Federal number of a natural person (cpf.R1 to cpf.R11). Test data only. */
public final class Cpf {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(
          " .-",
          false,
          Pattern.compile("[0-9]{11}"),
          "cpf.R1",
          new Normalise.Steps("cpf.R2", "cpf.R1", "cpf.R1", Normalise.DIGIT));
  private static final String MASK = "ddd.ddd.ddd-dd";
  private static final int[] W1 = {10, 9, 8, 7, 6, 5, 4, 3, 2};
  private static final int[] W2 = {11, 10, 9, 8, 7, 6, 5, 4, 3, 2};

  private Cpf() {}

  /** Options for {@link #format(String, FormatOptions)}. */
  public static final class FormatOptions {
    private final boolean obfuscate;

    private FormatOptions(boolean obfuscate) {
      this.obfuscate = obfuscate;
    }

    /** Options with only {@code obfuscate} set to true (cpf.R8). */
    public static FormatOptions obfuscate() {
      return builder().obfuscate(true).build();
    }

    /** A builder with every option at its default. */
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

      /** Builds the options. */
      public FormatOptions build() {
        return new FormatOptions(obfuscate);
      }
    }
  }

  /** Options for {@link #generate(GenerateOptions)}. */
  public static final class GenerateOptions {
    private final boolean formatted;

    private GenerateOptions(boolean formatted) {
      this.formatted = formatted;
    }

    /** Options with only {@code formatted} set to true (cpf.R10). */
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

      /** Returns the masked form {@code ddd.ddd.ddd-dd}. Default false. */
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

  /** The result of {@link #getInfo(String)}. {@code states} is empty when the region has none. */
  public record CpfInfo(String fiscalRegion, List<String> states) {
    /** Copies {@code states}, so the record cannot change after construction. */
    public CpfInfo(String fiscalRegion, List<String> states) {
      this.fiscalRegion = fiscalRegion;
      this.states = List.copyOf(states);
    }
  }

  /** Whether the value is a valid CPF (cpf.R1 to cpf.R5). Never throws for a bad value. */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(Cpf::valid).isPresent();
  }

  /** Formats as {@code 000.000.000-00} (cpf.R7). Checks the shape only. */
  public static String format(@Nullable String value) {
    return format(value, FormatOptions.builder().build());
  }

  /** Formats as {@code 000.000.000-00}, optionally obfuscated (cpf.R8). Checks the shape only. */
  public static String format(@Nullable String value, FormatOptions options) {
    String s = Normalise.require("cpf.format", value, SHAPE);
    boolean obfuscate = options != null && options.obfuscate;
    return Digits.mask(MASK, obfuscate ? "***" + s.substring(3, 9) + "**" : s);
  }

  /** The canonical 11-digit form (cpf.R9). Checks the shape only. */
  public static String parse(@Nullable String value) {
    return Normalise.require("cpf.parse", value, SHAPE);
  }

  /** A random valid CPF in canonical form. Test data only: it can belong to a real person. */
  public static String generate() {
    return generate(GenerateOptions.builder().build());
  }

  /** A random valid CPF, masked when {@code formatted} is set (cpf.R10). Test data only. */
  public static String generate(GenerateOptions options) {
    boolean formatted = options != null && options.formatted;
    String s;
    do {
      s = build();
    } while (Digits.allSame(s));
    return formatted ? Digits.mask(MASK, s) : s;
  }

  /** The fiscal region of a valid CPF (cpf.R6). */
  public static CpfInfo getInfo(@Nullable String value) {
    String s = Normalise.require("cpf.getInfo", value, SHAPE);
    if (Digits.allSame(s)) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, "cpf.getInfo", "cpf.R5", "cpf.getInfo: all digits are the same");
    }
    if (!checkDigitsOk(s)) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_CHECK_DIGIT,
          "cpf.getInfo",
          wrongDigitRule(s),
          "cpf.getInfo: check digits do not match");
    }
    String region = String.valueOf(s.charAt(8));
    return new CpfInfo(region, Objects.requireNonNull(Data.CPF_REGIONS.get(region)));
  }

  /** Check digits match (R3, R4) and the digits are not all the same (R5). */
  private static boolean valid(String s) {
    return !Digits.allSame(s) && checkDigitsOk(s);
  }

  /** The rule a wrong check digit breaks: cpf.R3 for the first, cpf.R4 for the second. */
  private static String wrongDigitRule(String s) {
    int dv1 = Digits.mod11(Digits.weightedSum(s, 0, W1));
    return dv1 == Digits.value(s.charAt(9)) ? "cpf.R4" : "cpf.R3";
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
