package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class CsosnTest {
  @Test
  void acceptsTheTenCodesOfAnnexWithSpacesAtTheEnds() {
    for (String v :
        new String[] {"101", "102", "103", "201", "202", "203", "300", "400", "500", "900"}) {
      assertTrue(Csosn.isValid(v), v);
    }
    assertTrue(Csosn.isValid(" 101 "));
  }

  @Test
  void rejectsAnotherCodeWrongLengthLetterSpaceInsideAndEmptyString() {
    for (String v : new String[] {"104", "000", "012", "1001", "10", "A01", "1 01", ""}) {
      assertFalse(Csosn.isValid(v), v);
    }
  }

  @Test
  void givesFalseForNullWithoutThrowing() {
    assertFalse(Csosn.isValid(null));
  }
}
