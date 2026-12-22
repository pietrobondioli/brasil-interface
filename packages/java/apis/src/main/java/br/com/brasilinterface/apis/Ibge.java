package br.com.brasilinterface.apis;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;
import java.util.function.Function;
import org.jspecify.annotations.Nullable;

/** The IBGE territory lists and the CNAE subclasses (spec domain {@code ibge}). */
public final class Ibge {
  private static final String BASE = "https://servicodados.ibge.gov.br";

  private Ibge() {}

  /** One macro-region: its IBGE code, its letter code, and its name. */
  public record Region(String ibgeCode, String code, String name) {}

  /** One federative unit, with its region. */
  public record State(String ibgeCode, String uf, String name, Region region) {}

  /** One municipality, with the UF it is in. */
  public record Municipality(String ibgeCode, String name, String uf) {}

  /** One CNAE subclass, with its class and its scope notes. */
  public record CnaeSubclass(
      String code, String description, String classCode, List<String> observations) {}

  /** The 27 states, by UF. */
  public static List<State> listStates() {
    return listStates(ClientOptions.builder().build());
  }

  /** As {@link #listStates()}, with the client options. */
  public static List<State> listStates(ClientOptions options) {
    String fn = "ibge.listStates";
    Object body = Http.getJson(Http.clientOf(fn, BASE, options), "/api/v1/localidades/estados");
    return sorted(listOf(fn, body, Ibge::stateOf), State::uf);
  }

  /** The five regions, by code. */
  public static List<Region> listRegions() {
    return listRegions(ClientOptions.builder().build());
  }

  /** As {@link #listRegions()}, with the client options. */
  public static List<Region> listRegions(ClientOptions options) {
    String fn = "ibge.listRegions";
    Object body = Http.getJson(Http.clientOf(fn, BASE, options), "/api/v1/localidades/regioes");
    return sorted(listOf(fn, body, Ibge::regionOf), Region::code);
  }

  /** The municipalities of a UF, by IBGE code. */
  public static List<Municipality> listMunicipalities(@Nullable String uf) {
    return listMunicipalities(uf, ClientOptions.builder().build());
  }

  /** As {@link #listMunicipalities(String)}, with the client options. */
  public static List<Municipality> listMunicipalities(@Nullable String uf, ClientOptions options) {
    String fn = "ibge.listMunicipalities";
    Http.Client client = Http.clientOf(fn, BASE, options);
    Object body =
        Http.getJson(client, "/api/v1/localidades/estados/" + Text.ufOf(fn, uf) + "/municipios");
    return sorted(listOf(fn, body, Ibge::municipalityOf), Municipality::ibgeCode);
  }

  /** The municipality with a 7-digit IBGE code, or empty when IBGE has none with that code. */
  public static Optional<Municipality> getMunicipality(@Nullable String code) {
    return getMunicipality(code, ClientOptions.builder().build());
  }

  /** As {@link #getMunicipality(String)}, with the client options. */
  public static Optional<Municipality> getMunicipality(
      @Nullable String code, ClientOptions options) {
    String fn = "ibge.getMunicipality";
    Http.Client client = Http.clientOf(fn, BASE, options);
    Object body = Http.getJson(client, "/api/v1/localidades/municipios/" + Text.codeOf(fn, code));
    return oneOf(fn, body, Ibge::municipalityOf);
  }

  /** The CNAE subclass with a 7-digit code, or empty when there is none with that code. */
  public static Optional<CnaeSubclass> getCnae(@Nullable String code) {
    return getCnae(code, ClientOptions.builder().build());
  }

  /** As {@link #getCnae(String)}, with the client options. */
  public static Optional<CnaeSubclass> getCnae(@Nullable String code, ClientOptions options) {
    String fn = "ibge.getCnae";
    Http.Client client = Http.clientOf(fn, BASE, options);
    Object body = Http.getJson(client, "/api/v2/cnae/subclasses/" + Text.codeOf(fn, code));
    return oneOf(fn, body, Ibge::cnaeOf);
  }

  private static Region regionOf(Item raw) {
    return new Region(raw.id(), raw.text("sigla"), raw.text("nome"));
  }

  private static State stateOf(Item raw) {
    return new State(raw.id(), raw.text("sigla"), raw.text("nome"), regionOf(raw.item("regiao")));
  }

  /**
   * The UF is read under {@code regiao-imediata}: {@code microrregiao} is null for some
   * municipalities (R8).
   */
  private static Municipality municipalityOf(Item raw) {
    String uf = raw.item("regiao-imediata").item("regiao-intermediaria").item("UF").text("sigla");
    return new Municipality(raw.id(), raw.text("nome"), uf);
  }

  private static CnaeSubclass cnaeOf(Item raw) {
    return new CnaeSubclass(
        raw.id(), raw.text("descricao"), raw.item("classe").id(), raw.texts("observacoes"));
  }

  /** The records of a list reply. Anything but a JSON array is {@code upstream} (R12). */
  private static <T> List<T> listOf(String fn, Object body, Function<Item, T> read) {
    if (!(body instanceof List<?> items)) {
      throw Http.mismatch(fn);
    }
    List<T> out = new ArrayList<>();
    for (Object raw : items) {
      out.add(read.apply(new Item(fn, raw)));
    }
    return out;
  }

  /**
   * The record of a one-result reply, or empty for the empty list the API gives for no result
   * (R11).
   */
  private static <T> Optional<T> oneOf(String fn, Object body, Function<Item, T> read) {
    if (body instanceof List<?> items && items.isEmpty()) {
      return Optional.empty();
    }
    return Optional.of(read.apply(new Item(fn, body)));
  }

  /** Sorts by a text key, in string order (C-NULL-2, R10). */
  private static <T> List<T> sorted(List<T> items, Function<T, String> key) {
    return items.stream().sorted(Comparator.comparing(key)).toList();
  }
}
