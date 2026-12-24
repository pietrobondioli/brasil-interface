package br.com.brasilinterface.apis;

import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** The BrasilAPI routes: public Brazilian data behind one API (spec domain {@code brasilApi}). */
public final class BrasilApi {
  private static final String BASE = "https://brasilapi.com.br";
  private static final long MIN_YEAR = 1900;
  private static final long MAX_YEAR = 2199;
  private static final long MAX_SAFE = (1L << 53) - 1;
  private static final int DOMAIN_LONGEST = 253;
  private static final Pattern DIGITS_14 = Pattern.compile("[0-9]{14}");
  private static final Pattern DIGITS_2 = Pattern.compile("[0-9]{2}");
  private static final Pattern DIGITS_8 = Pattern.compile("[0-9]{8}");
  private static final Pattern ISBN = Pattern.compile("[0-9]{9}[0-9X]|[0-9]{13}");
  private static final Pattern DOMAIN =
      Pattern.compile("(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\\.)+br");
  private static final Pattern UPPER = Pattern.compile("[A-Z]");

  private BrasilApi() {}

  /** A bank or payment institution. {@code code} is the COMPE code, empty when there is none. */
  public record Bank(String ispb, String name, Optional<Long> code, String fullName) {}

  /** The state and the cities of an area code (DDD). */
  public record DddInfo(String state, List<String> cities) {}

  /** A national holiday. {@code category} is the service's type, for example {@code national}. */
  public record Holiday(String date, String name, String category) {}

  /** A car brand of the FIPE table: its code as text, and its name. */
  public record FipeBrand(String code, String name) {}

  /** A company in the CNPJ register. {@code tradeName} is empty text when there is none. */
  public record CnpjInfo(
      String cnpj,
      String legalName,
      String tradeName,
      String status,
      Optional<String> openedOn,
      String city,
      String uf,
      String zipCode) {}

  /** A book, by its ISBN-13. */
  public record IsbnBook(
      String isbn,
      String title,
      Optional<String> subtitle,
      List<String> authors,
      Optional<String> publisher,
      Optional<Long> year) {}

  /** An NCM code. {@code endDate} is {@code 9999-12-31} when the code has no end. */
  public record NcmCode(String code, String description, String startDate, String endDate) {}

  /** An institution that takes part in Pix. */
  public record PixParticipant(
      String ispb,
      String name,
      String shortName,
      String modality,
      String participationType,
      Optional<String> startedOn) {}

  /**
   * Whether a {@code .br} domain is free to register: {@code available} is false when it is taken.
   */
  public record DomainAvailability(String domain, boolean available) {}

  /** A reference rate or index. {@code value} is the decimal text, for example {@code 13.75}. */
  public record Rate(String name, String value) {}

  /** One day of a CPTEC forecast. */
  public record CptecDay(String date, String condition, Optional<Long> min, Optional<Long> max) {}

  /** The forecast of a CPTEC city: its days, in the order of the reply. */
  public record CptecForecast(String city, String state, String updatedOn, List<CptecDay> days) {}

  /** The CNPJ of one company, with its 14 digits (brasilApi.R3, R4). */
  public static CnpjInfo cnpj(@Nullable String value) {
    return cnpj(value, ClientOptions.builder().build());
  }

  /** As {@link #cnpj(String)}, with the client options. */
  public static CnpjInfo cnpj(@Nullable String value, ClientOptions options) {
    String fn = "brasilApi.cnpj";
    Http.Client client = Http.clientOf(fn, BASE, options);
    String key =
        formOf(
            fn,
            "cnpj",
            "brasilApi.R3",
            DIGITS_14,
            trimmedCapped(fn, "cnpj", "brasilApi.R3", value).replaceAll("[./ -]", ""));
    Object body =
        Http.getJson(client, "/api/cnpj/v1/" + key, new Http.Refusal("cnpj", "brasilApi.R3"));
    return cnpjOf(new Item(fn, body));
  }

  /** Every bank and payment institution, by ISPB (brasilApi.R5). */
  public static List<Bank> banks() {
    return banks(ClientOptions.builder().build());
  }

  /** As {@link #banks()}, with the client options. */
  public static List<Bank> banks(ClientOptions options) {
    String fn = "brasilApi.banks";
    Object body = Http.getJson(Http.clientOf(fn, BASE, options), "/api/banks/v1");
    return Item.listOf(fn, body, BrasilApi::bankOf).stream()
        .sorted(Comparator.comparing(Bank::ispb))
        .toList();
  }

  /**
   * The state and the cities of an area code, or empty when there is no such DDD (brasilApi.R6,
   * R7).
   */
  public static Optional<DddInfo> ddd(@Nullable String value) {
    return ddd(value, ClientOptions.builder().build());
  }

  /** As {@link #ddd(String)}, with the client options. */
  public static Optional<DddInfo> ddd(@Nullable String value, ClientOptions options) {
    String fn = "brasilApi.ddd";
    Http.Client client = Http.clientOf(fn, BASE, options);
    String key =
        formOf(
            fn, "ddd", "brasilApi.R6", DIGITS_2, trimmedCapped(fn, "ddd", "brasilApi.R6", value));
    return Http.getJsonOr404(client, "/api/ddd/v1/" + key, new Http.Refusal("ddd", "brasilApi.R6"))
        .map(body -> dddOf(new Item(fn, body)));
  }

  /** The national holidays of one year, from 1900 to 2199 (brasilApi.R8, R9). */
  public static List<Holiday> holidays(long year) {
    return holidays(year, ClientOptions.builder().build());
  }

  /** As {@link #holidays(long)}, with the client options. */
  public static List<Holiday> holidays(long year, ClientOptions options) {
    String fn = "brasilApi.holidays";
    Http.Client client = Http.clientOf(fn, BASE, options);
    if (year < MIN_YEAR || year > MAX_YEAR) {
      throw Http.invalidArgument(fn, "year", "brasilApi.R8", fn + ": year is outside 1900 to 2199");
    }
    Object body = Http.getJson(client, "/api/feriados/v1/" + year);
    return Item.listOf(fn, body, BrasilApi::holidayOf).stream()
        .sorted(Comparator.comparing(Holiday::date).thenComparing(Holiday::name))
        .toList();
  }

  /** The car brands of the FIPE table (brasilApi.R10). The price lookup is not specified. */
  public static List<FipeBrand> fipe() {
    return fipe(ClientOptions.builder().build());
  }

  /** As {@link #fipe()}, with the client options. */
  public static List<FipeBrand> fipe(ClientOptions options) {
    String fn = "brasilApi.fipe";
    Object body = Http.getJson(Http.clientOf(fn, BASE, options), "/api/fipe/marcas/v1");
    return Item.listOf(fn, body, BrasilApi::brandOf).stream()
        .sorted(Comparator.comparing(FipeBrand::code))
        .toList();
  }

  /** One book by its ISBN, with the hyphens and spaces removed (brasilApi.R11, R12). */
  public static IsbnBook isbn(@Nullable String value) {
    return isbn(value, ClientOptions.builder().build());
  }

  /** As {@link #isbn(String)}, with the client options. */
  public static IsbnBook isbn(@Nullable String value, ClientOptions options) {
    String fn = "brasilApi.isbn";
    Http.Client client = Http.clientOf(fn, BASE, options);
    String key =
        formOf(
            fn,
            "isbn",
            "brasilApi.R11",
            ISBN,
            trimmedCapped(fn, "isbn", "brasilApi.R11", value)
                .replaceAll("[ -]", "")
                .toUpperCase(Locale.ROOT));
    Object body =
        Http.getJson(client, "/api/isbn/v1/" + key, new Http.Refusal("isbn", "brasilApi.R11"));
    return isbnOf(new Item(fn, body));
  }

  /** One NCM code, or empty when the code is not in the nomenclature (brasilApi.R13, R14). */
  public static Optional<NcmCode> ncm(@Nullable String value) {
    return ncm(value, ClientOptions.builder().build());
  }

  /** As {@link #ncm(String)}, with the client options. */
  public static Optional<NcmCode> ncm(@Nullable String value, ClientOptions options) {
    String fn = "brasilApi.ncm";
    Http.Client client = Http.clientOf(fn, BASE, options);
    String key =
        formOf(
            fn,
            "code",
            "brasilApi.R13",
            DIGITS_8,
            trimmedCapped(fn, "code", "brasilApi.R13", value).replace(".", ""));
    return Http.getJsonOr404(client, "/api/ncm/v1/" + key, null)
        .map(body -> ncmOf(new Item(fn, body)));
  }

  /** The institutions that take part in Pix, by ISPB (brasilApi.R15). */
  public static List<PixParticipant> pixParticipants() {
    return pixParticipants(ClientOptions.builder().build());
  }

  /** As {@link #pixParticipants()}, with the client options. */
  public static List<PixParticipant> pixParticipants(ClientOptions options) {
    String fn = "brasilApi.pixParticipants";
    Object body = Http.getJson(Http.clientOf(fn, BASE, options), "/api/pix/v1/participants");
    return Item.listOf(fn, body, BrasilApi::participantOf).stream()
        .sorted(Comparator.comparing(PixParticipant::ispb))
        .toList();
  }

  /** Whether a {@code .br} domain is free to register (brasilApi.R16, R17). Not RDAP (DEC-66). */
  public static DomainAvailability registroBrAvailability(@Nullable String domain) {
    return registroBrAvailability(domain, ClientOptions.builder().build());
  }

  /** As {@link #registroBrAvailability(String)}, with the client options. */
  public static DomainAvailability registroBrAvailability(
      @Nullable String domain, ClientOptions options) {
    String fn = "brasilApi.registroBrAvailability";
    Http.Client client = Http.clientOf(fn, BASE, options);
    String key = domainOf(fn, domain);
    Object body = Http.getJson(client, "/api/registrobr/v1/" + key);
    return availabilityOf(fn, new Item(fn, body));
  }

  /** The reference rates and indexes, by name (brasilApi.R18). */
  public static List<Rate> rates() {
    return rates(ClientOptions.builder().build());
  }

  /** As {@link #rates()}, with the client options. */
  public static List<Rate> rates(ClientOptions options) {
    String fn = "brasilApi.rates";
    Object body = Http.getJsonKeepingNumbers(Http.clientOf(fn, BASE, options), "/api/taxas/v1");
    return Item.listOf(fn, body, BrasilApi::rateOf).stream()
        .sorted(Comparator.comparing(Rate::name))
        .toList();
  }

  /**
   * The forecast of a CPTEC city by its code, or empty when there is no such city (brasilApi.R19,
   * R20).
   */
  public static Optional<CptecForecast> cptec(long cityId) {
    return cptec(cityId, ClientOptions.builder().build());
  }

  /** As {@link #cptec(long)}, with the client options. */
  public static Optional<CptecForecast> cptec(long cityId, ClientOptions options) {
    String fn = "brasilApi.cptec";
    Http.Client client = Http.clientOf(fn, BASE, options);
    if (cityId < 1 || cityId > MAX_SAFE) {
      throw Http.invalidArgument(fn, "cityId", "brasilApi.R19", fn + ": cityId is not above 0");
    }
    return Http.getJsonOr404(client, "/api/cptec/v1/clima/previsao/" + cityId, null)
        .map(body -> forecastOf(new Item(fn, body)));
  }

  /** The key once trimmed and stripped of its separators: its form must match (C-NORM-4). */
  private static String formOf(String fn, String field, String rule, Pattern form, String text) {
    if (!form.matcher(text).matches()) {
      throw Http.invalidArgument(fn, field, rule, fn + ": " + field + " has the wrong form");
    }
    return text;
  }

  /**
   * The value trimmed, or invalid_argument naming the argument's {@code rule} when it is over 256
   * code points before the trim (DEC-335).
   */
  private static String trimmedCapped(
      String fn, String field, String rule, @Nullable String value) {
    if (!Text.withinCap(value)) {
      throw Http.invalidArgument(fn, field, rule, fn + ": " + field + " is over 256 code points");
    }
    if (value == null || !Text.wellFormed(value)) {
      throw Http.invalidInput(fn, field, "C-NORM-1", fn + ": " + field + " is not valid text");
    }
    return Text.trimmed(value);
  }

  /** The domain, trimmed and lower-cased in ASCII (brasilApi.R16). */
  private static String domainOf(String fn, @Nullable String value) {
    String key =
        UPPER
            .matcher(trimmedCapped(fn, "domain", "brasilApi.R16", value))
            .replaceAll(m -> m.group().toLowerCase(Locale.ROOT));
    if (key.length() > DOMAIN_LONGEST || !DOMAIN.matcher(key).matches()) {
      throw Http.invalidArgument(fn, "domain", "brasilApi.R16", fn + ": domain is not a .br name");
    }
    return key;
  }

  /** Reads a CnpjInfo (brasilApi.R4). */
  private static CnpjInfo cnpjOf(Item raw) {
    return new CnpjInfo(
        raw.text("cnpj"),
        raw.text("razao_social"),
        raw.text("nome_fantasia"),
        raw.text("descricao_situacao_cadastral"),
        raw.optText("data_inicio_atividade"),
        raw.text("municipio"),
        raw.text("uf"),
        raw.digits("cep", 8, ""));
  }

  /** Reads a Bank (brasilApi.R5). */
  private static Bank bankOf(Item raw) {
    return new Bank(raw.text("ispb"), raw.text("name"), raw.optLong("code"), raw.text("fullName"));
  }

  /** Reads a DddInfo (brasilApi.R7). */
  private static DddInfo dddOf(Item raw) {
    return new DddInfo(raw.text("state"), raw.texts("cities"));
  }

  /** Reads a Holiday (brasilApi.R9). */
  private static Holiday holidayOf(Item raw) {
    return new Holiday(raw.text("date"), raw.text("name"), raw.text("type"));
  }

  /** Reads a FipeBrand (brasilApi.R10). */
  private static FipeBrand brandOf(Item raw) {
    return new FipeBrand(raw.text("valor"), raw.text("nome"));
  }

  /** Reads an IsbnBook (brasilApi.R12). */
  private static IsbnBook isbnOf(Item raw) {
    return new IsbnBook(
        raw.digits("isbn", 13, ""),
        raw.text("title"),
        raw.optText("subtitle"),
        raw.texts("authors"),
        raw.optText("publisher"),
        raw.optLong("year"));
  }

  /** Reads an NcmCode (brasilApi.R14). */
  private static NcmCode ncmOf(Item raw) {
    return new NcmCode(
        raw.digits("codigo", 8, "."),
        raw.text("descricao"),
        raw.text("data_inicio"),
        raw.text("data_fim"));
  }

  /** Reads a PixParticipant (brasilApi.R15). */
  private static PixParticipant participantOf(Item raw) {
    return new PixParticipant(
        raw.text("ispb"),
        raw.text("nome"),
        raw.text("nome_reduzido"),
        raw.text("modalidade_participacao"),
        raw.text("tipo_participacao"),
        raw.optText("inicio_operacao"));
  }

  /** Reads a DomainAvailability (brasilApi.R17). Only the three statuses the service gives. */
  private static DomainAvailability availabilityOf(String fn, Item raw) {
    String status = raw.text("status");
    if (!List.of("AVAILABLE", "REGISTERED", "UNAVAILABLE").contains(status)) {
      throw Http.mismatch(fn);
    }
    return new DomainAvailability(raw.text("fqdn"), "AVAILABLE".equals(status));
  }

  /** Reads a Rate (brasilApi.R18). */
  private static Rate rateOf(Item raw) {
    return new Rate(raw.text("nome"), raw.decimal("valor"));
  }

  /** Reads a CptecForecast (brasilApi.R20). */
  private static CptecForecast forecastOf(Item raw) {
    return new CptecForecast(
        raw.text("cidade"),
        raw.text("estado"),
        raw.text("atualizado_em"),
        raw.items("clima").stream().map(BrasilApi::dayOf).toList());
  }

  /** Reads a CptecDay (brasilApi.R20). */
  private static CptecDay dayOf(Item raw) {
    return new CptecDay(
        raw.text("data"), raw.text("condicao_desc"), raw.optLong("min"), raw.optLong("max"));
  }
}
