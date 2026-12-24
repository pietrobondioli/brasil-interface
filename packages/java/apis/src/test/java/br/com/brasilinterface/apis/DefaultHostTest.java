package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.net.Authenticator;
import java.net.CookieHandler;
import java.net.ProxySelector;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpHeaders;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandler;
import java.net.http.HttpResponse.BodySubscriber;
import java.net.http.HttpResponse.ResponseInfo;
import java.net.http.WebSocket;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Collection;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.Executor;
import java.util.concurrent.Flow;
import java.util.function.Supplier;
import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLParameters;
import javax.net.ssl.SSLSession;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.parallel.Isolated;

/**
 * The overloads without options use the default host. Each runs against a client that answers from
 * a canned body and records the URI it was asked for. Isolated: it replaces the shared client.
 */
@Isolated
class DefaultHostTest {
  private static final String STATES =
      "[{\"id\":12,\"sigla\":\"AC\",\"nome\":\"Acre\","
          + "\"regiao\":{\"id\":1,\"sigla\":\"N\",\"nome\":\"Norte\"}}]";
  private static final String REGIONS = "[{\"id\":1,\"sigla\":\"N\",\"nome\":\"Norte\"}]";
  private static final String MUNICIPALITIES =
      "[{\"id\":1400100,\"nome\":\"Boa Vista\","
          + "\"regiao-imediata\":{\"regiao-intermediaria\":{\"UF\":{\"sigla\":\"RR\"}}}}]";
  private static final String MUNICIPALITY =
      "{\"id\":1400100,\"nome\":\"Boa Vista\","
          + "\"regiao-imediata\":{\"regiao-intermediaria\":{\"UF\":{\"sigla\":\"RR\"}}}}";
  private static final String CNAE =
      "{\"id\":4929902,\"descricao\":\"Transporte\","
          + "\"classe\":{\"id\":49299},\"observacoes\":[\"nota\"]}";
  private static final String CNPJ =
      "{\"cnpj\":\"00344163000191\",\"razao_social\":\"BANCO\",\"nome_fantasia\":\"\","
          + "\"descricao_situacao_cadastral\":\"ATIVA\",\"data_inicio_atividade\":null,"
          + "\"municipio\":\"BRASILIA\",\"uf\":\"DF\",\"cep\":\"70000000\"}";
  private static final String DDD = "{\"state\":\"SP\",\"cities\":[\"SAO PAULO\"]}";
  private static final String NCM =
      "{\"codigo\":\"8471.30.12\",\"descricao\":\"Computadores\",\"data_inicio\":\"1996-01-01\","
          + "\"data_fim\":\"9999-12-31\"}";
  private static final String ISBN =
      "{\"isbn\":\"9788535902778\",\"title\":\"Titulo\",\"subtitle\":null,"
          + "\"authors\":[\"Autor\"],\"publisher\":null,\"year\":2010}";
  private static final String DOMAIN = "{\"fqdn\":\"exemplo.com.br\",\"status\":\"AVAILABLE\"}";
  private static final String FORECAST =
      "{\"cidade\":\"SAO PAULO\",\"estado\":\"SP\",\"atualizado_em\":\"2026-12-22\","
          + "\"clima\":[{\"data\":\"2026-12-22\",\"condicao_desc\":\"Sol\","
          + "\"min\":20,\"max\":30}]}";
  private static final String ADDRESS =
      "{\"cep\":\"01001-000\",\"uf\":\"SP\",\"localidade\":\"Sao Paulo\","
          + "\"bairro\":\"Se\",\"logradouro\":\"Praca da Se\"}";
  private static final String BANK =
      "[{\"ispb\":\"1\",\"name\":\"n\",\"code\":1,\"fullName\":\"f\"}]";
  private static final String ADDRESSES = "[" + ADDRESS + "]";
  private static final String HOLIDAY =
      "[{\"date\":\"2026-01-01\",\"name\":\"Confraternizacao\",\"type\":\"national\"}]";
  private static final String BRAND = "[{\"valor\":\"001\",\"nome\":\"Acura\"}]";
  private static final String PARTICIPANT =
      "[{\"ispb\":\"1\",\"nome\":\"n\",\"nome_reduzido\":\"r\","
          + "\"modalidade_participacao\":\"DIRETA\",\"tipo_participacao\":\"PSTI\","
          + "\"inicio_operacao\":null}]";
  private static final String RATE = "[{\"nome\":\"Selic\",\"valor\":14.75}]";
  private static final String READING = "[{\"data\":\"02/01/2024\",\"valor\":\"1.5\"}]";
  private static final String PTAX =
      "{\"value\":[{\"cotacaoCompra\":4.9931,\"cotacaoVenda\":4.9937,"
          + "\"dataHoraCotacao\":\"2024-03-15 15:16:04.201\","
          + "\"tipoBoletim\":\"Fechamento PTAX\"}]}";
  private static final String FOCUS =
      "{\"value\":[{\"Indicador\":\"IPCA\",\"IndicadorDetalhe\":null,\"Data\":\"2026-12-18\","
          + "\"DataReferencia\":\"2030\",\"Media\":13.50,\"Mediana\":13.0,"
          + "\"DesvioPadrao\":0.5804,\"Minimo\":3.0,\"Maximo\":6.78,"
          + "\"numeroRespondentes\":118,\"baseCalculo\":0}]}";

  /**
   * Answers every request with status 200 and the given body, and records each request URI. It is
   * the shared client until it is closed, which restores the one it replaced.
   */
  static final class Canned extends HttpClient {
    final List<URI> uris = new CopyOnWriteArrayList<>();
    private final String body;
    private final HttpClient saved;

    Canned(String body) {
      this.body = body;
      this.saved = Http.transport;
    }

    /** Makes this the shared client until it is closed. */
    Canned install() {
      Http.transport = this;
      return this;
    }

    @Override
    public void close() {
      Http.transport = saved;
    }

    @Override
    public <T> CompletableFuture<HttpResponse<T>> sendAsync(
        HttpRequest request, BodyHandler<T> handler) {
      uris.add(request.uri());
      ResponseInfo info = new Info();
      BodySubscriber<T> subscriber = handler.apply(info);
      subscriber.onSubscribe(
          new Flow.Subscription() {
            @Override
            public void request(long n) {
              // The whole body is delivered in the one onNext call below.
            }

            @Override
            public void cancel() {
              // Nothing is pending to cancel.
            }
          });
      subscriber.onNext(List.of(ByteBuffer.wrap(body.getBytes(StandardCharsets.UTF_8))));
      subscriber.onComplete();
      return subscriber.getBody().toCompletableFuture().thenApply(b -> new Answer<>(request, b));
    }

    @Override
    public <T> CompletableFuture<HttpResponse<T>> sendAsync(
        HttpRequest request, BodyHandler<T> handler, HttpResponse.PushPromiseHandler<T> push) {
      return sendAsync(request, handler);
    }

    @Override
    public <T> HttpResponse<T> send(HttpRequest request, BodyHandler<T> handler) {
      throw new UnsupportedOperationException("the client only sends asynchronously");
    }

    @Override
    public Optional<CookieHandler> cookieHandler() {
      return Optional.empty();
    }

    @Override
    public Optional<Duration> connectTimeout() {
      return Optional.empty();
    }

    @Override
    public HttpClient.Redirect followRedirects() {
      return HttpClient.Redirect.NEVER;
    }

    @Override
    public Optional<ProxySelector> proxy() {
      return Optional.empty();
    }

    @Override
    public SSLContext sslContext() {
      throw new UnsupportedOperationException();
    }

    @Override
    public SSLParameters sslParameters() {
      throw new UnsupportedOperationException();
    }

    @Override
    public Optional<Authenticator> authenticator() {
      return Optional.empty();
    }

    @Override
    public HttpClient.Version version() {
      return HttpClient.Version.HTTP_1_1;
    }

    @Override
    public Optional<Executor> executor() {
      return Optional.empty();
    }

    @Override
    public WebSocket.Builder newWebSocketBuilder() {
      throw new UnsupportedOperationException();
    }

    /** The reply of a canned request. */
    record Info() implements ResponseInfo {
      @Override
      public int statusCode() {
        return 200;
      }

      @Override
      public HttpHeaders headers() {
        return HttpHeaders.of(Map.of(), (a, b) -> true);
      }

      @Override
      public HttpClient.Version version() {
        return HttpClient.Version.HTTP_1_1;
      }
    }

    /** A canned reply, typed as the body handler asked. */
    record Answer<T>(HttpRequest request, T body) implements HttpResponse<T> {
      @Override
      public int statusCode() {
        return 200;
      }

      @Override
      public HttpHeaders headers() {
        return HttpHeaders.of(Map.of(), (a, b) -> true);
      }

      @Override
      public Optional<HttpResponse<T>> previousResponse() {
        return Optional.empty();
      }

      @Override
      public URI uri() {
        return request.uri();
      }

      @Override
      public HttpClient.Version version() {
        return HttpClient.Version.HTTP_1_1;
      }

      @Override
      public Optional<SSLSession> sslSession() {
        return Optional.empty();
      }
    }
  }

  /**
   * Runs {@code call} with {@code body} as the only reply, checks the result has content (a
   * present value or a non-empty list), and checks the one URI it asked for.
   */
  private static void assertDefaultHost(String body, String uri, Supplier<?> call) {
    try (Canned canned = new Canned(body).install()) {
      Object result = call.get();
      assertNotNull(result);
      if (result instanceof Optional<?> found) {
        assertTrue(found.isPresent());
      } else if (result instanceof Collection<?> items) {
        assertFalse(items.isEmpty());
      }
      assertEquals(List.of(URI.create(uri)), canned.uris);
    }
  }

  @Test
  void theIbgeListsUseTheIbgeHost() {
    String ibge = "https://servicodados.ibge.gov.br";
    assertDefaultHost(STATES, ibge + "/api/v1/localidades/estados", Ibge::listStates);
    assertDefaultHost(REGIONS, ibge + "/api/v1/localidades/regioes", Ibge::listRegions);
    assertDefaultHost(
        MUNICIPALITIES,
        ibge + "/api/v1/localidades/estados/RR/municipios",
        () -> Ibge.listMunicipalities("RR"));
    assertDefaultHost(
        MUNICIPALITY,
        ibge + "/api/v1/localidades/municipios/1400100",
        () -> Ibge.getMunicipality("1400100"));
    assertDefaultHost(
        CNAE, ibge + "/api/v2/cnae/subclasses/4929902", () -> Ibge.getCnae("4929902"));
  }

  @Test
  void theBcbSeriesUsesTheBcbHost() {
    assertDefaultHost(
        READING,
        "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json"
            + "&dataInicial=01/01/2024&dataFinal=02/01/2024",
        () -> BcbSgs.getSeries(433, "2024-01-01", "2024-01-02"));
    assertDefaultHost(
        READING,
        "https://api.bcb.gov.br/dados/serie/bcdata.sgs.11/dados?formato=json"
            + "&dataInicial=02/01/2024&dataFinal=02/01/2024",
        () -> BcbSgs.selic("2024-01-02", "2024-01-02"));
    assertDefaultHost(
        READING,
        "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json"
            + "&dataInicial=02/01/2024&dataFinal=02/01/2024",
        () -> BcbSgs.ipca("2024-01-02", "2024-01-02"));
    assertDefaultHost(
        READING,
        "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json"
            + "&dataInicial=02/01/2024&dataFinal=02/01/2024",
        () -> BcbSgs.cdi("2024-01-02", "2024-01-02"));
  }

  @Test
  void theBcbPtaxAndFocusUseTheirHosts() {
    assertDefaultHost(
        PTAX,
        "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
            + "CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)"
            + "?@moeda='USD'&@dataCotacao='03-15-2024'&$format=json",
        () -> BcbPtax.getRate("USD", "2024-03-15"));
    assertDefaultHost(
        FOCUS,
        "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/"
            + "ExpectativasMercadoAnuais?$filter=Indicador%20eq%20%27IPCA%27"
            + "&$orderby=Data%20desc,DataReferencia%20desc&$format=json",
        () -> BcbFocus.getExpectations("IPCA"));
  }

  @Test
  void theBrasilApiRoutesUseTheBrasilApiHost() {
    String host = "https://brasilapi.com.br";
    assertDefaultHost(
        CNPJ, host + "/api/cnpj/v1/00344163000191", () -> BrasilApi.cnpj("00344163000191"));
    assertDefaultHost(BANK, host + "/api/banks/v1", BrasilApi::banks);
    assertDefaultHost(DDD, host + "/api/ddd/v1/11", () -> BrasilApi.ddd("11"));
    assertDefaultHost(HOLIDAY, host + "/api/feriados/v1/2026", () -> BrasilApi.holidays(2026));
    assertDefaultHost(BRAND, host + "/api/fipe/marcas/v1", BrasilApi::fipe);
    assertDefaultHost(
        ISBN, host + "/api/isbn/v1/9788535902778", () -> BrasilApi.isbn("9788535902778"));
    assertDefaultHost(NCM, host + "/api/ncm/v1/84713012", () -> BrasilApi.ncm("84713012"));
    assertDefaultHost(PARTICIPANT, host + "/api/pix/v1/participants", BrasilApi::pixParticipants);
    assertDefaultHost(
        DOMAIN,
        host + "/api/registrobr/v1/exemplo.com.br",
        () -> BrasilApi.registroBrAvailability("exemplo.com.br"));
    assertDefaultHost(RATE, host + "/api/taxas/v1", BrasilApi::rates);
    assertDefaultHost(
        FORECAST, host + "/api/cptec/v1/clima/previsao/244", () -> BrasilApi.cptec(244));
  }

  @Test
  void theCepLookupsUseTheProviderHosts() {
    assertDefaultHost(
        ADDRESS, "https://viacep.com.br/ws/01001000/json/", () -> Cep.getAddressInfo("01001000"));
    assertDefaultHost(
        ADDRESSES,
        "https://viacep.com.br/ws/SP/Sao%20Paulo/Paulista/json/",
        () -> Cep.getInfoByAddress("SP", "Sao Paulo", "Paulista"));
    assertDefaultHost(
        ADDRESS,
        "https://viacep.com.br/ws/01001000/json/",
        () -> Cep.getAddressInfo("01001000", ClientOptions.builder().build()));
  }

  @Test
  void brasilApiReplyOutsideItsShapeIsUpstream() {
    assertDefaultHost(
        "[{\"nome\":\"a\",\"valor\":0}]",
        "https://brasilapi.com.br/api/taxas/v1",
        BrasilApi::rates);
    assertUpstream("[{\"nome\":\"a\",\"valor\":\"13.75\"}]", BrasilApi::rates);
    assertUpstream("[{\"nome\":\"a\",\"valor\":1e-7}]", BrasilApi::rates);
    assertUpstream("[{\"nome\":\"a\",\"valor\":1e21}]", BrasilApi::rates);
    assertUpstream("[{\"nome\":\"a\",\"valor\":{\"x\":1,\"y\":2}}]", BrasilApi::rates);
    assertUpstream("[{\"nome\":\"a\",\"valor\":{\"\\u0001\":1}}]", BrasilApi::rates);
    assertUpstream(
        FORECAST.replace("\"clima\":[", "\"clima\":\"x\",\"x\":["), () -> BrasilApi.cptec(244));
    assertUpstream(BANK.replace("\"code\":1", "\"code\":\"1\""), BrasilApi::banks);
    assertUpstream(BANK.replace("\"code\":1", "\"code\":1.5"), BrasilApi::banks);
    assertUpstream(BANK.replace("\"code\":1", "\"code\":1e16"), BrasilApi::banks);
    assertUpstream(
        CNPJ.replace("\"data_inicio_atividade\":null,", ""),
        () -> BrasilApi.cnpj("00344163000191"));
  }

  /** Answers with the body, and checks the call gives {@code upstream}. */
  private static void assertUpstream(String body, Supplier<?> call) {
    try (Canned canned = new Canned(body).install()) {
      BrasilInterfaceApiException error =
          assertThrows(BrasilInterfaceApiException.class, call::get);
      assertEquals(ApiErrorKind.UPSTREAM, error.getKind());
      assertEquals(1, canned.uris.size());
    }
  }
}
