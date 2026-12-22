package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class CnoTest {
  @Test
  void acceptsTwelveDigitsWithCheckDigitAndSeparators() {
    assertTrue(Cno.isValid("212345678916"));
    assertTrue(Cno.isValid("21.234.56789/16"));
    assertTrue(Cno.isValid(" 110000000014 "));
    assertTrue(Cno.isValid("512345678907"));
    assertTrue(Cno.isValid("100000000030"));
  }

  @Test
  void rejectsWrongCheckDigit() {
    assertFalse(Cno.isValid("212345678917"));
  }

  @Test
  void rejectsOtherShapesWithoutRaising() {
    assertFalse(Cno.isValid(""));
    assertFalse(Cno.isValid("21234567891"));
    assertFalse(Cno.isValid("2123456789160"));
    assertFalse(Cno.isValid("2123456789A6"));
    assertFalse(Cno.isValid("２１２３４５６７８９１６"));
  }

  @Test
  void nullIsNotText() {
    assertFalse(Cno.isValid(null));
  }

  @Test
  void formatsWithTheMaskWithoutCheckingTheCheckDigit() {
    assertEquals("21.234.56789/16", Cno.format("212345678916"));
    assertEquals("21.234.56789/17", Cno.format("212345678917"));
  }

  @Test
  void parseReturnsTheTwelveDigits() {
    assertEquals("212345678916", Cno.parse("21.234.56789/16"));
    assertEquals("212345678917", Cno.parse("212345678917"));
  }

  @Test
  void formatRaisesInvalidInputWithTheRuleOfTheFailedCheck() {
    assertEquals("cno.R1", ruleOf("21234567891"));
    assertEquals("cno.R2", ruleOf("2123456789A6"));
  }

  @Test
  void formatRaisesInvalidInputForNull() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Cno.format(null));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("cno.format", error.getFunction());
  }

  private static String ruleOf(String value) {
    return assertThrows(BrasilInterfaceException.class, () -> Cno.format(value)).getRule();
  }
}
