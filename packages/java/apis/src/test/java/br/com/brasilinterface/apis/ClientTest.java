package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.function.BiFunction;
import java.util.function.Function;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.function.Executable;

/**
 * Argument checks, options and the domain readers, with no network: each bad input fails before a
 * request.
 */
class ClientTest {
  private static final String FN = "t.fn";

  private static void assertInvalid(Executable call) {
    assertEquals(
        ApiErrorKind.INVALID_ARGUMENT,
        assertThrows(BrasilInterfaceApiException.class, call).getKind());
  }

  private static void assertUpstream(Executable call) {
    assertEquals(
        ApiErrorKind.UPSTREAM, assertThrows(BrasilInterfaceApiException.class, call).getKind());
  }

  private static Http.Client clientWith(String baseUrl, Duration timeout) {
    return Http.clientOf(
        FN,
        "https://default.example",
        ClientOptions.builder().baseUrl(baseUrl).timeout(timeout).build());
  }

  @Test
  void theDefaultOptionsAreTheSpecDefaults() {
    ClientOptions defaults = ClientOptions.builder().build();
    assertEquals(Duration.ofSeconds(10), defaults.timeout());
    assertEquals("brasil-interface/0.1.0", defaults.userAgent());
    assertTrue(defaults.baseUrl().isEmpty());
    assertEquals("ua", ClientOptions.builder().userAgent("ua").build().userAgent());
  }

  @Test
  void nullMeansTheDefaultOfAnOption() {
    ClientOptions.Builder builder =
        ClientOptions.builder().baseUrl("http://h").timeout(Duration.ZERO).userAgent("x");
    BiFunction<ClientOptions.Builder, String, ClientOptions.Builder> baseUrl =
        ClientOptions.Builder::baseUrl;
    BiFunction<ClientOptions.Builder, Duration, ClientOptions.Builder> timeout =
        ClientOptions.Builder::timeout;
    BiFunction<ClientOptions.Builder, String, ClientOptions.Builder> userAgent =
        ClientOptions.Builder::userAgent;
    ClientOptions options =
        userAgent.apply(timeout.apply(baseUrl.apply(builder, null), null), null).build();
    assertEquals(
        Http.clientOf(FN, "https://default.example", ClientOptions.builder().build()),
        Http.clientOf(FN, "https://default.example", options));
  }

  @Test
  void finalSlashOfTheBaseUrlIsDropped() {
    assertEquals("https://host", clientWith("https://host/", Duration.ofSeconds(1)).baseUrl());
    assertEquals("https://host", clientWith("https://host", Duration.ofSeconds(1)).baseUrl());
    assertEquals(
        "https://default.example",
        Http.clientOf(FN, "https://default.example/", ClientOptions.builder().build()).baseUrl());
  }

  @Test
  void baseUrlThatIsNotAbsoluteHttpIsInvalidArgument() {
    String[] bad = {
      "",
      "/relative",
      "ftp://host",
      "https://",
      "https:host",
      "https:///host",
      "http://",
      "not a url",
      "https://ho st",
      "https://host/ ",
      "https://host:0",
      "https://host:65536",
      "https://host:",
      "https://h" + (char) 0xe9 + "st",
      "https://host?",
      "https://host#",
      "https://host/?a=1",
      "https://host/#x",
      "http://[abc]:80",
      "http://[::1]x:80"
    };
    for (String baseUrl : bad) {
      assertInvalid(() -> clientWith(baseUrl, Duration.ofSeconds(1)));
    }
  }

  @Test
  void loneSurrogateIsInvalidArgument() {
    String half = String.valueOf((char) 0xd800);
    assertInvalid(() -> clientWith("http://h" + half, Duration.ofSeconds(1)));
    assertInvalid(
        () ->
            Http.clientOf(
                FN, "https://default.example", ClientOptions.builder().userAgent(half).build()));
    assertInvalid(() -> Ibge.listMunicipalities(half));
    // A code is an identifier: a lone surrogate is invalid_input (DEC-342).
    assertEquals(
        ApiErrorKind.INVALID_INPUT,
        assertThrows(BrasilInterfaceApiException.class, () -> Ibge.getMunicipality(half))
            .getKind());
    assertEquals(
        ApiErrorKind.INVALID_INPUT,
        assertThrows(BrasilInterfaceApiException.class, () -> Ibge.getCnae(half)).getKind());
    assertEquals(
        ApiErrorKind.INVALID_INPUT,
        assertThrows(
                BrasilInterfaceApiException.class, () -> BcbSgs.getSeries(433, half, "2024-01-01"))
            .getKind());
  }

  @Test
  void ipv6LiteralsAreAcceptedAndAnUnderscoreHostIsRefused() {
    assertEquals(
        "http://[::1]:8080", clientWith("http://[::1]:8080", Duration.ofSeconds(1)).baseUrl());
    assertEquals("http://[::1]:8080/a", Http.wire("http://[::1]:8080/a"));
    BrasilInterfaceApiException error =
        assertThrows(
            BrasilInterfaceApiException.class,
            () -> clientWith("http://my_host.example:8080", Duration.ofSeconds(1)));
    assertEquals(ApiErrorKind.INVALID_ARGUMENT, error.getKind());
  }

  @Test
  void schemeIsAsciiLettersInAnyCaseAndNoUnicodeFolding() {
    assertEquals("HTTPS://host", clientWith("HTTPS://host", Duration.ofSeconds(1)).baseUrl());
    assertEquals("Http://host", clientWith("Http://host", Duration.ofSeconds(1)).baseUrl());
    // U+017F folds to s and U+212A (Kelvin sign) to k under Unicode case folding: refused.
    assertInvalid(
        () -> clientWith("htt" + Character.toString(0x017F) + "://host", Duration.ofSeconds(1)));
    assertInvalid(
        () -> clientWith("https" + Character.toString(0x017F) + "://host", Duration.ofSeconds(1)));
    assertInvalid(
        () ->
            clientWith(
                "https://" + Character.toString(0x212A) + ".example", Duration.ofSeconds(1)));
  }

  @Test
  void refusedUrlCharsAndBadPercentsAreEncodedForTheTarget() {
    assertEquals("https://ho%7Cst/a%7Bb", Http.wire("https://ho|st/a{b"));
    assertEquals("https://host/a%25zz", Http.wire("https://host/a%zz"));
    assertEquals("https://host/%5B%5D%22", Http.wire("https://host/[]\""));
  }

  @Test
  void nullIdentifierIsInvalidInputBeforeAnyRequest() {
    assertEquals(
        ApiErrorKind.INVALID_INPUT,
        assertThrows(BrasilInterfaceApiException.class, () -> Ibge.getMunicipality(null))
            .getKind());
    assertEquals(
        ApiErrorKind.INVALID_INPUT,
        assertThrows(BrasilInterfaceApiException.class, () -> Ibge.getCnae(null)).getKind());
    assertEquals(
        ApiErrorKind.INVALID_INPUT,
        assertThrows(BrasilInterfaceApiException.class, () -> Cep.getAddressInfo(null)).getKind());
    assertEquals(
        "C-NORM-1",
        assertThrows(BrasilInterfaceApiException.class, () -> Cep.getAddressInfo(null)).getRule());
    assertEquals(
        "C-NORM-1",
        assertThrows(BrasilInterfaceApiException.class, () -> Cep.getAddressInfo("\uD800"))
            .getRule());
  }

  @Test
  void invalidArgumentNamesItsOptionAndItsRule() {
    BrasilInterfaceApiException error =
        assertThrows(
            BrasilInterfaceApiException.class,
            () -> clientWith("http://h?", Duration.ofSeconds(1)));
    assertEquals(Optional.of("baseUrl"), error.getField());
    assertEquals("C-NET-2", error.getRule());
    assertEquals(
        Optional.of("timeout"),
        assertThrows(
                BrasilInterfaceApiException.class, () -> clientWith("https://host", Duration.ZERO))
            .getField());
    BrasilInterfaceApiException code =
        assertThrows(BrasilInterfaceApiException.class, () -> Text.codeOf(FN, "x"));
    assertEquals(Optional.of("code"), code.getField());
    assertEquals("ibge.R2", code.getRule());
  }

  @Test
  void timeoutOfZeroOrLessIsInvalidArgument() {
    assertInvalid(() -> clientWith("https://host", Duration.ZERO));
    assertInvalid(() -> clientWith("https://host", Duration.ofSeconds(-1)));
    assertEquals(Duration.ofNanos(1), clientWith("https://host", Duration.ofNanos(1)).timeout());
  }

  @Test
  void userAgentMustBePrintableAndNotBlank() {
    String[] bad = {"", "   ", "a\rb", "a\nb", "a\tb", "caf" + (char) 0xe9, "a" + (char) 0x7f};
    for (String agent : bad) {
      assertInvalid(
          () ->
              Http.clientOf(FN, "https://host", ClientOptions.builder().userAgent(agent).build()));
    }
    assertEquals(
        " a b~",
        Http.clientOf(FN, "https://host", ClientOptions.builder().userAgent(" a b~").build())
            .userAgent());
  }

  @Test
  void textTrimsTheSpecSpacesAndChecksTheCodes() {
    // A null reaches trimmed through a variable, as the other null tests do.
    Function<String, String> trimmed = Text::trimmed;
    assertEquals("", trimmed.apply(null));
    assertEquals("x", Text.trimmed("\u00a0\u3000x\t"));
    assertEquals("RR", Text.ufOf(FN, " rr "));
    assertInvalid(() -> Text.ufOf(FN, "XX"));
    assertInvalid(() -> Text.ufOf(FN, "R" + (char) 0x17f));
    assertEquals("1400100", Text.codeOf(FN, " 1400100 "));
    assertInvalid(() -> Text.codeOf(FN, "140010"));
  }

  @Test
  void anItemReadsItsFieldsAndRejectsOtherShapes() {
    Item item = new Item(FN, Map.of("id", 5.0, "nome", "Acre", "tags", List.of("a", "b")));
    assertEquals("5", item.id());
    assertEquals("Acre", item.text("nome"));
    assertEquals(List.of("a", "b"), item.texts("tags"));
    assertUpstream(() -> new Item(FN, "text"));
    assertUpstream(() -> item.text("missing"));
    assertUpstream(() -> item.texts("nome"));
    assertUpstream(() -> new Item(FN, Map.of("tags", List.of(1.0))).texts("tags"));
    assertUpstream(() -> new Item(FN, Map.of("id", 5.5)).id());
    assertUpstream(() -> new Item(FN, Map.of("id", 1e300)).id());
    assertEquals("ab", new Item(FN, Map.of("id", "ab")).id());
    assertUpstream(() -> new Item(FN, Map.of()).id());
  }

  @Test
  void bcbSgsChecksItsArgumentsBeforeAnyRequest() {
    assertInvalid(() -> BcbSgs.getSeries(0, "2024-01-01", "2024-01-02"));
    assertInvalid(() -> BcbSgs.getSeries(1L << 53, "2024-01-01", "2024-01-02"));
    assertEquals(
        ApiErrorKind.INVALID_INPUT,
        assertThrows(
                BrasilInterfaceApiException.class,
                () -> BcbSgs.getSeries(433, "2024-02-30", "2024-03-01"))
            .getKind());
    Function<String, Object> from = start -> BcbSgs.getSeries(433, start, "2024-03-01");
    assertEquals(
        ApiErrorKind.INVALID_INPUT,
        assertThrows(BrasilInterfaceApiException.class, () -> from.apply(null)).getKind());
    assertEquals(
        ApiErrorKind.INVALID_INPUT,
        assertThrows(
                BrasilInterfaceApiException.class,
                () -> BcbSgs.getSeries(433, "2024-1-01", "2024-03-01"))
            .getKind());
    assertEquals(
        ApiErrorKind.INVALID_INPUT,
        assertThrows(
                BrasilInterfaceApiException.class,
                () -> BcbSgs.getSeries(433, "0000-01-01", "2024-03-01"))
            .getKind());
    assertInvalid(() -> BcbSgs.getSeries(433, "2024-03-31", "2024-01-01"));
    assertInvalid(
        () ->
            BcbSgs.getSeries(
                433,
                "2024-01-01",
                "2024-03-01",
                ClientOptions.builder().timeout(Duration.ZERO).build()));
  }

  @Test
  void ibgeChecksItsArgumentsBeforeAnyRequest() {
    assertInvalid(() -> Ibge.listMunicipalities("XX"));
    assertInvalid(
        () -> Ibge.listMunicipalities("RR", ClientOptions.builder().baseUrl("ftp://x").build()));
    assertInvalid(() -> Ibge.getMunicipality("abc"));
    assertInvalid(
        () ->
            Ibge.getMunicipality(
                "1400100", ClientOptions.builder().timeout(Duration.ZERO).build()));
    assertInvalid(() -> Ibge.getCnae("492990"));
    assertInvalid(
        () -> Ibge.getCnae("4929902", ClientOptions.builder().baseUrl("https://").build()));
  }

  /**
   * The overloads with no options use the default host, which only the caller can reach: with
   * arguments that fail first, their one line runs with no request.
   */
  @Test
  void theDefaultOptionOverloadsDelegate() {
    assertInvalid(() -> BcbSgs.getSeries(0, "2024-01-01", "2024-01-02"));
    assertInvalid(() -> Ibge.getMunicipality("abc"));
    assertInvalid(() -> Ibge.getCnae("abc"));
    assertInvalid(() -> Ibge.listMunicipalities("XX"));
  }

  @Test
  void capCountsCodePointsBeforeTrimAndNullIsNotOver() {
    String ideographicSpace = String.valueOf((char) 0x3000);
    assertTrue(Text.withinCap(null));
    assertTrue(Text.withinCap(ideographicSpace.repeat(256)));
    assertFalse(Text.withinCap(ideographicSpace.repeat(257)));
    // 256 emoji: 256 code points, but 512 UTF-16 units, so a unit count would refuse it.
    String emoji = new String(Character.toChars(0x1F600));
    assertTrue(Text.withinCap(emoji.repeat(256)));
  }

  @Test
  void loneSurrogateInCityOrStreetIsInvalidInputBeforeAnyRequest() {
    assertEquals(
        ApiErrorKind.INVALID_INPUT,
        assertThrows(
                BrasilInterfaceApiException.class,
                () -> Cep.getInfoByAddress("SP", "S" + (char) 0xd800 + "ao", "Paulista"))
            .getKind());
    assertEquals(
        ApiErrorKind.INVALID_INPUT,
        assertThrows(
                BrasilInterfaceApiException.class,
                () -> Cep.getInfoByAddress("SP", "Sao", (char) 0xdc00 + "Paulista"))
            .getKind());
  }

  @Test
  void missingCityIsInvalidInputBeforeAnyRequest() {
    BrasilInterfaceApiException error =
        assertThrows(
            BrasilInterfaceApiException.class, () -> Cep.getInfoByAddress("SP", null, "Paulista"));
    assertEquals(ApiErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("C-NORM-1", error.getRule());
  }

  @Test
  void nullOptionsMeanTheDefaults() {
    assertEquals(
        ApiErrorKind.INVALID_INPUT,
        assertThrows(
                BrasilInterfaceApiException.class,
                () -> Cep.getAddressInfo("abc", (GetAddressInfoOptions) null))
            .getKind());
    assertEquals(
        Http.clientOf(FN, "https://default.example", ClientOptions.builder().build()),
        Http.clientOf(FN, "https://default.example", null));
  }
}
