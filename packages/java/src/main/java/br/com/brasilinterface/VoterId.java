package br.com.brasilinterface;

import java.util.Locale;
import java.util.Objects;
import java.util.regex.Pattern;
import java.util.stream.IntStream;
import org.jspecify.annotations.Nullable;

/** Voter registration number, the titulo de eleitor (voterId.R1 to voterId.R14). Test data only. */
public final class VoterId {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(
          " ",
          false,
          Pattern.compile("[0-9]{12}"),
          "voterId.R1",
          new Normalise.Steps("voterId.R2", "voterId.R2", "voterId.R1", Normalise.DIGIT));
  private static final int[] W1 = {2, 3, 4, 5, 6, 7, 8, 9};
  private static final int[] W2 = {7, 8, 9};

  private VoterId() {}

  /** The result of {@link #getInfo(String)}: the two-letter UF, or "Exterior" for code 28. */
  public record VoterIdInfo(String uf) {}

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

      /** {@link Mode#PERMISSIVE} accepts both digits for remainder 0 in UF 01 and 02 (R7). */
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
   * Whether the value is a valid voter ID (voterId.R1 to voterId.R9). Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return isValid(value, IsValidOptions.builder().build());
  }

  /** Whether the value is a valid voter ID in {@code options.mode} (voterId.R8). */
  public static boolean isValid(@Nullable String value, IsValidOptions options) {
    Mode mode = options == null ? Mode.PERMISSIVE : options.mode;
    return Normalise.canonical(value, SHAPE)
        .filter(s -> ufOk(s) && wrongDigitRule(s, mode) == null)
        .isPresent();
  }

  /**
   * The UF of issue of a valid voter ID (voterId.R10). Checks the value in permissive mode (R11).
   */
  public static VoterIdInfo getInfo(@Nullable String value) {
    String s = Normalise.require("voterId.getInfo", value, SHAPE);
    if (!ufOk(s)) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT,
          "voterId.getInfo",
          "voterId.R4",
          "voterId.getInfo: UF code outside 01-28");
    }
    String digit = wrongDigitRule(s, Mode.PERMISSIVE);
    if (digit != null) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_CHECK_DIGIT,
          "voterId.getInfo",
          digit,
          "voterId.getInfo: check digits do not match");
    }
    // ufOk made the code a key of the table.
    return new VoterIdInfo(Objects.requireNonNull(Data.VOTER_ID_UF_CODES.get(s.substring(8, 10))));
  }

  /** The canonical 12-digit form (voterId.R12). Checks the shape only. */
  public static String parse(@Nullable String value) {
    return Normalise.require("voterId.parse", value, SHAPE);
  }

  /** A random voter ID that is valid in strict mode, with a UF code from 01 to 28 (voterId.R14). */
  public static String generate() {
    int uf = 1 + Digits.randomIndex(Data.VOTER_ID_UF_CODES.size());
    String head = Digits.random(8, Digits.DIGITS) + String.format(Locale.ROOT, "%02d", uf);
    int dv1 = firstAccepted(Digits.weightedSum(head, 0, W1), uf);
    String tail = head.substring(8) + dv1;
    int dv2 = firstAccepted(Digits.weightedSum(tail, 0, W2), uf);
    return head + dv1 + dv2;
  }

  private static int ufCode(String s) {
    return Integer.parseInt(s.substring(8, 10));
  }

  /** UF code is 01 to 28 (R4). */
  private static boolean ufOk(String s) {
    int code = ufCode(s);
    return code >= 1 && code <= Data.VOTER_ID_UF_CODES.size();
  }

  /**
   * The rule of the first check digit that {@code mode} does not accept, or null: DV1 at position
   * 11 (R5), then DV2 at position 12, which reads DV1 as it is (R6, R7).
   */
  private static @Nullable String wrongDigitRule(String s, Mode mode) {
    int uf = ufCode(s);
    if (!accepts(Digits.weightedSum(s, 0, W1), uf, mode, Digits.value(s.charAt(10)))) {
      return "voterId.R5";
    }
    if (!accepts(Digits.weightedSum(s, 8, W2), uf, mode, Digits.value(s.charAt(11)))) {
      return "voterId.R6";
    }
    return null;
  }

  /**
   * Whether {@code digit} is a check digit for the remainder of {@code sum} (R7). Remainder 10
   * gives 0. Remainder 0 gives 0 or 1 for UF 01 and 02 (strict: 1 only). Other remainders give
   * themselves.
   */
  private static boolean accepts(int sum, int uf, Mode mode, int digit) {
    int r = sum % 11;
    if (r == 10) {
      return digit == 0;
    }
    if (r == 0 && (uf == 1 || uf == 2)) {
      return mode == Mode.STRICT ? digit == 1 : digit <= 1;
    }
    return digit == r;
  }

  /** The first digit that {@link #accepts} in strict mode for this remainder. */
  private static int firstAccepted(int sum, int uf) {
    return IntStream.range(0, 10)
        .filter(digit -> accepts(sum, uf, Mode.STRICT, digit))
        .findFirst()
        .orElseThrow();
  }
}
