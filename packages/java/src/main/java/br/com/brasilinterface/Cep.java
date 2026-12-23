package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** CEP, the Correios postal code: 8 digits, shown as 00000-000 (cep.R1 to cep.R7). */
public final class Cep {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(" .-", false, Pattern.compile("[0-9]{8}"), "cep.R1");
  private static final String MASK = "ddddd-ddd";
  // Rows: start, end, uf, note. The table covers 01000000 to 99999999 with no gap (cep.R22).
  private static final List<String[]> RANGES = Rows.of(CepCepRangesData.ROWS);

  private Cep() {}

  /** The UF that owns a CEP's range (cep.R19). */
  public record CepState(String uf) {}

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

      /** Returns the masked form {@code 00000-000}. Default false. */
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

  /** Whether the value has the shape of a CEP (cep.R1 to cep.R5). Never throws for a bad value. */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).isPresent();
  }

  /** Formats as {@code 00000-000} (cep.R1 to R3). Checks the shape only. */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, canonical("cep.format", value));
  }

  /**
   * The canonical form: 8 digits, no mask. A value of the wrong shape is invalid_input (cep.R1 to
   * R3).
   */
  public static String parse(@Nullable String value) {
    return canonical("cep.parse", value);
  }

  /**
   * The UF that owns the CEP's range (cep.R19). A value of the wrong shape is invalid_input (cep.R1
   * to R3); 00000000 to 00999999 is out_of_range (cep.R21); a CEP in a range with no UF is
   * unsupported (cep.R20).
   */
  public static CepState getState(@Nullable String value) {
    String s = canonical("cep.getState", value);
    if ("01000000".compareTo(s) > 0) {
      throw new BrasilInterfaceException(
          ErrorKind.OUT_OF_RANGE,
          "cep.getState",
          "cep.R21",
          "cep.getState: 00000000 to 00999999 is out of range");
    }
    String uf = RANGES.stream().filter(r -> s.compareTo(r[1]) <= 0).findFirst().orElseThrow()[2];
    if (uf.isEmpty()) {
      throw new BrasilInterfaceException(
          ErrorKind.UNSUPPORTED,
          "cep.getState",
          "cep.R20",
          "cep.getState: no UF for this CEP range");
    }
    return new CepState(uf);
  }

  /** A random 8-digit CEP in canonical form. Test data only (cep.R7). */
  public static String generate() {
    return generate(GenerateOptions.builder().build());
  }

  /** A random 8-digit CEP, masked when {@code formatted} is set (cep.R7). Test data only. */
  public static String generate(@Nullable GenerateOptions options) {
    String cep = Digits.random(8, Digits.DIGITS);
    return options != null && options.formatted ? Digits.mask(MASK, cep) : cep;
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
   * The first rule a value fails: a character that is not an ASCII digit (R2 for ASCII punctuation,
   * R3 for letters and other characters), else the length (R1).
   */
  private static String failedRule(@Nullable String value) {
    Optional<String> trimmed = Normalise.bounded(value);
    if (trimmed.isEmpty()) {
      return "cep.R1";
    }
    String bare = trimmed.get().replaceAll("[ .-]", "");
    for (int i = 0; i < bare.length(); i++) {
      char c = bare.charAt(i);
      if (c < '0' || c > '9') {
        return c < 128 && !Character.isLetter(c) ? "cep.R2" : "cep.R3";
      }
    }
    return "cep.R1";
  }
}
