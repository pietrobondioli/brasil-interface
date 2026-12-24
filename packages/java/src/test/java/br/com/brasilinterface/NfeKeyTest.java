package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.jspecify.annotations.Nullable;
import org.junit.jupiter.api.Test;

class NfeKeyTest {
  private static final String VALID = "35260747300005000101550010000000011000000013";
  private static final String SPACED = "3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0013";
  private static final String ALNUM = "35260712ABC34501DE35550010000000011100000008";
  private static final String ALNUM_LOWER = "35260712abc34501de35550010000000011100000008";
  private static final String CPF_ISSUER = "35260700060000000060550010000000011100000007";

  @Test
  void acceptsValidKeysWithSpacesLowerCaseLettersAndCpfIssuer() {
    assertTrue(NfeKey.isValid(VALID));
    assertTrue(NfeKey.isValid(SPACED));
    assertTrue(NfeKey.isValid("  " + VALID + " "));
    assertTrue(NfeKey.isValid(ALNUM));
    assertTrue(NfeKey.isValid(ALNUM_LOWER));
    assertTrue(NfeKey.isValid(CPF_ISSUER));
  }

  @Test
  void rejectsWrongCheckDigitWithoutRaising() {
    assertFalse(NfeKey.isValid("35260747300005000101550010000000011000000014"));
  }

  @Test
  void rejectsOtherShapesWithoutRaising() {
    assertFalse(NfeKey.isValid(""));
    assertFalse(NfeKey.isValid("   "));
    assertFalse(NfeKey.isValid("3526074730000500010155001000000001100000001"));
    assertFalse(NfeKey.isValid("3526-0747300005000101550010000000011000000013"));
    assertFalse(NfeKey.isValid("A5260747300005000101550010000000011000000013"));
    assertFalse(NfeKey.isValid("１5260747300005000101550010000000011000000013"));
    assertFalse(NfeKey.isValid("1".repeat(257)));
  }

  @Test
  void nullIsNotText() {
    assertFalse(NfeKey.isValid(null));
  }

  @Test
  void formatGroupsTheCharactersInFoursWithoutCheckingTheCheckDigit() {
    assertEquals(SPACED, NfeKey.format(VALID));
    assertEquals(NfeKey.format(ALNUM), NfeKey.format(ALNUM_LOWER));
    assertEquals(
        SPACED.replace("0013", "0014"),
        NfeKey.format("35260747300005000101550010000000011000000014"));
  }

  @Test
  void parseReturnsTheCanonicalFormWithoutCheckingTheCheckDigit() {
    assertEquals(VALID, NfeKey.parse(SPACED));
    assertEquals(ALNUM, NfeKey.parse("35260712abc34501de35550010000000011100000008"));
    assertEquals(
        "35260747300005000101550010000000011000000014",
        NfeKey.parse("35260747300005000101550010000000011000000014"));
  }

  @Test
  void formatAndParseRaiseInvalidInputWithTheRuleOfTheFailedCheck() {
    assertEquals("nfeKey.R1", ruleOf("3526074730000500010155001000000001100000001"));
    assertEquals("nfeKey.R1", ruleOf(""));
    assertEquals("nfeKey.R1", ruleOf("   "));
    assertEquals("nfeKey.R1", ruleOf("1".repeat(257)));
    assertEquals("nfeKey.R1", ruleOf(null));
    assertEquals("nfeKey.R2", ruleOf("3526-0747300005000101550010000000011000000013"));
    assertEquals("nfeKey.R2", ruleOf("3526\t0747300005000101550010000000011000000013"));
    assertEquals("nfeKey.R4", ruleOf("A5260747300005000101550010000000011000000013"));
    assertEquals("nfeKey.R2", ruleOf("é5260747300005000101550010000000011000000013"));
    assertEquals("nfeKey.R2", ruleOf("１5260747300005000101550010000000011000000013"));
    assertEquals("nfeKey.R4", ruleOf(VALID.substring(0, 43) + "X"));
    assertEquals("nfeKey.R1", ruleOf(VALID + "0"));
  }

  @Test
  void formatRaisesInvalidInputForNullWithTheFunctionName() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> NfeKey.format(null));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("nfeKey.format", error.getFunction());
  }

  @Test
  void getInfoReturnsFieldsOfValidKey() {
    assertEquals(
        new NfeKey.NfeKeyInfo(
            "35", "2026-07", "47300005000101", "55", "001", "000000001", "1", "00000001", "3"),
        NfeKey.getInfo(SPACED));
    assertEquals(
        new NfeKey.NfeKeyInfo(
            "35", "2026-07", "12ABC34501DE35", "55", "001", "000000001", "1", "10000000", "8"),
        NfeKey.getInfo(ALNUM_LOWER));
  }

  @Test
  void getInfoRaisesInvalidCheckDigitWithTheRuleOfR5() {
    BrasilInterfaceException error =
        assertThrows(
            BrasilInterfaceException.class,
            () -> NfeKey.getInfo("35260747300005000101550010000000011000000014"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, error.getKind());
    assertEquals("nfeKey.getInfo", error.getFunction());
    assertEquals("nfeKey.R5", error.getRule());
  }

  @Test
  void getInfoRaisesInvalidInputForWrongShape() {
    BrasilInterfaceException error =
        assertThrows(
            BrasilInterfaceException.class, () -> NfeKey.getInfo("3526074730000500010155001"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("nfeKey.getInfo", error.getFunction());
    assertEquals("nfeKey.R1", error.getRule());
    assertTrue(error.getField().isEmpty());
  }

  private static String ruleOf(@Nullable String value) {
    return assertThrows(BrasilInterfaceException.class, () -> NfeKey.parse(value)).getRule();
  }
}
