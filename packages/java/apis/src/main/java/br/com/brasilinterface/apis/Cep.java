package br.com.brasilinterface.apis;

import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * The CEP lookups of ViaCEP and BrasilAPI, and the ViaCEP address search (spec domain {@code cep}).
 */
public final class Cep {
  private static final String VIA_CEP = "https://viacep.com.br";
  private static final String BRASIL_API = "https://brasilapi.com.br";
  private static final Pattern SEPARATORS = Pattern.compile("[.\\- ]");
  private static final Pattern EIGHT_DIGITS = Pattern.compile("[0-9]{8}");
  private static final Pattern SYMBOL = Pattern.compile("[^A-Za-z0-9]");
  private static final Pattern LETTER = Pattern.compile("[A-Za-z]");
  // The shortest city or street that a search takes (cep.R13).
  private static final int MIN_SEARCH = 3;

  private Cep() {}

  /** A Brazilian address. Only the fields both providers give (cep.R24, DEC-159). */
  public record CepAddress(
      String cep, String uf, String city, String neighborhood, String street) {}

  /** The address of one CEP from ViaCEP, or empty when ViaCEP does not have it (cep.R11, R26). */
  public static Optional<CepAddress> getAddressInfo(@Nullable String value) {
    return getAddressInfo(value, GetAddressInfoOptions.builder().build());
  }

  /** As {@link #getAddressInfo(String)}, with the client options of ViaCEP. */
  public static Optional<CepAddress> getAddressInfo(@Nullable String value, ClientOptions options) {
    return getAddressInfo(value, GetAddressInfoOptions.builder().clientOptions(options).build());
  }

  /** As {@link #getAddressInfo(String)}, with the provider and the client options. */
  public static Optional<CepAddress> getAddressInfo(
      @Nullable String value, @Nullable GetAddressInfoOptions options) {
    String fn = "cep.getAddressInfo";
    Provider provider = options == null ? Provider.VIA_CEP : options.provider();
    boolean brasilApi = provider == Provider.BRASIL_API;
    Http.Client client =
        Http.clientOf(
            fn, brasilApi ? BRASIL_API : VIA_CEP, options == null ? null : options.clientOptions());
    String key = cepOf(fn, value);
    if (brasilApi) {
      return Http.getJsonOr404(client, "/api/cep/v2/" + key, null)
          .map(body -> brasilApiOf(fn, new Item(fn, body)));
    }
    Object body = Http.getJson(client, "/ws/" + key + "/json/");
    return isNotFound(body) ? Optional.empty() : Optional.of(viaCepOf(fn, new Item(fn, body)));
  }

  /** The addresses of a UF, city and street search on ViaCEP: at most 50, in the reply's order. */
  public static List<CepAddress> getInfoByAddress(
      @Nullable String uf, @Nullable String city, @Nullable String street) {
    return getInfoByAddress(uf, city, street, ClientOptions.builder().build());
  }

  /** As {@link #getInfoByAddress(String, String, String)}, with the client options. */
  public static List<CepAddress> getInfoByAddress(
      @Nullable String uf, @Nullable String city, @Nullable String street, ClientOptions options) {
    String fn = "cep.getInfoByAddress";
    Http.Client client = Http.clientOf(fn, VIA_CEP, options);
    String state = Text.ufOf(fn, uf);
    String town = termOf(fn, "city", city);
    String road = termOf(fn, "street", street);
    Object body =
        Http.getJson(client, "/ws/" + state + "/" + segment(town) + "/" + segment(road) + "/json/");
    return Item.listOf(fn, body, raw -> viaCepOf(fn, raw));
  }

  /**
   * The CEP once trimmed and without its separators, or {@code invalid_input} naming the rule it
   * breaks: R1 over the cap (DEC-335), then R2 for a symbol, R3 for a letter, R1 for the length.
   */
  private static String cepOf(String fn, @Nullable String value) {
    if (!Text.withinCap(value)) {
      throw Http.invalidInput(fn, "cep", "cep.R1", fn + ": cep is over 256 code points");
    }
    if (value == null || !Text.wellFormed(value)) {
      throw Http.invalidInput(fn, "cep", "C-NORM-1", fn + ": cep is not valid text");
    }
    String key = SEPARATORS.matcher(Text.trimmed(value)).replaceAll("");
    if (!EIGHT_DIGITS.matcher(key).matches()) {
      String rule = SYMBOL.matcher(key).find() ? "cep.R2" : cepLetterRule(key);
      throw Http.invalidInput(fn, "cep", rule, fn + ": cep is not 8 digits");
    }
    return key;
  }

  private static String cepLetterRule(String key) {
    return LETTER.matcher(key).find() ? "cep.R3" : "cep.R1";
  }

  /** A search term once trimmed, or {@code invalid_input} under three characters (cep.R13). */
  private static String termOf(String fn, String field, @Nullable String value) {
    if (!Text.withinCap(value)) {
      throw Http.invalidInput(fn, field, "cep.R13", fn + ": " + field + " is over 256 code points");
    }
    if (value == null || !Text.wellFormed(value)) {
      throw Http.invalidInput(fn, field, "C-NORM-1", fn + ": " + field + " is not valid text");
    }
    String term = Text.trimmed(value);
    if (term.codePointCount(0, term.length()) < MIN_SEARCH) {
      throw Http.invalidInput(
          fn, field, "cep.R13", fn + ": " + field + " has fewer than 3 characters");
    }
    return term;
  }

  /** A path segment: UTF-8, percent-encoded, with %20 for a space (cep.R28). */
  private static String segment(String text) {
    return URLEncoder.encode(text, StandardCharsets.UTF_8).replace("+", "%20");
  }

  /** Eight digits from a provider reply, or {@code upstream} (cep.R25). */
  private static String digitsOf(String fn, String value) {
    if (!EIGHT_DIGITS.matcher(value).matches()) {
      throw Http.mismatch(fn);
    }
    return value;
  }

  /** Reads the ViaCEP fields, with {@code cep} hyphen-free (cep.R25). */
  private static CepAddress viaCepOf(String fn, Item raw) {
    return new CepAddress(
        digitsOf(fn, raw.text("cep").replaceFirst("-", "")),
        raw.text("uf"),
        raw.text("localidade"),
        raw.text("bairro"),
        raw.text("logradouro"));
  }

  /** Reads the BrasilAPI fields (cep.R25). */
  private static CepAddress brasilApiOf(String fn, Item raw) {
    return new CepAddress(
        digitsOf(fn, raw.text("cep")),
        raw.text("state"),
        raw.text("city"),
        raw.text("neighborhood"),
        raw.text("street"));
  }

  /** Whether ViaCEP answered 200 with {@code erro} set: it does not have the CEP (cep.R26). */
  private static boolean isNotFound(Object body) {
    return body instanceof Map<?, ?> map
        && (Boolean.TRUE.equals(map.get("erro")) || "true".equals(map.get("erro")));
  }
}
