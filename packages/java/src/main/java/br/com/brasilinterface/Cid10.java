package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * A CID-10 code of the disease list, 3 or 4 characters, looked up in the official list (cid10.R1 to
 * R6).
 */
public final class Cid10 {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(". ", true, Pattern.compile("[A-Z][0-9]{2}[0-9]?"), "cid10.R1");
  private static final List<Cid10Info> ROWS =
      Rows.of(Cid10Cid10Data.ROWS).stream().map(Cid10::toInfo).toList();

  private Cid10() {}

  /** One code of the list. A flag is empty when the source leaves it empty. */
  public record Cid10Info(
      String code,
      String description,
      Optional<String> classif,
      Optional<String> restrSexo,
      Optional<String> causaObito) {}

  private static Cid10Info toInfo(String[] c) {
    return new Cid10Info(c[0], c[1], Bank.nonEmpty(c[2]), Bank.nonEmpty(c[3]), Bank.nonEmpty(c[4]));
  }

  /**
   * Whether the value is a code of the CID-10 list (cid10.R1 to R3). Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return get(value).isPresent();
  }

  /** Formats as {@code AAA.D} for 4 characters and {@code AAA} for 3. Checks the shape only. */
  public static String format(@Nullable String value) {
    String s = canonical("cid10.format", value);
    return s.length() == 4 ? s.substring(0, 3) + "." + s.substring(3) : s;
  }

  /** The canonical form, {@code AAA} or {@code AAAD}, with no dot. Checks the shape only. */
  public static String parse(@Nullable String value) {
    return canonical("cid10.parse", value);
  }

  /** The record of a code in the list, or empty when the code is absent or malformed (C-NULL-1). */
  public static Optional<Cid10Info> get(@Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .flatMap(code -> ROWS.stream().filter(r -> code.equals(r.code())).findFirst());
  }

  private static String canonical(String fn, @Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT, fn, failedRule(value), fn + ": wrong shape"));
  }

  /** The rule a value fails: R2 for a symbol (neither a letter nor a number), else R1. */
  private static String failedRule(@Nullable String value) {
    String bare = Normalise.bounded(value).orElse("").replaceAll("[ .]", "");
    return bare.codePoints().anyMatch(Cid10::symbol) ? "cid10.R2" : "cid10.R1";
  }

  private static boolean symbol(int cp) {
    int type = Character.getType(cp);
    boolean number =
        type == Character.DECIMAL_DIGIT_NUMBER
            || type == Character.LETTER_NUMBER
            || type == Character.OTHER_NUMBER;
    return !Character.isLetter(cp) && !number;
  }
}
