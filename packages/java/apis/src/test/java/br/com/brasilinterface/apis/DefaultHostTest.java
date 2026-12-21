package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;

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

  /** Runs {@code call} with {@code body} as the only reply, and checks the one URI it asked for. */
  private static void assertDefaultHost(String body, String uri, Supplier<?> call) {
    try (Canned canned = new Canned(body).install()) {
      assertNotNull(call.get());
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
        "[]",
        "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json"
            + "&dataInicial=01/01/2024&dataFinal=02/01/2024",
        () -> BcbSgs.getSeries(433, "2024-01-01", "2024-01-02"));
  }
}
