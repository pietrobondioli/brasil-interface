package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class CepTest {
  @Test
  void acceptsEightDigitsWithSeparatorsAndSpaces() {
    assertTrue(Cep.isValid("01311000"));
    assertTrue(Cep.isValid("01311-000"));
    assertTrue(Cep.isValid(" 01310 100 "));
    assertTrue(Cep.isValid("01310.100"));
  }

  @Test
  void rejectsOtherShapesWithoutRaising() {
    assertFalse(Cep.isValid(""));
    assertFalse(Cep.isValid("   "));
    assertFalse(Cep.isValid("1310100"));
    assertFalse(Cep.isValid("013101000"));
    assertFalse(Cep.isValid("01310/100"));
    assertFalse(Cep.isValid("01310-10a"));
    assertFalse(Cep.isValid("０１３１０１００"));
  }

  @Test
  void nullIsNotText() {
    assertFalse(Cep.isValid(null));
  }

  @Test
  void formatsWithTheMask() {
    assertEquals("01311-000", Cep.format("01311000"));
    assertEquals("01310-100", Cep.format(" 01310 100 "));
  }

  @Test
  void formatRaisesInvalidInputForWrongShape() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Cep.format("1310100"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("cep.format", error.getFunction());
  }

  @Test
  void theRuleIsTheFirstOneTheValueFails() {
    assertEquals("cep.R1", ruleOf(""));
    assertEquals("cep.R1", ruleOf("1310100"));
    assertEquals("cep.R1", ruleOf("01311-000" + " ".repeat(300)));
    assertEquals("cep.R2", ruleOf("01310/100"));
    assertEquals("cep.R3", ruleOf("01310-10a"));
    assertEquals("cep.R2", ruleOf("０１３１０１００"));
  }

  @Test
  void digitOnlyValuesOfTheWrongLengthBreakTheLengthRule() {
    assertEquals("cep.R1", ruleOf("0131000"));
    assertEquals("cep.R1", ruleOf("9131000"));
  }

  private static String ruleOf(String value) {
    return assertThrows(BrasilInterfaceException.class, () -> Cep.format(value)).getRule();
  }

  @Test
  void formatRaisesInvalidInputForNull() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Cep.format(null));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
  }

  @Test
  void generatesValidCanonicalValues() {
    for (int i = 0; i < 200; i++) {
      String cep = Cep.generate();
      assertTrue(cep.matches("[0-9]{8}"), cep);
      assertTrue(Cep.isValid(cep));
    }
  }

  @Test
  void generatesTheMaskedFormWhenAsked() {
    Cep.GenerateOptions options = Cep.GenerateOptions.builder().formatted(true).build();
    String cep = Cep.generate(options);
    assertTrue(cep.matches("[0-9]{5}-[0-9]{3}"), cep);
    assertTrue(Cep.isValid(cep));
  }

  @Test
  void generateWithDefaultOptionsIsCanonical() {
    String cep = Cep.generate(Cep.GenerateOptions.builder().build());
    assertTrue(cep.matches("[0-9]{8}"), cep);
  }

  @Test
  void nullOptionsMeanTheDefaults() {
    assertTrue(Cep.generate((Cep.GenerateOptions) null).matches("[0-9]{8}"));
  }

  @Test
  void parseGivesTheEightDigits() {
    assertEquals("01310100", Cep.parse(" 01310-100 "));
    assertEquals("01311000", Cep.parse("01311.000"));
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Cep.parse("1310100"));
    assertEquals("cep.parse", error.getFunction());
    assertEquals("cep.R1", error.getRule());
  }

  @Test
  void getStateGivesTheUfOfTheRange() {
    assertEquals("SP", Cep.getState("01310-100").uf());
  }

  @Test
  void getStateRaisesOutOfRangeBelowTheFirstRange() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Cep.getState("00999999"));
    assertEquals(ErrorKind.OUT_OF_RANGE, error.getKind());
    assertEquals("cep.R21", error.getRule());
  }

  @Test
  void getStateRaisesUnsupportedForRangeWithNoUf() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Cep.getState("01000500"));
    assertEquals(ErrorKind.UNSUPPORTED, error.getKind());
    assertEquals("cep.R20", error.getRule());
  }
}
