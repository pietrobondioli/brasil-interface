package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import org.jspecify.annotations.Nullable;

/** Brazilian municipalities by IBGE code, name and UF (municipality.R1 to R8). */
public final class Municipality {
  private static final Normalise.Shape CODE =
      new Normalise.Shape("", false, Pattern.compile("[0-9]{7}"), "municipality.R1");
  private static final Normalise.Shape DDD =
      new Normalise.Shape("", false, Pattern.compile("[0-9]{2}"), "municipality.R11");
  private static final List<MunicipalityInfo> ROWS = parse(MunicipalityMunicipalitiesData.ROWS);
  // Rows: code, ddd, uf.
  private static final List<String[]> AREA_ROWS = Rows.of(MunicipalityAreaCodesData.ROWS);

  private Municipality() {}

  /** One municipality: the 7-digit IBGE code, the name and the UF. */
  public record MunicipalityInfo(String code, String name, String uf) {}

  /**
   * The municipality with this 7-digit code, or empty. Never throws for a bad code
   * (municipality.R1, R2).
   */
  public static Optional<MunicipalityInfo> getByCode(@Nullable String code) {
    return Normalise.canonical(code, CODE)
        .flatMap(s -> ROWS.stream().filter(r -> r.code().equals(s)).findFirst());
  }

  /** The IBGE code of the municipality with this name in this UF, or empty (municipality.R3). */
  public static Optional<String> getCodeByName(@Nullable String name, @Nullable String uf) {
    String state = Uf.of("municipality.getCodeByName", uf);
    Optional<String> wanted = Normalise.bounded(name).filter(s -> !s.isEmpty());
    if (wanted.isEmpty()) {
      return Optional.empty();
    }
    String key = Normalise.fold(wanted.get());
    return ROWS.stream()
        .filter(r -> r.uf().equals(state) && Normalise.fold(r.name()).equals(key))
        .map(MunicipalityInfo::code)
        .findFirst();
  }

  /** Every municipality, in code order (municipality.R10). */
  public static List<MunicipalityInfo> list() {
    return ROWS;
  }

  /**
   * The current municipalities of one DDD, in code order (municipality.R11). A value that is not 2
   * digits is invalid_input, and so is a 2-digit value that is not one of the 67 DDDs.
   */
  public static List<MunicipalityInfo> listByAreaCode(@Nullable String ddd) {
    String code = Normalise.require("municipality.listByAreaCode", ddd, DDD);
    Set<String> codes =
        AREA_ROWS.stream()
            .filter(r -> r[1].equals(code))
            .map(r -> r[0])
            .collect(Collectors.toSet());
    if (codes.isEmpty()) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT,
          "municipality.listByAreaCode",
          "municipality.R11",
          "municipality.listByAreaCode: not one of the 67 DDDs");
    }
    return ROWS.stream().filter(m -> codes.contains(m.code())).toList();
  }

  private static List<MunicipalityInfo> parse(List<String> blocks) {
    return Rows.of(blocks).stream().map(c -> new MunicipalityInfo(c[0], c[1], c[2])).toList();
  }
}
