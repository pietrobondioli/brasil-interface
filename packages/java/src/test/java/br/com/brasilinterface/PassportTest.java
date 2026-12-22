package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.security.SecureRandom;
import org.junit.jupiter.api.Test;

class PassportTest {
  @Test
  void checksTwoLettersAndSixDigits() {
    assertTrue(Passport.isValid("CS265436"));
    assertTrue(Passport.isValid("fh123456"));
    assertTrue(Passport.isValid("FH 123456"));
    assertTrue(Passport.isValid("OO000000"));
    assertFalse(Passport.isValid("AB-123456"));
    assertFalse(Passport.isValid("FH12345"));
    assertFalse(Passport.isValid("F1234567"));
    assertFalse(Passport.isValid("1H123456"));
    assertFalse(Passport.isValid("FH12345A"));
    assertFalse(Passport.isValid("ÉH123456"));
    assertFalse(Passport.isValid(""));
    assertFalse(Passport.isValid(null));
  }

  @Test
  void parseAndFormatGiveTheCanonicalForm() {
    assertEquals("AB123456", Passport.parse("AB 123456"));
    assertEquals("FH123456", Passport.format("fh123456"));
  }

  @Test
  void wrongShapeIsInvalidInputNamingTheRule() {
    BrasilInterfaceException length =
        assertThrows(BrasilInterfaceException.class, () -> Passport.format("FH12345"));
    assertEquals(ErrorKind.INVALID_INPUT, length.getKind());
    assertEquals("passport.R1", length.getRule());
    BrasilInterfaceException letters =
        assertThrows(BrasilInterfaceException.class, () -> Passport.parse("1H123456"));
    assertEquals(ErrorKind.INVALID_INPUT, letters.getKind());
    assertEquals("passport.R2", letters.getRule());
    BrasilInterfaceException twoDigits =
        assertThrows(BrasilInterfaceException.class, () -> Passport.parse("1H"));
    assertEquals("passport.R1", twoDigits.getRule());
    BrasilInterfaceException empty =
        assertThrows(BrasilInterfaceException.class, () -> Passport.parse(""));
    assertEquals("passport.R1", empty.getRule());
  }

  @Test
  void generateDrawsTwoLettersThenSixDigits() {
    Digits.source = new ScriptedRandom(0, 25, 1, 2, 3, 4, 5, 6);
    try {
      assertEquals("AZ123456", Passport.generate());
    } finally {
      Digits.source = new SecureRandom();
    }
    for (int i = 0; i < 50; i++) {
      assertTrue(Passport.isValid(Passport.generate()));
    }
  }
}
