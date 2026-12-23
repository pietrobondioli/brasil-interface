package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.function.Function;
import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;

class LegalProcessTest {
  private static final Pattern PLAIN = Pattern.compile("[0-9]{20}");
  private static final Pattern MASKED =
      Pattern.compile("[0-9]{7}-[0-9]{2}\\.[0-9]{4}\\.[0-9]\\.[0-9]{2}\\.[0-9]{4}");

  @Test
  void answersFalseForNullAndNeverThrows() {
    assertFalse(LegalProcess.isValid(null));
    assertFalse(LegalProcess.isValid(""));
    assertFalse(LegalProcess.isValid("0".repeat(257)));
  }

  @Test
  void acceptsTheAlternativeCheckDigitsOfRemainderZeroAndOne() {
    assertTrue(LegalProcess.isValid("0000073-01.2025.8.26.0000"));
    assertTrue(LegalProcess.isValid("0000086-00.2025.8.26.0000"));
    assertTrue(LegalProcess.isValid("0000060-99.2025.8.26.0000"));
  }

  @Test
  void acceptsSeparatorsAndRejectsSlash() {
    assertTrue(LegalProcess.isValid(" 0122386-69.2025.1.00.0000 "));
    assertTrue(LegalProcess.isValid("01223866920251000000"));
    assertFalse(LegalProcess.isValid("0122386/69.2025.1.00.0000"));
  }

  @Test
  void rejectsWrongCheckDigit() {
    assertFalse(LegalProcess.isValid("0122386-70.2025.1.00.0000"));
  }

  @Test
  void formatUsesTheMaskAndChecksOnlyTheShape() {
    assertEquals("0122386-69.2025.1.00.0000", LegalProcess.format("01223866920251000000"));
    assertEquals("0000100-15.2008.4.03.0000", LegalProcess.format("00001001520084030000"));
  }

  @Test
  void formatNamesR1ForAnyShapeError() {
    BrasilInterfaceException e =
        assertThrows(
            BrasilInterfaceException.class, () -> LegalProcess.format("0122386-69.2025.1.00.000"));
    assertEquals(ErrorKind.INVALID_INPUT, e.getKind());
    assertEquals("legalProcess.format", e.getFunction());
    assertEquals("legalProcess.R1", e.getRule());
    assertTrue(String.valueOf(e.getMessage()).startsWith("legalProcess.format: "));
    assertThrows(BrasilInterfaceException.class, () -> LegalProcess.format(null));
  }

  @Test
  void generatesNumbersThatPassIsValidInBothForms() {
    for (int i = 0; i < 500; i++) {
      String plain = LegalProcess.generate();
      assertTrue(PLAIN.matcher(plain).matches(), plain);
      assertTrue(LegalProcess.isValid(plain), plain);
      String masked =
          LegalProcess.generate(LegalProcess.GenerateOptions.builder().formatted(true).build());
      assertTrue(MASKED.matcher(masked).matches(), masked);
      assertTrue(LegalProcess.isValid(masked), masked);
    }
  }

  @Test
  void nullOptionsMeanTheDefaults() {
    Function<LegalProcess.GenerateOptions, String> generate = LegalProcess::generate;
    assertTrue(PLAIN.matcher(generate.apply(null)).matches());
  }

  @Test
  void parseReturnsTheCanonicalDigitsWithoutCheckingThem() {
    assertEquals("01223866920251000000", LegalProcess.parse("0122386-69.2025.1.00.0000"));
    assertEquals("01223860020251000000", LegalProcess.parse("0122386-00.2025.1.00.0000"));
    assertEquals("00001003420089210000", LegalProcess.parse("0000100-34.2008.9.21.0000"));
  }

  @Test
  void parseChecksTheShapeNamingR1() {
    BrasilInterfaceException e =
        assertThrows(
            BrasilInterfaceException.class, () -> LegalProcess.parse("0122386-69.2025.1.00.000"));
    assertEquals(ErrorKind.INVALID_INPUT, e.getKind());
    assertEquals("legalProcess.parse", e.getFunction());
    assertEquals("legalProcess.R1", e.getRule());
  }

  @Test
  void getInfoSplitsTheNumberKeepingLeadingZeros() {
    assertEquals(
        new LegalProcess.LegalProcessInfo("0122386", "69", "2025", "1", "00", "0000"),
        LegalProcess.getInfo("0122386-69.2025.1.00.0000"));
    assertEquals("0000100", LegalProcess.getInfo("0000100-34.2008.9.21.0000").sequence());
  }

  @Test
  void getInfoNamesR4WhenModNinetySevenFails() {
    BrasilInterfaceException e =
        assertThrows(
            BrasilInterfaceException.class,
            () -> LegalProcess.getInfo("0122386-00.2025.1.00.0000"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, e.getKind());
    assertEquals("legalProcess.getInfo", e.getFunction());
    assertEquals("legalProcess.R4", e.getRule());
  }

  @Test
  void getInfoChecksTheShapeBeforeTheCheckDigits() {
    BrasilInterfaceException e =
        assertThrows(
            BrasilInterfaceException.class, () -> LegalProcess.getInfo("0122386-00.2025.1.00.000"));
    assertEquals(ErrorKind.INVALID_INPUT, e.getKind());
    assertEquals("legalProcess.R1", e.getRule());
  }
}
