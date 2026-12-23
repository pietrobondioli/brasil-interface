package br.com.brasilinterface.apis.conformance;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.io.StringWriter;
import java.util.Scanner;
import org.junit.jupiter.api.Test;

/** Options of the wrong JSON type, which no builder can take. No call here sends a request. */
class AdapterTest {
  @Test
  void anOptionOfTheWrongTypeIsInvalidArgument() {
    for (String option : new String[] {"baseUrl", "timeout", "userAgent"}) {
      String reply =
          Eval.respond("{\"fn\":\"ibge.listStates\",\"options\":{\"" + option + "\":[]}}");
      assertTrue(reply.contains("\"kind\":\"invalid_argument\""), reply);
      assertTrue(reply.contains("\"field\":\"" + option + "\""), reply);
    }
  }

  @Test
  void nullOptionsAreNoOptions() {
    String reply = Eval.respond("{\"fn\":\"ibge.getCnae\",\"args\":[\"123\"],\"options\":null}");
    assertTrue(reply.contains("\"field\":\"code\""), reply);
  }

  @Test
  void requestJavaCannotSendIsRefused() {
    String request = "{\"fn\":\"bcbSgs.getSeries\",\"args\":[%s,5,\"2024-01-02\"]}";
    assertEquals(
        "{\"refused\":\"not representable: argument 1 is a String in Java\"}",
        Eval.respond(request.replace("%s", "433")));
    String wrongCode = Eval.respond(request.replace("%s", "1.5"));
    assertTrue(wrongCode.contains("\"rule\":\"bcbSgs.R1\""), wrongCode);
  }

  @Test
  void requestLineEndsAtTheNewlineOnly() throws IOException {
    StringWriter out = new StringWriter();
    String request = "{\"fn\":\r\"ibge.getCnae\",\r\"args\":[\"x\",\"x\"]}\r\n";
    try (Scanner in = new Scanner(request + "\n" + request).useDelimiter("\n")) {
      Eval.serve(in, out);
    }
    String reply = "{\"refused\":\"ibge.getCnae takes 1 arguments, got 2\"}\n";
    assertEquals(reply + reply, out.toString());
  }
}
