package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * Area codes (DDD): the DDD of each municipality, and the UFs and DDDs of each code (areaCode.R1 to
 * R6).
 */
public final class AreaCode {
  private static final Normalise.Shape CODE =
      new Normalise.Shape(" ", false, Pattern.compile("[0-9]{7}"), "areaCode.R3");
  private static final Normalise.Shape DDD =
      new Normalise.Shape(" ", false, Pattern.compile("[0-9]{2}"), "areaCode.R4");
  // Rows: code, ddd, uf.
  private static final List<String[]> ROWS = Rows.of(AreaCodeAreaCodesData.ROWS);

  private AreaCode() {}

  /** A DDD and the UFs it covers, sorted, one or two of them. */
  public record AreaCodeInfo(String ddd, List<String> states) {}

  /**
   * The DDD of the current municipality with this 7-digit code, or empty when the code is absent,
   * malformed or not current. Never throws (C-NULL-1).
   */
  public static Optional<String> getByMunicipalityCode(@Nullable String code) {
    return Normalise.canonical(code, CODE)
        .flatMap(s -> ROWS.stream().filter(r -> r[0].equals(s)).map(r -> r[1]).findFirst());
  }

  /**
   * The DDD with its UFs. A value that is not 2 digits is invalid_input (areaCode.R4); a 2-digit
   * value that is not one of the 67 DDDs is invalid_input (areaCode.R1).
   */
  public static AreaCodeInfo getInfo(@Nullable String ddd) {
    String code = Normalise.require("areaCode.getInfo", ddd, DDD);
    List<String> states =
        ROWS.stream().filter(r -> r[1].equals(code)).map(r -> r[2]).distinct().sorted().toList();
    if (states.isEmpty()) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT,
          "areaCode.getInfo",
          "areaCode.R1",
          "areaCode.getInfo: not one of the 67 DDDs");
    }
    return new AreaCodeInfo(code, states);
  }

  /** The DDDs with a current municipality in the UF, sorted. An unknown UF is invalid_argument. */
  public static List<String> listByState(@Nullable String uf) {
    String state = Uf.of("areaCode.listByState", uf);
    return ROWS.stream()
        .filter(r -> r[2].equals(state))
        .map(r -> r[1])
        .distinct()
        .sorted()
        .toList();
  }
}
