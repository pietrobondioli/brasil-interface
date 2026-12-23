package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.function.Function;
import org.junit.jupiter.api.Test;

class LicensePlateTest {
  @Test
  void acceptsBothFormatsWithSeparatorsSpacesAndCase() {
    assertTrue(LicensePlate.isValid("ABC1D23"));
    assertTrue(LicensePlate.isValid("ABC1234"));
    assertTrue(LicensePlate.isValid("ABC-1234"));
    assertTrue(LicensePlate.isValid("ABC 1234"));
    assertTrue(LicensePlate.isValid("abc1d23"));
    assertTrue(LicensePlate.isValid(" ABC1D23 "));
  }

  @Test
  void rejectsOtherShapesWithoutRaising() {
    assertFalse(LicensePlate.isValid(""));
    assertFalse(LicensePlate.isValid("   "));
    assertFalse(LicensePlate.isValid("AB1C234"));
    assertFalse(LicensePlate.isValid("ABC1DE3"));
    assertFalse(LicensePlate.isValid("ABC123"));
    assertFalse(LicensePlate.isValid("ABC12345"));
    assertFalse(LicensePlate.isValid("ABC.1234"));
    assertFalse(LicensePlate.isValid("ABC1Ç23"));
    assertFalse(LicensePlate.isValid("ABC١D23"));
  }

  @Test
  void nullIsNotText() {
    assertFalse(LicensePlate.isValid(null));
  }

  @Test
  void formatsEachFormatWithItsMask() {
    assertEquals("ABC1D23", LicensePlate.format("abc1d23"));
    assertEquals("ABC-1234", LicensePlate.format("ABC 1234"));
    assertEquals("ABC-1234", LicensePlate.format("ABC-1234"));
  }

  @Test
  void formatRaisesInvalidInputForWrongShape() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> LicensePlate.format("ABC123"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("licensePlate.format", error.getFunction());
  }

  @Test
  void theRuleIsTheFirstOneTheValueFails() {
    assertEquals("licensePlate.R1", ruleOf(LicensePlate::format, ""));
    assertEquals("licensePlate.R1", ruleOf(LicensePlate::format, "ABC123"));
    assertEquals("licensePlate.R1", ruleOf(LicensePlate::format, "ABC12345"));
    assertEquals("licensePlate.R1", ruleOf(LicensePlate::format, "ABC1D23" + " ".repeat(300)));
    assertEquals("licensePlate.R2", ruleOf(LicensePlate::format, "ABC/1234"));
    assertEquals("licensePlate.R2", ruleOf(LicensePlate::format, "ABÇ!D23"));
    assertEquals("licensePlate.R3", ruleOf(LicensePlate::format, "ABC1Ç23"));
    // Superscript two, one half and Roman numeral twelve are numbers, so R3 not R2.
    assertEquals("licensePlate.R3", ruleOf(LicensePlate::format, "ABC1D2²"));
    assertEquals("licensePlate.R3", ruleOf(LicensePlate::format, "ABC1D2½"));
    assertEquals("licensePlate.R3", ruleOf(LicensePlate::format, "ABC1D2Ⅻ"));
    assertEquals("licensePlate.R4", ruleOf(LicensePlate::format, "ABC1DE3"));
    assertEquals("licensePlate.R4", ruleOf(LicensePlate::format, "AB1C234"));
  }

  @Test
  void parseReturnsTheCanonicalPlateWithoutMask() {
    assertEquals("ABC1D23", LicensePlate.parse("abc-1d23"));
    assertEquals("ABC1234", LicensePlate.parse("ABC 1234"));
    assertEquals("ABC1D23", LicensePlate.parse(" ABC1D23 "));
  }

  @Test
  void parseNamesTheFailingRule() {
    assertEquals("licensePlate.R2", ruleOf(LicensePlate::parse, "ABÇ!D23"));
    assertEquals("licensePlate.R2", ruleOf(LicensePlate::parse, "ABC/1234"));
    assertEquals("licensePlate.R3", ruleOf(LicensePlate::parse, "ABC1Ç23"));
    assertEquals("licensePlate.R1", ruleOf(LicensePlate::parse, "ABC123"));
    assertEquals("licensePlate.R4", ruleOf(LicensePlate::parse, "ABC1DE3"));
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> LicensePlate.parse("ABC123"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("licensePlate.parse", error.getFunction());
  }

  private static String ruleOf(Function<String, ?> call, String value) {
    return assertThrows(BrasilInterfaceException.class, () -> call.apply(value)).getRule();
  }

  @Test
  void formatRaisesInvalidInputForNull() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> LicensePlate.format(null));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
  }

  @Test
  void getFormatNamesFormatOfValidPlate() {
    assertEquals("mercosul", LicensePlate.getFormat("ABC1D23").format());
    assertEquals("mercosul", LicensePlate.getFormat("abc1d23").format());
    assertEquals("legacy", LicensePlate.getFormat("ABC-1234").format());
  }

  @Test
  void getFormatRaisesInvalidInputForAnInvalidPlate() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> LicensePlate.getFormat("ABC1DE3"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("licensePlate.getFormat", error.getFunction());
    assertEquals("licensePlate.R4", error.getRule());
  }

  @Test
  void convertsTheSecondDigitOfAnOldPlateToItsLetter() {
    assertEquals("ABC1C34", LicensePlate.convertToMercosul("ABC1234"));
    assertEquals("ABC1C34", LicensePlate.convertToMercosul("ABC-1234"));
    assertEquals("ABC1A34", LicensePlate.convertToMercosul("ABC1034"));
    assertEquals("ABC1J34", LicensePlate.convertToMercosul("ABC1934"));
    for (int digit = 0; digit <= 9; digit++) {
      String letter = String.valueOf((char) ('A' + digit));
      assertEquals("ABC1" + letter + "34", LicensePlate.convertToMercosul("ABC1" + digit + "34"));
    }
  }

  @Test
  void mercosulPlateConvertsToItself() {
    assertEquals("ABC1D23", LicensePlate.convertToMercosul("ABC1D23"));
    assertEquals("ABC1D23", LicensePlate.convertToMercosul("abc1d23"));
  }

  @Test
  void convertRaisesInvalidInputForWrongLength() {
    BrasilInterfaceException error =
        assertThrows(
            BrasilInterfaceException.class, () -> LicensePlate.convertToMercosul("ABC123"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("licensePlate.convertToMercosul", error.getFunction());
    assertEquals("licensePlate.R1", error.getRule());
  }

  @Test
  void generatesMercosulPlatesByDefault() {
    for (int i = 0; i < 200; i++) {
      String plate = LicensePlate.generate();
      assertTrue(plate.matches("[A-Z]{3}[0-9][A-Z][0-9]{2}"), plate);
      assertTrue(LicensePlate.isValid(plate));
    }
  }

  @Test
  void generatesOldPlatesWhenAsked() {
    LicensePlate.GenerateOptions options =
        LicensePlate.GenerateOptions.builder().plateFormat(PlateFormat.LEGACY).build();
    for (int i = 0; i < 200; i++) {
      String plate = LicensePlate.generate(options);
      assertTrue(plate.matches("[A-Z]{3}[0-9]{4}"), plate);
      assertTrue(LicensePlate.isValid(plate));
    }
  }

  @Test
  void generatesTheMaskOfTheChosenFormat() {
    LicensePlate.GenerateOptions legacy =
        LicensePlate.GenerateOptions.builder()
            .formatted(true)
            .plateFormat(PlateFormat.LEGACY)
            .build();
    assertTrue(LicensePlate.generate(legacy).matches("[A-Z]{3}-[0-9]{4}"));
    LicensePlate.GenerateOptions mercosul =
        LicensePlate.GenerateOptions.builder().formatted(true).build();
    assertTrue(LicensePlate.generate(mercosul).matches("[A-Z]{3}[0-9][A-Z][0-9]{2}"));
  }

  @Test
  void nullOptionsMeanTheDefaults() {
    assertTrue(
        LicensePlate.generate((LicensePlate.GenerateOptions) null)
            .matches("[A-Z]{3}[0-9][A-Z][0-9]{2}"));
  }
}
