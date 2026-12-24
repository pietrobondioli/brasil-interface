package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;
import org.junit.jupiter.api.Test;

class SuframaTest {
  private static final Pattern NINE_DIGITS = Pattern.compile("[0-9]{9}");

  @Test
  void acceptsTheWorkedExamplesOfTheCheckDigit() {
    assertTrue(Suframa.isValid("200123459"));
    assertTrue(Suframa.isValid("010234560"));
    assertTrue(Suframa.isValid("600100235"));
  }

  @Test
  void padsAnEightDigitValueAndTrimsTheEnds() {
    assertTrue(Suframa.isValid("10234560"));
    assertTrue(Suframa.isValid(" 200123459\n"));
    assertFalse(Suframa.isValid("12345678"));
  }

  @Test
  void rejectsWrongCheckDigitZeroZeroPrefixOrWrongLength() {
    assertFalse(Suframa.isValid("200123450"));
    assertFalse(Suframa.isValid("001234560"));
    assertFalse(Suframa.isValid("1234567890"));
    assertFalse(Suframa.isValid(""));
  }

  @Test
  void refusesSeparatorOrInnerSpace() {
    assertFalse(Suframa.isValid("20.012.345-9"));
    assertFalse(Suframa.isValid("200 123 459"));
  }

  @Test
  void nullIsNotText() {
    assertFalse(Suframa.isValid(null));
  }

  @Test
  void formatAndParseGiveTheNineDigitFormWithoutCheckingTheCheckDigit() {
    assertEquals("012345678", Suframa.format("12345678"));
    assertEquals("012345678", Suframa.parse("12345678"));
    assertEquals("200123450", Suframa.format("200123450"));
    assertEquals(
        "suframa.R4",
        assertThrows(BrasilInterfaceException.class, () -> Suframa.format("001234560")).getRule());
    assertEquals(
        "suframa.R4",
        assertThrows(BrasilInterfaceException.class, () -> Suframa.parse("001234560")).getRule());
  }

  @Test
  void symbolGivesRuleTwoLetterOrLengthGivesRuleOne() {
    assertEquals("suframa.R2", ruleOf("20.012.345-9"));
    assertEquals("suframa.R2", ruleOf("2001234 59"));
    assertEquals("suframa.R1", ruleOf("12345678A"));
    assertEquals("suframa.R2", ruleOf("١٢٣٤٥٦٧٨"));
    assertEquals("suframa.R1", ruleOf("1234567890"));
    assertEquals("suframa.R1", ruleOf(""));
    assertEquals("suframa.R1", ruleOf("1".repeat(257)));
    assertEquals(ErrorKind.INVALID_INPUT, kindOf(null));
    assertEquals("suframa.R1", ruleOf(null));
  }

  @Test
  void generatesValidValuesWithNoZeroZeroPrefix() {
    for (int i = 0; i < 200; i++) {
      String v = Suframa.generate();
      assertTrue(NINE_DIGITS.matcher(v).matches());
      assertFalse(v.startsWith("00"));
      assertTrue(Suframa.isValid(v));
    }
  }

  private static String ruleOf(@Nullable String value) {
    return assertThrows(BrasilInterfaceException.class, () -> Suframa.format(value)).getRule();
  }

  private static ErrorKind kindOf(@Nullable String value) {
    return assertThrows(BrasilInterfaceException.class, () -> Suframa.parse(value)).getKind();
  }
}
