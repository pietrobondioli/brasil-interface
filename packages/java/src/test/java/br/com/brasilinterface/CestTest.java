package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import org.jspecify.annotations.Nullable;
import org.junit.jupiter.api.Test;

class CestTest {
  @Test
  void formatsSevenDigitsWithOrWithoutSeparatorsWithoutCheckingSegments() {
    assertEquals("01.001.00", Cest.format("0100100"));
    assertEquals("01.001.00", Cest.format(" 01 001 00 "));
    assertEquals("99.999.99", Cest.format("99.999.99"));
  }

  @Test
  void namesRuleOneForWrongLengthOrLetterAndRuleThreeForSymbol() {
    assertEquals("cest.R1", ruleOf("01.001.0"));
    assertEquals("cest.R1", ruleOf("01.001.0A"));
    assertEquals("cest.R3", ruleOf("01/001/00"));
    assertEquals("cest.R1", ruleOf(""));
    assertEquals("cest.R1", ruleOf(null));
  }

  @Test
  void formatRaisesInvalidInputNamingTheFunction() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Cest.format("01.001.0"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("cest.format", error.getFunction());
  }

  @Test
  void parseReturnsTheSevenDigitCanonicalForm() {
    assertEquals("0100100", Cest.parse("01.001.00"));
    assertEquals("0100100", Cest.parse("0100100"));
    assertEquals("2700000", Cest.parse("27.000.00"));
  }

  @Test
  void parseRaisesInvalidInputNamingTheFunction() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Cest.parse("01.001.0"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("cest.R1", error.getRule());
    assertEquals("cest.parse", error.getFunction());
  }

  @Test
  void getReturnsTheRecordOfAnItemInForce() {
    Cest.CestInfo info = Cest.get("01.001.00").orElseThrow();
    assertEquals("0100100", info.cest());
    assertEquals("Autopeças", info.segment());
    assertEquals(1, info.items().size());
    assertEquals("II", info.items().get(0).annex());
    assertEquals("1.0", info.items().get(0).item());
    assertEquals(List.of("3815.12.10", "3815.12.90"), info.items().get(0).ncm());
    assertEquals(3, Cest.get("03.010.00").orElseThrow().items().size());
  }

  @Test
  void getIsEmptyForACodeNotInForceOrWrongShape() {
    assertTrue(Cest.get("01.110.00").isEmpty());
    assertTrue(Cest.get("99.999.99").isEmpty());
    assertTrue(Cest.get("01.001.0").isEmpty());
  }

  @Test
  void isValidIsTrueOnlyForAnItemInForce() {
    assertTrue(Cest.isValid("03.010.00"));
    assertTrue(Cest.isValid(" 01 001 00 "));
    assertFalse(Cest.isValid("01.110.00"));
    assertFalse(Cest.isValid(null));
  }

  @Test
  void hyphenIsNotASeparator() {
    assertEquals("cest.R3", ruleOf("01-001-00"));
    assertFalse(Cest.isValid("01-001-00"));
    assertTrue(Cest.get("01-001-00").isEmpty());
  }

  private static String ruleOf(@Nullable String value) {
    return assertThrows(BrasilInterfaceException.class, () -> Cest.format(value)).getRule();
  }
}
