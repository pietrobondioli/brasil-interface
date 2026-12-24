package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class RgTest {
  private static final Rg.IsValidOptions NO_CHECK_DIGIT =
      Rg.IsValidOptions.builder().checkDigit(false).build();

  @Test
  void spCheckDigitOfTenIsX() {
    assertTrue(Rg.isValid("12.030.001-1", "SP"));
    assertTrue(Rg.isValid("120300011", "SP"));
    assertTrue(Rg.isValid("24.598.981-X", "SP"));
    assertTrue(Rg.isValid("24.598.981-x", "SP"));
    assertTrue(Rg.isValid("11.111.111-0", "SP"));
    assertFalse(Rg.isValid("24.598.981-1", "SP"));
    assertFalse(Rg.isValid("24.598.98X-1", "SP"));
  }

  @Test
  void rjChecksItsDigit() {
    assertTrue(Rg.isValid("2.799.811-1", "RJ"));
    assertTrue(Rg.isValid("27998111", "RJ"));
    assertTrue(Rg.isValid("1.234.567-4", "RJ"));
    assertFalse(Rg.isValid("2.799.811-2", "RJ"));
  }

  @Test
  void mgMayStartWithAnM() {
    assertTrue(Rg.isValid("M27998111", "MG"));
    assertTrue(Rg.isValid("m27998111", "MG"));
    assertTrue(Rg.isValid("27998111", "MG"));
    assertFalse(Rg.isValid("M2799811", "MG"));
    assertFalse(Rg.isValid("M27998112", "MG"));
  }

  @Test
  void otherUfsCheckTheShapeOnlyWhenCheckDigitIsOff() {
    assertTrue(Rg.isValid("1234567890", "RS", NO_CHECK_DIGIT));
    assertTrue(Rg.isValid("12-3", "RS", NO_CHECK_DIGIT));
    assertFalse(Rg.isValid("", "RS", NO_CHECK_DIGIT));
    assertFalse(Rg.isValid("12/3", "RS", NO_CHECK_DIGIT));
  }

  @Test
  void isValidNullOptionsMeanTheDefaults() {
    assertTrue(Rg.isValid("24.598.981-X", "SP", null));
    assertFalse(Rg.isValid("24.598.981-1", "SP", null));
    assertThrows(BrasilInterfaceException.class, () -> Rg.isValid("1234567890", "RS", null));
  }

  @Test
  void checkDigitOffOnSpRjAndMgChecksTheShapeOnly() {
    assertTrue(Rg.isValid("12.030.001-2", "SP", NO_CHECK_DIGIT));
    assertTrue(Rg.isValid("2.799.811-2", "RJ", NO_CHECK_DIGIT));
    assertTrue(Rg.isValid("M27998112", "MG", NO_CHECK_DIGIT));
    assertFalse(Rg.isValid("M2799811", "MG", NO_CHECK_DIGIT));
  }

  @Test
  void unsupportedUfWithCheckDigitRaisesWhateverTheValue() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Rg.isValid("", "RS"));
    assertEquals(ErrorKind.UNSUPPORTED, error.getKind());
    assertEquals("rg.R9", error.getRule());
    assertEquals("rg.isValid", error.getFunction());
  }

  @Test
  void unknownOrMissingUfIsInvalidArgumentWithTheUfRule() {
    assertEquals("C-NORM-9", argumentRule(() -> Rg.isValid("12.030.001-1", "XX")));
    assertEquals("C-NORM-9", argumentRule(() -> Rg.isValid("12.030.001-1", null)));
    assertEquals(
        "uf",
        assertThrows(BrasilInterfaceException.class, () -> Rg.isValid("", null))
            .getField()
            .orElseThrow());
  }

  @Test
  void nullAndEmptyValuesAreNotRgs() {
    assertFalse(Rg.isValid(null, "SP"));
    assertFalse(Rg.isValid("", "SP"));
    assertFalse(Rg.isValid(null, "RS", NO_CHECK_DIGIT));
  }

  @Test
  void normalisesTheUfAndTheValue() {
    assertTrue(Rg.isValid(" 12.030.001-1 ", "SP"));
    assertTrue(Rg.isValid("12.030.001-1", " sp "));
  }

  @Test
  void formatsEachUfWithItsMask() {
    assertEquals("12.030.001-1", Rg.format("120300011", "SP"));
    assertEquals("12.030.001-1", Rg.format(" 12.030.001-1 ", " sp "));
    assertEquals("24.598.981-X", Rg.format("24.598.981-x", "SP"));
    assertEquals("2.799.811-1", Rg.format("27998111", "RJ"));
    assertEquals("M27998111", Rg.format("27998111", "MG"));
    assertEquals("1234567890", Rg.format("1234567890", "RS"));
  }

  @Test
  void formatWithoutCheckingTheCheckDigit() {
    assertEquals("12.030.001-2", Rg.format("12.030.001-2", "SP"));
  }

  @Test
  void parseReturnsTheCanonicalValue() {
    assertEquals("120300011", Rg.parse("12.030.001-1", "SP"));
    assertEquals("M27998111", Rg.parse("27998111", "MG"));
    assertEquals("M27998111", Rg.parse("m27998111", "MG"));
    assertEquals("27998111", Rg.parse("2.799.811-1", "RJ"));
    assertEquals("1234567890", Rg.parse("1234567890", "RS"));
  }

  @Test
  void theRuleIsTheFirstOneTheValueFails() {
    assertEquals("rg.R2", formatRuleOf("24.598.98X-1", "SP"));
    assertEquals("rg.R2", formatRuleOf("", "SP"));
    assertEquals("rg.R4", formatRuleOf("2.799.811", "RJ"));
    assertEquals("rg.R6", formatRuleOf("M2799811", "MG"));
    assertEquals("rg.R8", formatRuleOf("", "RS"));
    assertEquals("rg.R8", formatRuleOf("ab-$", "RS"));
    assertEquals("rg.R8", formatRuleOf("1".repeat(257), "RS"));
  }

  @Test
  void parseRaisesInvalidInputForWrongValue() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Rg.parse("", "MG"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("rg.parse", error.getFunction());
    assertEquals("rg.R6", error.getRule());
  }

  @Test
  void formatAndParseRaiseInvalidArgumentForAnUnknownUf() {
    assertEquals("C-NORM-9", argumentRule(() -> Rg.format("12030001", "XX")));
    assertEquals("C-NORM-9", argumentRule(() -> Rg.parse("12030001", null)));
  }

  @Test
  void generatesAnSpRjOrMgValueWithItsCheckDigit() {
    for (int i = 0; i < 300; i++) {
      String rg = Rg.generate();
      assertTrue(rg.matches("^([0-9]{8}[0-9X]|[0-9]{8}|M[0-9]{8})$"), rg);
      assertTrue(Rg.isValid(rg, rg.startsWith("M") ? "MG" : rg.length() == 9 ? "SP" : "RJ"), rg);
    }
  }

  @Test
  void generatesTheUfGivenWithItsCheckDigit() {
    for (int i = 0; i < 200; i++) {
      String sp = Rg.generate(generateOptions("SP", false));
      assertTrue(sp.matches("^[0-9]{8}[0-9X]$"), sp);
      assertTrue(Rg.isValid(sp, "SP"), sp);
      String rj = Rg.generate(generateOptions("RJ", false));
      assertTrue(rj.matches("^[0-9]{8}$"), rj);
      assertTrue(Rg.isValid(rj, "RJ"), rj);
      String mg = Rg.generate(generateOptions("MG", false));
      assertTrue(mg.matches("^M[0-9]{8}$"), mg);
      assertTrue(Rg.isValid(mg, "MG"), mg);
    }
  }

  @Test
  void generatesTheMaskedFormWhenAsked() {
    String sp = Rg.generate(generateOptions("SP", true));
    assertTrue(sp.matches("^[0-9]{2}\\.[0-9]{3}\\.[0-9]{3}-[0-9X]$"), sp);
    assertTrue(Rg.isValid(sp, "SP"), sp);
    String rj = Rg.generate(generateOptions("RJ", true));
    assertTrue(rj.matches("^[0-9]\\.[0-9]{3}\\.[0-9]{3}-[0-9]$"), rj);
    assertTrue(Rg.isValid(rj, "RJ"), rj);
    String mg = Rg.generate(generateOptions("MG", true));
    assertTrue(mg.matches("^M[0-9]{8}$"), mg);
  }

  @Test
  void generateRaisesUnsupportedForAnotherUf() {
    BrasilInterfaceException error =
        assertThrows(
            BrasilInterfaceException.class, () -> Rg.generate(generateOptions("RS", false)));
    assertEquals(ErrorKind.UNSUPPORTED, error.getKind());
    assertEquals("rg.R10", error.getRule());
  }

  @Test
  void generateRaisesInvalidArgumentForAnUnknownUf() {
    assertEquals("C-NORM-9", argumentRule(() -> Rg.generate(generateOptions("XX", false))));
  }

  @Test
  void nullOptionsMeanTheDefaults() {
    assertTrue(
        Rg.generate((Rg.GenerateOptions) null).matches("^([0-9]{8}[0-9X]|[0-9]{8}|M[0-9]{8})$"));
  }

  private static Rg.GenerateOptions generateOptions(String uf, boolean formatted) {
    return Rg.GenerateOptions.builder().uf(uf).formatted(formatted).build();
  }

  private static String formatRuleOf(String value, String uf) {
    return assertThrows(BrasilInterfaceException.class, () -> Rg.format(value, uf)).getRule();
  }

  private static String argumentRule(org.junit.jupiter.api.function.Executable call) {
    BrasilInterfaceException error = assertThrows(BrasilInterfaceException.class, call);
    assertEquals(ErrorKind.INVALID_ARGUMENT, error.getKind());
    return error.getRule();
  }
}
