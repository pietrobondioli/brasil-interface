package br.com.brasilinterface.conformance;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.io.StringWriter;
import java.util.Scanner;
import org.junit.jupiter.api.Test;

/** Options of the wrong JSON type, which no builder can take. */
class AdapterTest {
  private static String option(String fn, String arg, String option) {
    return Eval.respond(
        "{\"fn\":\"" + fn + "\",\"args\":[" + arg + "],\"options\":{" + option + "}}");
  }

  private static void assertRefused(String fn, String arg, String option, String field) {
    String reply = option(fn, arg, option);
    assertTrue(reply.contains("\"kind\":\"invalid_argument\""), reply);
    assertTrue(reply.contains("\"field\":\"" + field + "\""), reply);
  }

  @Test
  void anOptionOfTheWrongTypeIsInvalidArgument() {
    assertRefused("cpf.format", "\"17286809725\"", "\"obfuscate\":1", "obfuscate");
    assertRefused("voterId.isValid", "\"102345670388\"", "\"mode\":1", "mode");
    assertRefused("date.getHolidays", "2026", "\"uf\":[]", "uf");
  }

  @Test
  void anEnumStringIsReadExactly() {
    String reply = option("voterId.isValid", "\"102345670388\"", "\"mode\":\"STRICT\"");
    assertTrue(reply.contains("\"crash\""), reply);
  }

  @Test
  void nullMeansTheDefaultWhereTheBuilderTakesNull() {
    String mode = option("voterId.isValid", "\"100000010108\"", "\"mode\":null");
    assertTrue(mode.contains("\"returns\":true"), mode);
    String uf = option("date.isHoliday", "\"2026-01-01\"", "\"uf\":null");
    assertTrue(uf.contains("\"returns\":true"), uf);
  }

  @Test
  void requestJavaCannotSendIsRefused() {
    assertEquals(
        "{\"refused\":\"not representable: argument 0 is a String in Java\"}",
        Eval.respond("{\"fn\":\"cpf.isValid\",\"args\":[17286809725]}"));
    assertEquals(
        "{\"refused\":\"cpf.isValid takes 1 arguments, got 2\"}",
        Eval.respond("{\"fn\":\"cpf.isValid\",\"args\":[\"17286809725\",\"x\"]}"));
  }

  @Test
  void anOptionOrAnotherArgumentIsJudgedBeforeOneThatIsNotText() {
    assertRefused("date.isBusinessDay", "5", "\"uf\":\"XX\"", "uf");
    assertRefused("date.addBusinessDays", "5,1.5", "", "n");
  }

  @Test
  void requestLineEndsAtTheNewlineOnly() throws IOException {
    StringWriter out = new StringWriter();
    String request = "{\"fn\":\r\"cpf.isValid\",\r\"args\":[\"x\",\"x\"]}\r\n";
    try (Scanner in = new Scanner(request + "\n" + request).useDelimiter("\n")) {
      Eval.serve(in, out);
    }
    String reply = "{\"refused\":\"cpf.isValid takes 1 arguments, got 2\"}\n";
    assertEquals(reply + reply, out.toString());
  }
}
