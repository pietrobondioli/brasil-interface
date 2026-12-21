package br.com.brasilinterface.conformance;

import static org.junit.jupiter.api.Assertions.assertTrue;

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
    assertRefused("cpf.format", "\"52998224725\"", "\"obfuscate\":1", "obfuscate");
    assertRefused("cpf.format", "\"52998224725\"", "\"obfuscate\":null", "obfuscate");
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
}
