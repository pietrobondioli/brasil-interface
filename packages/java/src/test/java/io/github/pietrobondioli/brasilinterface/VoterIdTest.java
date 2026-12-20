package io.github.pietrobondioli.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class VoterIdTest {
  @Test
  void strictModeRejectsCheckDigitZeroForSpAndMg() {
    // Remainder 0 in UF 01 (SP): permissive accepts digit 0 or 1, strict accepts 1 only.
    assertTrue(VoterId.isValid("100000010108"));
    assertTrue(
        VoterId.isValid(
            "100000010108", VoterId.IsValidOptions.builder().mode(Mode.PERMISSIVE).build()));
    assertFalse(
        VoterId.isValid(
            "100000010108", VoterId.IsValidOptions.builder().mode(Mode.STRICT).build()));
  }

  @Test
  void rejectsUfCodesOutside01To28() {
    assertFalse(VoterId.isValid("102345672984"));
  }

  @Test
  void getInfoReturnsTheUfAndRejectsWrongCheckDigits() {
    assertEquals("RJ", VoterId.getInfo("102345670388").uf());
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> VoterId.getInfo("102345670389"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, e.getKind());
    assertEquals("voterId.getInfo", e.getFunction());
  }

  @Test
  void generatesValuesThatAreValidInStrictMode() {
    VoterId.IsValidOptions strict = VoterId.IsValidOptions.builder().mode(Mode.STRICT).build();
    for (int i = 0; i < 200; i++) {
      assertTrue(VoterId.isValid(VoterId.generate(), strict));
    }
  }
}
