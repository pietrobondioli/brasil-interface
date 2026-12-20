package io.github.pietrobondioli.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class PisTest {
  @Test
  void rejectsAllZerosEvenWhenCheckDigitMatches() {
    assertFalse(Pis.isValid("00000000000"));
  }

  @Test
  void formatsWithMask() {
    assertEquals("123.45678.90-0", Pis.format("12345678900"));
  }

  @Test
  void generatesValidValues() {
    for (int i = 0; i < 200; i++) {
      assertTrue(Pis.isValid(Pis.generate()));
    }
  }
}
