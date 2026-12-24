package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.security.SecureRandom;
import java.util.function.BiFunction;
import java.util.function.Function;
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
  void wrongCheckDigitNamesItsKindAndRule() {
    BrasilInterfaceException first =
        assertThrows(BrasilInterfaceException.class, () -> VoterId.getInfo("102345670398"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, first.getKind());
    assertEquals("voterId.R5", first.getRule());
    BrasilInterfaceException second =
        assertThrows(BrasilInterfaceException.class, () -> VoterId.getInfo("102345670389"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, second.getKind());
    assertEquals("voterId.R6", second.getRule());
  }

  @Test
  void generatesValuesThatAreValidInStrictMode() {
    VoterId.IsValidOptions strict = VoterId.IsValidOptions.builder().mode(Mode.STRICT).build();
    for (int i = 0; i < 200; i++) {
      assertTrue(VoterId.isValid(VoterId.generate(), strict));
    }
  }

  @Test
  void nullOptionsMeanTheDefaults() {
    BiFunction<String, VoterId.IsValidOptions, Boolean> isValid = VoterId::isValid;
    assertTrue(isValid.apply("100000010108", null));
    Function<Mode, VoterId.IsValidOptions.Builder> mode = VoterId.IsValidOptions.builder()::mode;
    assertTrue(VoterId.isValid("100000010108", mode.apply(null).build()));
  }

  @Test
  void permissiveAcceptsBothDigitsForRemainderZeroInUf01And02() {
    assertTrue(VoterId.isValid("000000000108"));
    assertTrue(VoterId.isValid("000000000116"));
    assertTrue(VoterId.isValid("000000000205"));
    assertTrue(VoterId.isValid("000000000213"));
    assertFalse(VoterId.isValid("000000000128"));
  }

  @Test
  void strictAcceptsOnlyOneForRemainderZeroInUf01And02() {
    VoterId.IsValidOptions strict = VoterId.IsValidOptions.builder().mode(Mode.STRICT).build();
    assertFalse(VoterId.isValid("000000000108", strict));
    assertTrue(VoterId.isValid("000000000116", strict));
    assertTrue(VoterId.isValid("000000000213", strict));
  }

  @Test
  void remainderZeroInOtherUfsAcceptsOnlyZero() {
    assertTrue(VoterId.isValid("000000000302"));
    assertFalse(VoterId.isValid("000000000312"));
  }

  @Test
  void remainderTenAcceptsOnlyZero() {
    assertTrue(VoterId.isValid("000000060108"));
    assertFalse(VoterId.isValid("000000060118"));
  }

  @Test
  void generateChoosesTheStrictDigitForEachRemainder() {
    assertEquals("000000000116", generateWith(0, 0, 0, 0, 0, 0, 0, 0, 0));
    assertEquals("000000000213", generateWith(1, 0, 0, 0, 0, 0, 0, 0, 0));
    assertEquals("000000000302", generateWith(2, 0, 0, 0, 0, 0, 0, 0, 0));
    assertEquals("000000060108", generateWith(0, 0, 0, 0, 0, 0, 0, 0, 6));
  }

  /** The voter ID generate() makes when the random source returns {@code script} in order. */
  private static String generateWith(int... script) {
    Digits.source = new ScriptedRandom(script);
    try {
      return VoterId.generate();
    } finally {
      Digits.source = new SecureRandom();
    }
  }
}
