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
    assertTrue(Ncm.isValid("01.012.100"));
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
  void formatsAnItemAsNnnnNnNnAndParsesItToEightDigits() {
    assertEquals("0101.21.00", Ncm.format("01012100"));
    assertEquals("0101.21.01", Ncm.format("0101.21.01"));
    assertEquals("01012100", Ncm.parse("0101.21.00"));
    assertEquals("01012100", Ncm.parse(" 0101 21 00 "));
  }

  @Test
  void raisesInvalidInputForWrongShape() {
    assertShapeError(() -> Ncm.format("0101.21"), "ncm.format");
    assertShapeError(() -> Ncm.parse("0101-21.00"), "ncm.parse");
    assertShapeError(() -> Ncm.parse(null), "ncm.parse");
  }

  private static void assertShapeError(Runnable action, String function) {
    BrasilInterfaceException error = assertThrows(BrasilInterfaceException.class, action::run);
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals(function, error.getFunction());
    assertEquals("ncm.R1", error.getRule());
  }
}
