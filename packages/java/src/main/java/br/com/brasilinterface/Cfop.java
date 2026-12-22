package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** CFOP, the fiscal operation code: 4 digits, shown as X.XXX (cfop.R1 to R7). */
public final class Cfop {
  // C-NORM-3: the dot and the space are removed. A letter or a symbol is never a digit (R2, R1).
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(". ", false, Pattern.compile("[0-9]{4}"), "cfop.R1");
  private static final Pattern SYMBOL = Pattern.compile("[^\\p{L}\\p{N}]");
  private static final String MASK = "d.ddd";
  private static final List<CfopInfo> ROWS = rows(CfopCfopData.ROWS);

  private Cfop() {}

  /**
   * The record of a CFOP code: the code in the {@code X.XXX} form, the wording in force, the
   * direction and the destination (cfop.R4, R5).
   */
  public record CfopInfo(String code, String description, String direction, String destination) {}

  /**
   * Whether the value is one of the 619 codes of the table (cfop.R3). Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return get(value).isPresent();
  }

  /**
   * The record of a code, or empty when the value is not one of the 619 codes (C-NULL-1). Never
   * throws.
   */
  public static Optional<CfopInfo> get(@Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .flatMap(s -> ROWS.stream().filter(r -> r.code().replace(".", "").equals(s)).findFirst());
  }

  /** Formats as {@code X.XXX} (cfop.R6). Checks the shape only. */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, canonical("cfop.format", value));
  }

  /** The 4-digit canonical form (cfop.R7). Does not check the table. */
  public static String parse(@Nullable String value) {
    return canonical("cfop.parse", value);
  }

  /** The canonical form, or {@code invalid_input} naming the rule the value fails. */
  private static String canonical(String fn, @Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT, fn, failedRule(value), fn + ": wrong shape"));
  }

  /** Names cfop.R2 for a symbol, else cfop.R1 for a letter, a wrong length or a missing value. */
  private static String failedRule(@Nullable String value) {
    String bare = Normalise.bounded(value).orElse("").replaceAll("[. ]", "");
    return SYMBOL.matcher(bare).find() ? "cfop.R2" : "cfop.R1";
  }

  private static List<CfopInfo> rows(List<String> blocks) {
    return Rows.of(blocks).stream().map(c -> new CfopInfo(c[0], c[1], c[2], c[3])).toList();
  }
}
