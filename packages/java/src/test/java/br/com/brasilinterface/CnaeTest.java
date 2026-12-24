package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Optional;
import org.jspecify.annotations.Nullable;
import org.junit.jupiter.api.Test;

class CnaeTest {
  private static final String CAP_OK = "4929902" + " ".repeat(249);

  @Test
  void acceptsSevenDigitsOrThePrintedFormWithSpacesAnywhere() {
    assertTrue(Cnae.isValid("4929902"));
    assertTrue(Cnae.isValid("4929-9/02"));
    assertTrue(Cnae.isValid(" 4929902 "));
    assertTrue(Cnae.isValid("49 29902"));
    assertTrue(Cnae.isValid("4929 -9/ 02"));
    assertTrue(Cnae.isValid("9700500"));
    assertTrue(Cnae.isValid(CAP_OK));
  }

  @Test
  void rejectsCodesOutsideTheTableAndMalformedValues() {
    for (String v :
        new String[] {
          "0111300",
          "0000000",
          "",
          "   ",
          "492990",
          "49299022",
          "49.29902",
          "4929-9-02",
          "4929-9/0",
          "4929x02",
          "４９２９９０２",
          "4929\n902",
          "4929.9x2",
          CAP_OK + " "
        }) {
      assertFalse(Cnae.isValid(v), v);
    }
  }

  @Test
  void givesFalseForNullOrOverCapWithoutThrowing() {
    assertFalse(Cnae.isValid(null));
    assertFalse(Cnae.isValid("4".repeat(257)));
  }

  @Test
  void returnsTheRecordAsTheSourceServesIt() {
    assertEquals(
        Optional.of(
            new Cnae.CnaeInfo(
                "4929902",
                "TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE FRETAMENTO,"
                    + " INTERMUNICIPAL, INTERESTADUAL E INTERNACIONAL")),
        Cnae.get("4929-9/02"));
    assertEquals("4929902", Cnae.get(CAP_OK).orElseThrow().code());
  }

  @Test
  void keepsTheTrailingSpaceOfTheDescriptionAsServed() {
    assertEquals(
        "BARES E OUTROS ESTABELECIMENTOS ESPECIALIZADOS EM SERVIR BEBIDAS, COM ENTRETENIMENTO ",
        Cnae.get("5611205").orElseThrow().description());
  }

  @Test
  void getGivesEmptyForUnknownOrMalformedCode() {
    for (@Nullable String v : new String[] {"0111300", "", "49.29902", "4929x02", null}) {
      assertEquals(Optional.empty(), Cnae.get(v));
    }
  }

  @Test
  void formatGivesThePrintedForm() {
    assertEquals("4929-9/02", Cnae.format("4929902"));
    assertEquals("4929-9/02", Cnae.format("4929-9/02"));
    assertEquals("0000-0/00", Cnae.format("0000000"));
    assertEquals("4929-9/02", Cnae.format(CAP_OK));
  }

  @Test
  void parseGivesTheSevenDigits() {
    assertEquals("4929902", Cnae.parse("4929-9/02"));
    assertEquals("4929902", Cnae.parse("\u00A04929 902\u00A0"));
    assertEquals("4929902", Cnae.parse(CAP_OK));
  }

  @Test
  void namesTheRuleOfEachBadValue() {
    String[][] cases = {
      {"49.29902", "cnae.R3"},
      {"49.29-9-02", "cnae.R3"},
      {"4929-9-02", "cnae.R3"},
      {"4929-9/0", "cnae.R3"},
      {"4929_902", "cnae.R3"},
      {"4929x02", "cnae.R1"},
      {"4929É02", "cnae.R3"},
      {"４９２９９０２", "cnae.R3"},
      {"4929\n902", "cnae.R3"},
      {"492990", "cnae.R1"},
      {"", "cnae.R1"},
      {CAP_OK + " ", "cnae.R1"}
    };
    for (String[] c : cases) {
      assertRule("cnae.parse", c[0], c[1], () -> Cnae.parse(c[0]));
      assertRule("cnae.format", c[0], c[1], () -> Cnae.format(c[0]));
    }
  }

  @Test
  void nullValueGivesTheCnaeRuleR1() {
    assertRule("cnae.parse", null, "cnae.R1", () -> Cnae.parse(null));
    assertRule("cnae.format", null, "cnae.R1", () -> Cnae.format(null));
  }

  private static void assertRule(String fn, @Nullable String value, String rule, Runnable call) {
    BrasilInterfaceException e = assertThrows(BrasilInterfaceException.class, call::run);
    assertEquals(ErrorKind.INVALID_INPUT, e.getKind(), value);
    assertEquals(fn, e.getFunction(), value);
    assertEquals(rule, e.getRule(), value);
  }
}
