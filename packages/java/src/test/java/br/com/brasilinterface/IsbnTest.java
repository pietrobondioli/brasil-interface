package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class IsbnTest {
  @Test
  void acceptsAnIsbn13WithPrefix978Or979AndTheRightCheckDigit() {
    assertTrue(Isbn.isValid("978-92-95055-12-4"));
    assertTrue(Isbn.isValid("9780306406157"));
    assertTrue(Isbn.isValid("9791032305690"));
    assertTrue(Isbn.isValid("9780000000040"));
  }

  @Test
  void rejectsWrongCheckDigit() {
    assertFalse(Isbn.isValid("9780306406158"));
    assertFalse(Isbn.isValid("9780000000041"));
  }

  @Test
  void rejectsAnyPrefixOtherThan978Or979() {
    assertFalse(Isbn.isValid("9770306406157"));
    assertFalse(Isbn.isValid("1234567890123"));
    assertFalse(Isbn.isValid("9880306406157"));
  }

  @Test
  void rejectsIsbn10AndAnyLengthOtherThan13() {
    assertFalse(Isbn.isValid("0306406152"));
    assertFalse(Isbn.isValid("030640615X"));
    assertFalse(Isbn.isValid("978030640615"));
    assertFalse(Isbn.isValid("97803064061577"));
  }

  @Test
  void removesHyphensAndSpacesAnywhereAndRejectsOtherCharacters() {
    assertTrue(Isbn.isValid("978-0-306-40615-7"));
    assertTrue(Isbn.isValid("978 0306406157"));
    assertTrue(Isbn.isValid("9780306406157 "));
    assertFalse(Isbn.isValid("978.0306406157"));
    assertFalse(Isbn.isValid("９７８０３０６４０６１５７"));
  }

  @Test
  void rejectsEmptyOverTheCapAndNull() {
    assertFalse(Isbn.isValid(""));
    assertFalse(Isbn.isValid("   "));
    assertFalse(Isbn.isValid("9".repeat(257)));
    assertFalse(Isbn.isValid(null));
  }

  @Test
  void formatsAsThirteenDigitsWithNoHyphensCheckingThePrefixButNotTheDigit() {
    assertEquals("9789295055124", Isbn.format("978-92-95055-12-4"));
    assertEquals("9780306406157", Isbn.format("978-0-306-40615-7"));
    assertEquals("9780306406158", Isbn.format("9780306406158"));
    BrasilInterfaceException prefix =
        assertThrows(BrasilInterfaceException.class, () -> Isbn.format("9770306406157"));
    assertEquals(ErrorKind.INVALID_INPUT, prefix.getKind());
    assertEquals("isbn.R3", prefix.getRule());
  }

  @Test
  void parsesToTheCanonicalFormCheckingThePrefixButNotTheDigit() {
    assertEquals("9789295055124", Isbn.parse("978 92 95055 12 4"));
    assertEquals("9789295055124", Isbn.parse("978-92-95055-12-4"));
    BrasilInterfaceException prefix =
        assertThrows(BrasilInterfaceException.class, () -> Isbn.parse("9770306406157"));
    assertEquals("isbn.R3", prefix.getRule());
  }

  @Test
  void formatAndParseRaiseInvalidInputForIsbn10AndEmpty() {
    BrasilInterfaceException tenDigits =
        assertThrows(BrasilInterfaceException.class, () -> Isbn.format("0306406152"));
    assertEquals(ErrorKind.INVALID_INPUT, tenDigits.getKind());
    assertEquals("isbn.R1", tenDigits.getRule());
    BrasilInterfaceException letter =
        assertThrows(BrasilInterfaceException.class, () -> Isbn.parse("030640615X"));
    assertEquals(ErrorKind.INVALID_INPUT, letter.getKind());
    assertEquals("isbn.R2", letter.getRule());
    assertEquals(
        ErrorKind.INVALID_INPUT,
        assertThrows(BrasilInterfaceException.class, () -> Isbn.format("")).getKind());
  }

  @Test
  void getInfoGivesTheCanonicalFormPrefixAndCheckDigit() {
    Isbn.IsbnInfo book = Isbn.getInfo("9780306406157");
    assertEquals("9780306406157", book.canonical());
    assertEquals("978", book.prefix());
    assertEquals("7", book.checkDigit());
    Isbn.IsbnInfo music = Isbn.getInfo("9791032305690");
    assertEquals("979", music.prefix());
    assertEquals("0", music.checkDigit());
    Isbn.IsbnInfo spaced = Isbn.getInfo("978-92-95055-12-4");
    assertEquals("9789295055124", spaced.canonical());
    assertEquals("4", spaced.checkDigit());
  }

  @Test
  void zeroWeightedSumGivesCheckDigitZeroNotTen() {
    assertEquals("0", Isbn.getInfo("9780000000040").checkDigit());
  }

  @Test
  void wrongPrefixIsInvalidInputAndWrongDigitIsInvalidCheckDigit() {
    BrasilInterfaceException prefix =
        assertThrows(BrasilInterfaceException.class, () -> Isbn.getInfo("9770306406157"));
    assertEquals(ErrorKind.INVALID_INPUT, prefix.getKind());
    assertEquals("isbn.R3", prefix.getRule());
    BrasilInterfaceException digit =
        assertThrows(BrasilInterfaceException.class, () -> Isbn.getInfo("9780306406158"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, digit.getKind());
    assertEquals("isbn.R4", digit.getRule());
    BrasilInterfaceException empty =
        assertThrows(BrasilInterfaceException.class, () -> Isbn.getInfo(""));
    assertEquals(ErrorKind.INVALID_INPUT, empty.getKind());
    assertEquals("isbn.R1", empty.getRule());
  }
}
