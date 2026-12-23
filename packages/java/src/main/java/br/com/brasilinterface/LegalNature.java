package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * LegalNature, the natureza jurídica code: NNN-D, with the 92 codes of the table
 * (legalNature.R1 to R14).
 */
public final class LegalNature {
  // Every shape failure, a value over the cap or not text included, breaks R8 (DEC-223, DEC-225).
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape("- ", false, Pattern.compile("[0-9]{4}"), "legalNature.R8");
  private static final String MASK = "ddd-d";
  private static final List<LegalNatureInfo> ROWS = rows(LegalNatureLegalNatureData.ROWS);

  private LegalNature() {}

  /**
   * A legal nature code, as {@link #get} and {@link #list} give it: the 4-digit code, the name as
   * the
   * TNJ 2021 prints it, and the category, the first digit (legalNature.R9, R10).
   */
  public record LegalNatureInfo(String code, String description, String category) {}

  /**
   * Whether the value is one of the 92 codes of the table (legalNature.R3). Never throws for a bad
   * value.
   */
  public static boolean isValid(@Nullable String value) {
    return get(value).isPresent();
  }

  /**
   * The record of a code, or empty when the value is not one of the 92 codes (C-NULL-1). Never
   * throws.
   */
  public static Optional<LegalNatureInfo> get(@Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .flatMap(code -> ROWS.stream().filter(r -> r.code().equals(code)).findFirst());
  }

  /**
   * The name of a code, or empty when the value is not one of the 92 codes (C-NULL-1). Never
   * throws.
   */
  public static Optional<String> getDescription(@Nullable String value) {
    return get(value).map(LegalNatureInfo::description);
  }

  /** Formats as {@code NNN-D} (legalNature.R12). Checks the shape only, not the table (C-SIG-2). */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, Normalise.require("legalNature.format", value, SHAPE));
  }

  /**
   * The 4-digit canonical form (legalNature.R13). Checks the shape only, not the table (C-SIG-2).
   */
  public static String parse(@Nullable String value) {
    return Normalise.require("legalNature.parse", value, SHAPE);
  }

  /** A code of the table, for test data only (C-SIG-5): never use it as a real code. */
  public static String generate() {
    return ROWS.get(Digits.randomIndex(ROWS.size())).code();
  }

  /** The 92 records, in ascending code order (legalNature.R5, R14). */
  public static List<LegalNatureInfo> list() {
    return ROWS;
  }

  /**
   * The records of one category, in ascending code order (legalNature.R10, R14). The category is
   * trimmed (legalNature.R6). Throws invalid_argument, field {@code category}, for anything that is
   * not 1 to 5.
   */
  public static List<LegalNatureInfo> listByCategory(@Nullable String category) {
    String digit = category == null ? null : Normalise.trim(category);
    if (digit == null || !Data.LEGAL_NATURE_CATEGORIES.containsKey(digit)) {
      throw BrasilInterfaceException.badArgument(
          "legalNature.listByCategory",
          "category",
          "legalNature.R10",
          "category must be 1, 2, 3, 4 or 5");
    }
    return ROWS.stream().filter(r -> r.category().equals(digit)).toList();
  }

  private static List<LegalNatureInfo> rows(List<String> blocks) {
    return Rows.of(blocks).stream().map(c -> new LegalNatureInfo(c[0], c[1], c[2])).toList();
  }
}
