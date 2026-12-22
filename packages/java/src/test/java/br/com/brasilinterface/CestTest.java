package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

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

  private static String ruleOf(@Nullable String value) {
    return assertThrows(BrasilInterfaceException.class, () -> Cest.format(value)).getRule();
  }
}
