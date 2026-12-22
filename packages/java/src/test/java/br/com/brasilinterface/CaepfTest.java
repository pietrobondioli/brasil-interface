package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class CaepfTest {
  @Test
  void acceptsFourteenDigitsWithSeparatorsAndSpaces() {
    assertTrue(Caepf.isValid("12345678900100"));
    assertTrue(Caepf.isValid("123.456.789/0010-0"));
    assertTrue(Caepf.isValid(" 12345678900100 "));
    assertTrue(Caepf.isValid("12 345 678 900 100"));
  }

  @Test
  void remainderOfTenGivesZeroCheckDigit() {
    assertTrue(Caepf.isValid("00000000000616"));
    assertTrue(Caepf.isValid("00000000001842"));
  }

  @Test
  void rejectsWrongCheckDigits() {
    assertFalse(Caepf.isValid("12345678900101"));
    assertFalse(Caepf.isValid("12345678900199"));
  }

  @Test
  void rejectsOtherShapesWithoutRaising() {
    assertFalse(Caepf.isValid(""));
    assertFalse(Caepf.isValid("   "));
    assertFalse(Caepf.isValid("1234567890010"));
    assertFalse(Caepf.isValid("1234567890010A"));
    assertFalse(Caepf.isValid("123_456_789_001_00"));
    assertFalse(Caepf.isValid("１２３４５６７８９００１００"));
  }

  @Test
  void nullIsNotText() {
    assertFalse(Caepf.isValid(null));
  }

  @Test
  void formatsWithTheMaskWithoutCheckingCheckDigits() {
    assertEquals("123.456.789/001-00", Caepf.format("12345678900100"));
    assertEquals("123.456.789/001-01", Caepf.format("12345678900101"));
  }

  @Test
  void parseReturnsTheFourteenDigits() {
    assertEquals("12345678900100", Caepf.parse("12.345.678/9001-00"));
    assertEquals("12345678900101", Caepf.parse("12345678900101"));
  }

  @Test
  void formatRaisesInvalidInputForWrongShape() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Caepf.format("1234567890010"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("caepf.format", error.getFunction());
  }

  @Test
  void parseRaisesInvalidInputForNull() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Caepf.parse(null));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("caepf.parse", error.getFunction());
  }

  @Test
  void theRuleIsTheFirstOneTheValueFails() {
    assertEquals("caepf.R1", ruleOf(""));
    assertEquals("caepf.R1", ruleOf("1234567890010"));
    assertEquals("caepf.R1", ruleOf("1".repeat(257)));
    assertEquals("caepf.R2", ruleOf("1234567890010A"));
    assertEquals("caepf.R2", ruleOf("123_456_789_001_00"));
    assertEquals("caepf.R2", ruleOf("１２３４５６７８９００１００"));
  }

  private static String ruleOf(String value) {
    return assertThrows(BrasilInterfaceException.class, () -> Caepf.format(value)).getRule();
  }
}
