package io.github.pietrobondioli.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class CnhTest {
  @Test
  void usesTheDscAdjustedSecondCheckDigit() {
    // The compilation's gold vector: its first check digit is 3, and the dsc step applies.
    assertTrue(Cnh.isValid("62472927637"));
    assertFalse(Cnh.isValid("62472927630"));
  }

  @Test
  void rejectsAllTheSameDigits() {
    assertFalse(Cnh.isValid("00000000000"));
    assertFalse(Cnh.isValid("11111111111"));
  }

  @Test
  void generatesValidValues() {
    for (int i = 0; i < 200; i++) {
      assertTrue(Cnh.isValid(Cnh.generate()));
    }
  }
}
