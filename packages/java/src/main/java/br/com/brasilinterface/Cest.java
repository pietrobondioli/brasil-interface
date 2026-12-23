package br.com.brasilinterface;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * CEST, the tax substitution code: 7 digits, shown as SS.III.SS, with its items in force (cest.R1
 * to R9).
 */
public final class Cest {
  // C-NORM-3: the dot and the space are removed. Seven ASCII digits remain (R1, R2, R3).
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(". ", false, Pattern.compile("[0-9]{7}"), "cest.R1");
  private static final Pattern SYMBOL = Pattern.compile("[^\\p{L}\\p{N}]");
  private static final String MASK = "dd.ddd.dd";
  private static final List<String[]> SEGMENTS = Rows.of(CestSegmentsData.ROWS);
  private static final Map<String, List<String[]>> ROWS_BY_CODE = rowsByCode();

  private Cest() {}

  /**
   * One item in force of a CEST code (cest.R6): annex, item, NCM entries as printed, description.
   */
  public record CestItem(String annex, String item, List<String> ncm, String description) {}

  /** The record of a CEST code (cest.R6): the code, the segment name and the items in force. */
  public record CestInfo(String cest, String segment, List<CestItem> items) {}

  /** Whether the value is an item in force in the table of 22/12/2026 (cest.R5). Never throws. */
  public static boolean isValid(@Nullable String value) {
    return get(value).isPresent();
  }

  /**
   * The rows of each code, built once: the table is already in annex and item order (cest_data.py).
   */
  private static Map<String, List<String[]>> rowsByCode() {
    Map<String, List<String[]>> byCode = new HashMap<>();
    for (String[] r : Rows.of(CestCestData.ROWS)) {
      byCode.computeIfAbsent(r[0].replace(".", ""), k -> new ArrayList<>()).add(r);
    }
    return byCode;
  }

  /**
   * The record of a code, or empty when it is not an item in force (cest.R4, R5, C-NULL-1). Never
   * throws.
   */
  public static Optional<CestInfo> get(@Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .flatMap(
            c ->
                SEGMENTS.stream()
                    .filter(r -> r[0].equals(c.substring(0, 2)))
                    .map(r -> new CestInfo(c, r[1], items(c)))
                    .findFirst())
        .filter(info -> !info.items().isEmpty());
  }

  /** The items of a code, each with its NCM entries (a `;` between them in the table). */
  private static List<CestItem> items(String code) {
    return ROWS_BY_CODE.getOrDefault(code, List.of()).stream()
        .map(
            r ->
                new CestItem(
                    r[1], r[2], r[3].isEmpty() ? List.of() : List.of(r[3].split(";")), r[4]))
        .toList();
  }

  /**
   * Formats the 7 digits as {@code SS.III.SS} (cest.R7). Does not check the segment list or the
   * items in force (C-SIG-2).
   */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, canonical("cest.format", value));
  }

  /**
   * The 7-digit canonical form (cest.R8). Does not check the segment list or the items in force.
   */
  public static String parse(@Nullable String value) {
    return canonical("cest.parse", value);
  }

  /** The canonical form, or {@code invalid_input} naming the rule the value fails. */
  private static String canonical(String fn, @Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT, fn, failedRule(value), fn + ": wrong shape"));
  }

  /** Names cest.R3 for a symbol, else cest.R1 for a letter, a wrong length or a missing value. */
  private static String failedRule(@Nullable String value) {
    String bare = Normalise.bounded(value).orElse("").replaceAll("[. ]", "");
    return SYMBOL.matcher(bare).find() ? "cest.R3" : "cest.R1";
  }
}
