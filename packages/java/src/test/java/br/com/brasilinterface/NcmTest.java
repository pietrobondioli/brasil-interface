package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class NcmTest {
  @Test
  void acceptsAnItemWithItsDotsWithoutThemAndWithDotsOrSpacesAnywhere() {
    assertTrue(Ncm.isValid("0101.21.00"));
    assertTrue(Ncm.isValid("01012100"));
    assertTrue(Ncm.isValid("0101 21 00"));
    assertTrue(Ncm.isValid("0101 .21.00"));
    assertTrue(Ncm.isValid(" 9706.90.00 "));
  }

  @Test
  void rejectsHeadingsSubheadingsSubdivisionsUnknownItemsAndLetters() {
    assertFalse(Ncm.isValid("0101.2"));
    assertFalse(Ncm.isValid("0101.21"));
    assertFalse(Ncm.isValid("0102.29.1"));
    assertFalse(Ncm.isValid("0101.21.01"));
    assertFalse(Ncm.isValid("0101.21.00 Ex 01"));
    assertFalse(Ncm.isValid("0101.21.0A"));
    assertFalse(Ncm.isValid(""));
    assertFalse(Ncm.isValid(null));
  }

  @Test
  void refusesDotsOutsidePrintedPlaces() {
    assertFalse(Ncm.isValid("101.21000"));
    assertFalse(Ncm.isValid("0101.2100"));
    assertShapeError(() -> Ncm.format("0101.2100"), "ncm.format", "ncm.R3");
    assertShapeError(() -> Ncm.parse("101.21000"), "ncm.parse", "ncm.R3");
  }

  @Test
  void formatsAnItemAsNnnnNnNnAndParsesItToEightDigits() {
    assertEquals("0101.21.00", Ncm.format("01012100"));
    assertEquals("0101.21.01", Ncm.format("0101.21.01"));
    assertEquals("01012100", Ncm.parse("0101.21.00"));
    assertEquals("01012100", Ncm.parse(" 0101 21 00 "));
  }

  @Test
  void raisesInvalidInputForWrongShape() {
    assertShapeError(() -> Ncm.format("0101.21"), "ncm.format", "ncm.R1");
    assertShapeError(() -> Ncm.parse("0101-21.00"), "ncm.parse", "ncm.R1");
    assertShapeError(() -> Ncm.parse(null), "ncm.parse", "ncm.R1");
  }

  private static void assertShapeError(Runnable action, String function, String rule) {
    BrasilInterfaceException error = assertThrows(BrasilInterfaceException.class, action::run);
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals(function, error.getFunction());
    assertEquals(rule, error.getRule());
  }
}
