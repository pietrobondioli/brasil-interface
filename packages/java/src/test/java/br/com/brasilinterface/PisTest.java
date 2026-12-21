package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.security.SecureRandom;
import java.util.function.Function;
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

  @Test
  void nullOptionsMeanTheDefaults() {
    Function<Pis.GenerateOptions, String> generate = Pis::generate;
    assertTrue(Pis.isValid(generate.apply(null)));
  }

  @Test
  void generateRedrawsAllZeros() {
    Digits.source = new ScriptedRandom(0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
    try {
      assertTrue(Pis.isValid(Pis.generate()));
    } finally {
      Digits.source = new SecureRandom();
    }
  }
}
