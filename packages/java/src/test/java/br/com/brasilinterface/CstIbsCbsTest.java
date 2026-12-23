package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Optional;
import org.junit.jupiter.api.Test;

class CstIbsCbsTest {
  @Test
  void acceptsTheThreeDigitsWithSpacesAtAnyPlaceAndAtTheEnds() {
    assertTrue(CstIbsCbs.isValid("830"));
    assertTrue(CstIbsCbs.isValid(" 410 "));
    assertTrue(CstIbsCbs.isValid("4 10"));
  }

  @Test
  void rejectsCodesOffPageWrongLengthsAndLetters() {
    assertFalse(CstIbsCbs.isValid("001"));
    assertFalse(CstIbsCbs.isValid("00"));
    assertFalse(CstIbsCbs.isValid("0000"));
    assertFalse(CstIbsCbs.isValid("41O"));
    assertFalse(CstIbsCbs.isValid(""));
    assertFalse(CstIbsCbs.isValid(null));
  }

  @Test
  void returnsRecordOfCodeAndNoneForUnknownOne() {
    assertEquals(
        Optional.of(
            new CstIbsCbs.CstIbsCbsInfo(
                "410", "Imunidade e não incidência", "2025-05-01", Optional.empty())),
        CstIbsCbs.get("410"));
    assertEquals("Suspensão", CstIbsCbs.get("550").orElseThrow().description());
    assertEquals(Optional.empty(), CstIbsCbs.get("001"));
    assertEquals(Optional.empty(), CstIbsCbs.get(null));
  }
}
