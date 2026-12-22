package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Optional;
import org.jspecify.annotations.Nullable;
import org.junit.jupiter.api.Test;

class CfopTest {
  @Test
  void acceptsTheCodesOfTheTableWithTheDotWithoutItAndWithSpacesAtTheEnds() {
    assertTrue(Cfop.isValid("5.102"));
    assertTrue(Cfop.isValid("5102"));
    assertTrue(Cfop.isValid(" 5 102 "));
    assertTrue(Cfop.isValid("1.255"));
    assertTrue(Cfop.isValid("5.949"));
  }

  @Test
  void rejectsGroupRowsGroupsNineAndFourWrongLengthsAndStrayCharacters() {
    assertFalse(Cfop.isValid("1.100"));
    assertFalse(Cfop.isValid("5.900"));
    assertFalse(Cfop.isValid("4.102"));
    assertFalse(Cfop.isValid("9.102"));
    assertFalse(Cfop.isValid("5.99"));
    assertFalse(Cfop.isValid("5.9999"));
    assertFalse(Cfop.isValid("5,102"));
    assertFalse(Cfop.isValid("５.１０２"));
    assertFalse(Cfop.isValid(""));
  }

  @Test
  void givesFalseForNullOrOverCapWithoutThrowing() {
    assertFalse(Cfop.isValid(null));
    assertFalse(Cfop.isValid("5".repeat(257)));
  }

  @Test
  void returnsRecordOfCodeWithWordingInForce() {
    assertEquals(
        Optional.of(
            new Cfop.CfopInfo(
                "1.101", "Compra para industrialização ou produção rural.", "inbound", "state")),
        Cfop.get("1.101"));
    Cfop.CfopInfo outbound = Cfop.get("5102").orElseThrow();
    assertEquals("5.102", outbound.code());
    assertEquals("outbound", outbound.direction());
    assertEquals("state", outbound.destination());
    assertEquals("otherStates", Cfop.get("2.101").orElseThrow().destination());
    assertEquals("inbound", Cfop.get("2.101").orElseThrow().direction());
    assertEquals("abroad", Cfop.get("3.101").orElseThrow().destination());
    assertEquals("otherStates", Cfop.get("6.101").orElseThrow().destination());
  }

  @Test
  void givesTheWordingInForceOf7667() {
    assertEquals(
        Optional.of(
            new Cfop.CfopInfo(
                "7.667",
                "Saída de combustíveis ou lubrificantes a consumidor ou usuário final.",
                "outbound",
                "abroad")),
        Cfop.get("7.667"));
  }

  @Test
  void givesNoneForGroupRowUnknownCodeMalformedKeyAndNull() {
    assertEquals(Optional.empty(), Cfop.get("1.100"));
    assertEquals(Optional.empty(), Cfop.get("4.102"));
    assertEquals(Optional.empty(), Cfop.get("5.9999"));
    assertEquals(Optional.empty(), Cfop.get(""));
    assertEquals(Optional.empty(), Cfop.get(null));
  }

  @Test
  void formatsAsDotFormAndNamesRuleOfWrongShape() {
    assertEquals("5.102", Cfop.format("5102"));
    assertEquals("5.102", Cfop.format(" 5 102 "));
    assertEquals("9.102", Cfop.format("9102"));
    assertEquals("cfop.R1", ruleOf("510"));
    assertEquals("cfop.R1", ruleOf("5x02"));
    assertEquals("cfop.R2", ruleOf("5,102"));
    assertEquals("cfop.R1", ruleOf(null));
    assertEquals("cfop.R1", ruleOf("5".repeat(257)));
  }

  @Test
  void formatRaisesInvalidInputNamingTheFunction() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Cfop.format("510"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("cfop.format", error.getFunction());
  }

  @Test
  void parseReturnsTheFourDigitFormAndDoesNotCheckTheTable() {
    assertEquals("5102", Cfop.parse("5.102"));
    assertEquals("9102", Cfop.parse("9.102"));
    assertEquals("5102", Cfop.parse("5102"));
    assertEquals(
        "cfop.R1",
        assertThrows(BrasilInterfaceException.class, () -> Cfop.parse("5.9999")).getRule());
  }

  @Test
  void parseRaisesInvalidInputNamingTheFunction() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Cfop.parse("5.9999"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("cfop.parse", error.getFunction());
  }

  private static String ruleOf(@Nullable String value) {
    return assertThrows(BrasilInterfaceException.class, () -> Cfop.format(value)).getRule();
  }
}
