package br.com.brasilinterface;

import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** The 26 states and the Federal District: IBGE code, UF, name, region and time zone (state.R1). */
public final class State {
  private static final Normalise.Shape CODE =
      new Normalise.Shape("", false, Pattern.compile("[0-9]{2}"), "state.R4");
  // Region codes are ASCII only: U+017F (long s) must not fold to S (C-NORM-5).
  private static final Normalise.Shape REGION =
      new Normalise.Shape("", true, Pattern.compile("N|NE|SE|S|CO"), "state.R6");
  private static final List<Row> ROWS =
      Rows.of(StateStatesData.ROWS).stream()
          .map(c -> new Row(new StateInfo(c[0], c[1], c[2], c[3]), c[4], c[5]))
          .toList();
  private static final List<StateInfo> STATES = ROWS.stream().map(Row::info).toList();
  private static final List<RegionInfo> REGIONS =
      Data.STATE_REGIONS.entrySet().stream()
          .sorted(Map.Entry.comparingByKey())
          .map(e -> new RegionInfo(e.getKey(), e.getValue()))
          .toList();

  private State() {}

  /** One UF: its 2-digit IBGE code, abbreviation, name and region code (state.R1 to R3). */
  public record StateInfo(String ibgeCode, String uf, String name, String region) {}

  /** One region: its code (N, NE, SE, S or CO) and its name (state.R3). */
  public record RegionInfo(String code, String name) {}

  /** A data row: the UF, its time zone (empty for AM, state.R11) and its capital (state.R13). */
  private record Row(StateInfo info, String timezone, String capital) {}

  /** The UF with this 2-digit IBGE code, or empty. Never throws for the key (C-NULL-1). */
  public static Optional<StateInfo> getByIbgeCode(@Nullable String code) {
    return Normalise.canonical(code, CODE)
        .flatMap(key -> STATES.stream().filter(s -> s.ibgeCode().equals(key)).findFirst());
  }

  /** The name of the UF with this IBGE code, or empty (C-NULL-1). */
  public static Optional<String> getNameByCode(@Nullable String code) {
    return getByIbgeCode(code).map(StateInfo::name);
  }

  /**
   * The IBGE code of the UF with this name, or empty. The name matches exactly after trim, accent
   * and case folding (state.R7).
   */
  public static Optional<String> getCodeByName(@Nullable String name) {
    Optional<String> key = Normalise.bounded(name).map(Normalise::fold);
    return key.flatMap(
        wanted ->
            STATES.stream()
                .filter(s -> Normalise.fold(s.name()).equals(wanted))
                .map(StateInfo::ibgeCode)
                .findFirst());
  }

  /**
   * The offset from Greenwich of the UF, as {@code -HH:MM} (state.R8 to R10, R12). Raises {@code
   * invalid_argument} for an unknown UF and {@code unsupported} for AM (state.R11).
   */
  public static String getTimezone(@Nullable String uf) {
    String zone = rowOf(Uf.of("state.getTimezone", uf, "state.R5")).timezone();
    if (zone.isEmpty()) {
      throw new BrasilInterfaceException(
          ErrorKind.UNSUPPORTED,
          "state.getTimezone",
          "state.R11",
          "state.getTimezone: AM has two time zones and no municipality table (DEC-118)");
    }
    return zone;
  }

  /**
   * The capital of the UF, as a municipality name (state.R13). Raises {@code invalid_argument} for
   * an unknown UF (state.R5). AM has a capital, so it does not raise {@code unsupported}.
   */
  public static String getCapital(@Nullable String uf) {
    return rowOf(Uf.of("state.getCapital", uf, "state.R5")).capital();
  }

  /** The data row of a canonical UF code. */
  private static Row rowOf(String code) {
    return ROWS.stream().filter(r -> r.info().uf().equals(code)).findFirst().orElseThrow();
  }

  /** All 27 UFs, in ascending IBGE code order (C-NULL-2). */
  public static List<StateInfo> list() {
    return STATES;
  }

  /**
   * The UFs of one region, in code order. Raises {@code invalid_argument} for a region that is not
   * N, NE, SE, S or CO (state.R6).
   */
  public static List<StateInfo> listByRegion(@Nullable String region) {
    String key =
        Normalise.canonicalText(region, REGION)
            .orElseThrow(
                () ->
                    BrasilInterfaceException.badArgument(
                        "state.listByRegion",
                        "region",
                        "state.R6",
                        "state.listByRegion: region is not N, NE, SE, S or CO"));
    return STATES.stream().filter(s -> s.region().equals(key)).toList();
  }

  /** The five regions, in code order (state.R3). */
  public static List<RegionInfo> getRegions() {
    return REGIONS;
  }
}
