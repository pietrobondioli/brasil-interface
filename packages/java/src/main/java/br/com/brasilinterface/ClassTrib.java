package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** The cClassTrib code of a product: 6 digits (classTrib.R1 to R3). */
public final class ClassTrib {
  // C-NORM-3: the space is the only separator. A dot, a hyphen or a letter is never a digit (R1).
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(" ", false, Pattern.compile("[0-9]{6}"), "classTrib.R1");
  private static final List<ClassTribInfo> ROWS = rows(ClassTribClassTribData.ROWS);

  private ClassTrib() {}

  /**
   * The record of a cClassTrib code: the six-digit code, the description as printed on the page,
   * the CST (the first three digits), and the validity dates, validUntil empty while in force
   * (classTrib.R2, R3, DEC-245).
   */
  public record ClassTribInfo(
      String code, String description, String cst, String validFrom, Optional<String> validUntil) {}

  /**
   * Whether the value is one of the 173 codes of the table, after the shape check (classTrib.R2).
   * Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return get(value).isPresent();
  }

  /**
   * The record of a code, or empty when the value is not one of the 173 codes (C-NULL-1). Never
   * throws.
   */
  public static Optional<ClassTribInfo> get(@Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .flatMap(s -> ROWS.stream().filter(r -> r.code().equals(s)).findFirst());
  }

  /** A cell of the table: empty when the cell is blank. */
  private static Optional<String> optional(String cell) {
    return Optional.of(cell).filter(s -> !s.isEmpty());
  }

  private static List<ClassTribInfo> rows(List<String> blocks) {
    return Rows.of(blocks).stream()
        .map(c -> new ClassTribInfo(c[0], c[1], c[2], c[3], optional(c[4])))
        .toList();
  }
}
