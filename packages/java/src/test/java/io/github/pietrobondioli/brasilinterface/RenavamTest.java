package io.github.pietrobondioli.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class RenavamTest {
  @Test
  void padsTheNineDigitHistoricalCode() {
    // 123456789 is read as 00123456789.
    assertTrue(Renavam.isValid("123456789"));
    assertFalse(Renavam.isValid("639777911"));
  }

  @Test
  void rejectsOtherLengths() {
    assertFalse(Renavam.isValid("6397779110"));
    assertFalse(Renavam.isValid("639777911044"));
  }

  @Test
  void generatesValidElevenDigitValues() {
    for (int i = 0; i < 200; i++) {
      String value = Renavam.generate();
      assertTrue(value.matches("[0-9]{11}"));
      assertTrue(Renavam.isValid(value));
    }
  }
}
