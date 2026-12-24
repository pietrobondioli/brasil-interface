package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class IbanTest {
  private static final String VALID = "BR1800360305000010009795493C1";

  @Test
  void checksThePairAndAcceptsAnyTypeAndHolder() {
    assertTrue(Iban.isValid(VALID));
    assertTrue(Iban.isValid("br18 0036 0305 0000 1000 9795 493c 1"));
    assertTrue(Iban.isValid("BR4500360305000010009795493C0"));
    assertFalse(Iban.isValid("BR9800360305000010009795493C1"));
    assertFalse(Iban.isValid("PT1800360305000010009795493C1"));
    assertFalse(Iban.isValid(null));
  }

  @Test
  void formatsAndParses() {
    assertEquals("BR18 0036 0305 0000 1000 9795 493C 1", Iban.format(VALID));
    assertEquals(VALID, Iban.parse("BR18 0036 0305 0000 1000 9795 493C 1"));
  }

  @Test
  void getInfoReturnsThePartsAndNamesTheCheck() {
    Iban.IbanInfo info = Iban.getInfo("BR9200000000000010000000001C1");
    assertEquals("00000000", info.ispb());
    assertEquals("00001", info.branch());
    assertEquals("0000000001", info.account());
    assertEquals("C", info.accountType());
    assertEquals("1", info.holder());
    BrasilInterfaceException outOfRange =
        assertThrows(
            BrasilInterfaceException.class, () -> Iban.getInfo("BR0000360305000010009795493C1"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, outOfRange.getKind());
    assertEquals("iban.R3", outOfRange.getRule());
    BrasilInterfaceException above98 =
        assertThrows(
            BrasilInterfaceException.class, () -> Iban.getInfo("BR9900360305000010009795493C1"));
    assertEquals("iban.R3", above98.getRule());
    BrasilInterfaceException wrongPair =
        assertThrows(
            BrasilInterfaceException.class, () -> Iban.getInfo("BR9800360305000010009795493C1"));
    assertEquals("iban.R4", wrongPair.getRule());
  }

  @Test
  void pairsTwoAndNinetyEightAreInRangeAndLettersArePartOfTheCheck() {
    assertTrue(Iban.isValid("BR0200000000036030500428626C1"));
    assertTrue(Iban.isValid("BR9800000000036030500753305C1"));
    assertTrue(Iban.isValid("BR0200000000036030500618682A1"));
    BrasilInterfaceException wrongPair =
        assertThrows(
            BrasilInterfaceException.class, () -> Iban.getInfo("BR0200000000036030500428627C1"));
    assertEquals("iban.R4", wrongPair.getRule());
  }

  @Test
  void aWrongValueNamesTheFirstPartThatBreaks() {
    String[][] cases = {
      {"iban.R1", "BR180036030500001000979549"},
      {"iban.R2", "PT1800360305000010009795493C1"},
      {"iban.R3", "BR1X00360305000010009795493C1"},
      {"iban.R5", "BR18003X0305000010009795493C1"},
      {"iban.R6", "BR1800360305X00010009795493C1"},
      {"iban.R7", "BR180036030500001000X795493C1"},
      {"iban.R8", "BR1800360305000010009795493#1"},
      {"iban.R9", "BR1800360305000010009795493C#"},
    };
    for (String[] c : cases) {
      BrasilInterfaceException e =
          assertThrows(BrasilInterfaceException.class, () -> Iban.parse(c[1]));
      assertEquals(ErrorKind.INVALID_INPUT, e.getKind(), c[1]);
      assertEquals(c[0], e.getRule(), c[1]);
    }
  }
}
