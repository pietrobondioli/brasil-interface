package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class CeiTest {
  @Test
  void acceptsTwelveDigitsWithCheckDigitAndSeparators() {
    assertTrue(Cei.isValid("212345678916"));
    assertTrue(Cei.isValid("21.234.56789/16"));
    assertTrue(Cei.isValid(" 110000000014 "));
    assertTrue(Cei.isValid("512345678907"));
    assertTrue(Cei.isValid("100000000030"));
  }

  @Test
  void rejectsWrongCheckDigit() {
    assertFalse(Cei.isValid("212345678917"));
  }

  @Test
  void rejectsOtherShapesWithoutRaising() {
    assertFalse(Cei.isValid(""));
    assertFalse(Cei.isValid("21234567891"));
    assertFalse(Cei.isValid("2123456789160"));
    assertFalse(Cei.isValid("2123456789A6"));
    assertFalse(Cei.isValid("２１２３４５６７８９１６"));
  }

  @Test
  void nullIsNotText() {
    assertFalse(Cei.isValid(null));
  }

  @Test
  void formatsWithTheMaskWithoutCheckingTheCheckDigit() {
    assertEquals("21.234.56789/16", Cei.format("212345678916"));
    assertEquals("21.234.56789/17", Cei.format("212345678917"));
  }

  @Test
  void parseReturnsTheTwelveDigits() {
    assertEquals("212345678916", Cei.parse("21.234.56789/16"));
    assertEquals("212345678917", Cei.parse("212345678917"));
  }

  @Test
  void formatRaisesInvalidInputWithTheRuleOfTheFailedCheck() {
    assertEquals("cei.R1", ruleOf("21234567891"));
    assertEquals("cei.R2", ruleOf("2123456789A6"));
  }

  @Test
  void formatRaisesInvalidInputForNull() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Cei.format(null));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("cei.format", error.getFunction());
  }

  private static String ruleOf(String value) {
    return assertThrows(BrasilInterfaceException.class, () -> Cei.format(value)).getRule();
  }
}
