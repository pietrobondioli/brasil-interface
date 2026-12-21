package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.security.SecureRandom;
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

  @Test
  void generateRedrawsAllTheSameDigits() {
    Digits.source = new ScriptedRandom(0, 0, 0, 0, 0, 0, 0, 0, 0);
    try {
      assertTrue(Cnh.isValid(Cnh.generate()));
    } finally {
      Digits.source = new SecureRandom();
    }
  }
}
