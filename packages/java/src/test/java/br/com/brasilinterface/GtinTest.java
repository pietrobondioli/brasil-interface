package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class GtinTest {
  @Test
  void acceptsEightTwelveThirteenAndFourteenDigitsWithTheRightCheckDigit() {
    assertTrue(Gtin.isValid("73513537"));
    assertTrue(Gtin.isValid("036000291452"));
    assertTrue(Gtin.isValid("6291041500213"));
    assertTrue(Gtin.isValid("10614141000415"));
    assertTrue(Gtin.isValid("4006381333931"));
    assertTrue(Gtin.isValid("04006381333931"));
  }

  @Test
  void rejectsWrongCheckDigit() {
    assertFalse(Gtin.isValid("6291041500214"));
    assertFalse(Gtin.isValid("73513538"));
    assertFalse(Gtin.isValid("6291041500210"));
  }

  @Test
  void zeroWeightedSumGivesCheckDigitZeroNotTen() {
    assertTrue(Gtin.isValid("50000050"));
    assertTrue(Gtin.isValid("00000000"));
    assertFalse(Gtin.isValid("50000058"));
    assertEquals("0", Gtin.getInfo("50000050").checkDigit());
  }

  @Test
  void acceptsOnlyLengthsEightTwelveThirteenAndFourteen() {
    assertFalse(Gtin.isValid("1234567"));
    assertFalse(Gtin.isValid("123456789"));
    assertFalse(Gtin.isValid("1234567890"));
    assertFalse(Gtin.isValid("36000291452"));
    assertFalse(Gtin.isValid("123456789012345"));
  }

  @Test
  void removesSpacesAndRejectsHyphensDotsAndFullWidthDigits() {
    assertTrue(Gtin.isValid("4 006 381 333 931"));
    assertTrue(Gtin.isValid("  4006381333931\t"));
    assertFalse(Gtin.isValid("4006-381-333931"));
    assertFalse(Gtin.isValid("4006.381.333931"));
    assertFalse(Gtin.isValid("４００６３８１３３３９３１"));
  }

  @Test
  void rejectsEmptyOverTheCapAndNull() {
    assertFalse(Gtin.isValid(""));
    assertFalse(Gtin.isValid("   "));
    assertFalse(Gtin.isValid("0".repeat(257)));
    assertFalse(Gtin.isValid(null));
  }

  @Test
  void getInfoGivesTheTypeByLengthTheCanonicalValueAndTheCheckDigit() {
    Gtin.GtinInfo eight = Gtin.getInfo("73513537");
    assertEquals("GTIN-8", eight.type());
    assertEquals("73513537", eight.value());
    assertEquals("7", eight.checkDigit());
    assertEquals("GTIN-12", Gtin.getInfo("036000291452").type());
    assertEquals("GTIN-13", Gtin.getInfo("6291041500213").type());
    Gtin.GtinInfo fourteen = Gtin.getInfo("04006381333931");
    assertEquals("GTIN-14", fourteen.type());
    assertEquals("1", fourteen.checkDigit());
    Gtin.GtinInfo spaced = Gtin.getInfo("4 006 381 333 931");
    assertEquals("GTIN-13", spaced.type());
    assertEquals("4006381333931", spaced.value());
  }

  @Test
  void wrongLengthIsInvalidInputAndWrongDigitIsInvalidCheckDigit() {
    BrasilInterfaceException length =
        assertThrows(BrasilInterfaceException.class, () -> Gtin.getInfo("1234567"));
    assertEquals(ErrorKind.INVALID_INPUT, length.getKind());
    assertEquals("gtin.R1", length.getRule());
    BrasilInterfaceException empty =
        assertThrows(BrasilInterfaceException.class, () -> Gtin.getInfo(""));
    assertEquals("gtin.R1", empty.getRule());
    BrasilInterfaceException digit =
        assertThrows(BrasilInterfaceException.class, () -> Gtin.getInfo("6291041500214"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, digit.getKind());
    assertEquals("gtin.R3", digit.getRule());
  }
}
