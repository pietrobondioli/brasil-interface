package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.time.Duration;
import java.util.List;
import org.junit.jupiter.api.Test;

/** Series reads against a loopback server: the windows, the readings, and each reply shape. */
class BcbSgsTest {
  private static final String PREFIX = "GET /dados/serie/bcdata.sgs.433/dados?formato=json&";

  private static ClientOptions at(LocalServer server) {
    return ClientOptions.builder().baseUrl(server.url()).timeout(Duration.ofSeconds(2)).build();
  }

  @Test
  void leapDayStartSplitsAtTheDayBeforeMarchOfTheTenthYear() throws Exception {
    String empty = "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n[]";
    try (LocalServer server = new LocalServer(LocalServer.reply(empty), LocalServer.reply(empty))) {
      assertEquals(List.of(), BcbSgs.getSeries(433, "2012-02-29", "2030-01-01", at(server)));
      assertEquals(
          List.of(
              PREFIX + "dataInicial=29/02/2012&dataFinal=28/02/2022 HTTP/1.1",
              PREFIX + "dataInicial=01/03/2022&dataFinal=01/01/2030 HTTP/1.1"),
          server.requestLines());
    }
  }

  @Test
  void februaryStartNotLeapDayEndsTenYearsOnLessOneDay() throws Exception {
    String empty = "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n[]";
    try (LocalServer server = new LocalServer(LocalServer.reply(empty), LocalServer.reply(empty))) {
      BcbSgs.getSeries(433, "2012-02-01", "2030-01-01", at(server));
      assertEquals(
          List.of(
              PREFIX + "dataInicial=01/02/2012&dataFinal=31/01/2022 HTTP/1.1",
              PREFIX + "dataInicial=01/02/2022&dataFinal=01/01/2030 HTTP/1.1"),
          server.requestLines());
    }
  }

  @Test
  void theReadingsAreSortedByDateAndKeepTheirValueText() throws Exception {
    String body =
        "[{\"data\":\"02/01/2024\",\"valor\":\"1.5\"},"
            + "{\"data\":\"01/01/2024\",\"valor\":\"-0.25\"}]";
    String raw = "HTTP/1.1 200 OK\r\nContent-Length: " + body.length() + "\r\n\r\n" + body;
    try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
      assertEquals(
          List.of(
              new BcbSgs.SeriesPoint("2024-01-01", "-0.25"),
              new BcbSgs.SeriesPoint("2024-01-02", "1.5")),
          BcbSgs.getSeries(433, "2024-01-01", "2024-01-02", at(server)));
    }
  }

  @Test
  void a404WithAnErroObjectIsNoReadingsAndAnyOther404IsNotFound() throws Exception {
    String erro = "{\"erro\":{\"detail\":\"Value(s) not found\"}}";
    String noValues =
        "HTTP/1.1 404 Not Found\r\nContent-Length: " + erro.length() + "\r\n\r\n" + erro;
    String text = "A serie nao existe!";
    String missing =
        "HTTP/1.1 404 Not Found\r\nContent-Length: " + text.length() + "\r\n\r\n" + text;
    try (LocalServer server = new LocalServer(LocalServer.reply(noValues))) {
      assertEquals(List.of(), BcbSgs.getSeries(433, "2024-01-01", "2024-01-02", at(server)));
    }
    try (LocalServer server = new LocalServer(LocalServer.reply(missing))) {
      BrasilInterfaceApiException error =
          assertThrows(
              BrasilInterfaceApiException.class,
              () -> BcbSgs.getSeries(9, "2024-01-01", "2024-01-02", at(server)));
      assertEquals(ApiErrorKind.NOT_FOUND, error.getKind());
    }
  }

  @Test
  void selicReadsSeries11AndItsErrorsNameSelic() throws Exception {
    String body = "[{\"data\":\"02/01/2024\",\"valor\":\"0.043739\"}]";
    String raw = "HTTP/1.1 200 OK\r\nContent-Length: " + body.length() + "\r\n\r\n" + body;
    try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
      assertEquals(
          List.of(new BcbSgs.SeriesPoint("2024-01-02", "0.043739")),
          BcbSgs.selic("2024-01-02", "2024-01-02", at(server)));
      assertEquals(
          List.of(
              "GET /dados/serie/bcdata.sgs.11/dados?formato=json&dataInicial=02/01/2024"
                  + "&dataFinal=02/01/2024 HTTP/1.1"),
          server.requestLines());
    }
    BrasilInterfaceApiException order =
        assertThrows(
            BrasilInterfaceApiException.class, () -> BcbSgs.selic("2024-01-05", "2024-01-02"));
    assertEquals("bcbSgs.selic", order.getFunction());
    assertEquals(ApiErrorKind.INVALID_ARGUMENT, order.getKind());
    BrasilInterfaceApiException day =
        assertThrows(
            BrasilInterfaceApiException.class, () -> BcbSgs.selic("2024-02-30", "2024-03-31"));
    assertEquals("bcbSgs.selic", day.getFunction());
    assertEquals(ApiErrorKind.INVALID_INPUT, day.getKind());
  }

  @Test
  void ipcaReadsSeries433AndCdiReadsSeries12AndTheirErrorsNameThem() throws Exception {
    String ipca =
        "[{\"data\":\"01/01/2024\",\"valor\":\"0.42\"},"
            + "{\"data\":\"01/02/2024\",\"valor\":\"0.83\"}]";
    String raw = "HTTP/1.1 200 OK\r\nContent-Length: " + ipca.length() + "\r\n\r\n" + ipca;
    try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
      assertEquals(
          List.of(
              new BcbSgs.SeriesPoint("2024-01-01", "0.42"),
              new BcbSgs.SeriesPoint("2024-02-01", "0.83")),
          BcbSgs.ipca("2024-01-01", "2024-02-29", at(server)));
      assertEquals(
          List.of(
              "GET /dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2024"
                  + "&dataFinal=29/02/2024 HTTP/1.1"),
          server.requestLines());
    }
    String cdi = "[{\"data\":\"02/01/2024\",\"valor\":\"0.043739\"}]";
    raw = "HTTP/1.1 200 OK\r\nContent-Length: " + cdi.length() + "\r\n\r\n" + cdi;
    try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
      assertEquals(
          List.of(new BcbSgs.SeriesPoint("2024-01-02", "0.043739")),
          BcbSgs.cdi("2024-01-02", "2024-01-02", at(server)));
      assertEquals(
          List.of(
              "GET /dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial=02/01/2024"
                  + "&dataFinal=02/01/2024 HTTP/1.1"),
          server.requestLines());
    }
    BrasilInterfaceApiException ipcaOrder =
        assertThrows(
            BrasilInterfaceApiException.class, () -> BcbSgs.ipca("2024-01-05", "2024-01-02"));
    assertEquals("bcbSgs.ipca", ipcaOrder.getFunction());
    assertEquals(ApiErrorKind.INVALID_ARGUMENT, ipcaOrder.getKind());
    BrasilInterfaceApiException cdiDay =
        assertThrows(
            BrasilInterfaceApiException.class, () -> BcbSgs.cdi("2024-02-30", "2024-03-31"));
    assertEquals("bcbSgs.cdi", cdiDay.getFunction());
    assertEquals(ApiErrorKind.INVALID_INPUT, cdiDay.getKind());
  }

  @Test
  void replyOutsideTheShapeIsUpstream() throws Exception {
    String[] bodies = {
      "{}",
      "[{\"data\":\"2024-01-01\",\"valor\":\"1\"}]",
      "[{\"data\":\"31/02/2024\",\"valor\":\"1\"}]",
      "[{\"data\":\"01/01/2024\",\"valor\":\"n/d\"}]",
      "[{\"data\":\"01/01/2024\"}]",
      "[{\"data\":\"01/01/2024\",\"valor\":\"1\"}",
    };
    for (String body : bodies) {
      String raw = "HTTP/1.1 200 OK\r\nContent-Length: " + body.length() + "\r\n\r\n" + body;
      try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
        BrasilInterfaceApiException error =
            assertThrows(
                BrasilInterfaceApiException.class,
                () -> BcbSgs.getSeries(433, "2024-01-01", "2024-01-02", at(server)));
        assertEquals(ApiErrorKind.UPSTREAM, error.getKind(), body);
      }
    }
  }
}
