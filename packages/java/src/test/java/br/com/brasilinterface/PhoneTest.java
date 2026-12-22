package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.function.Function;
import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;

class PhoneTest {
  private static final Pattern MOBILE_PLAIN = Pattern.compile("[1-9]{2}9[0-9]{8}");
  private static final Pattern MOBILE_MASKED = Pattern.compile("[1-9]{2} 9[0-9]{4}-[0-9]{4}");

  @Test
  void answersFalseForNullAndNeverThrows() {
    assertFalse(Phone.isValid(null));
    assertFalse(Phone.isValid(""));
    assertFalse(Phone.isValid("1".repeat(257)));
  }

  @Test
  void acceptsFixedAndMobileNumbersWithSeparators() {
    assertTrue(Phone.isValid("11 3333-3333"));
    assertTrue(Phone.isValid("11 99999-9999"));
    assertTrue(Phone.isValid("(11) 99999-9999"));
    assertTrue(Phone.isValid("11-99999-9999"));
    assertTrue(Phone.isValid("12 99999-9999"));
  }

  @Test
  void rejectsUnknownDddOrWrongSubscriber() {
    assertFalse(Phone.isValid("10 99999-9999"));
    assertFalse(Phone.isValid("11 66666-6666"));
    assertFalse(Phone.isValid("11 1333-3333"));
    assertFalse(Phone.isValid("1199999999"));
  }

  @Test
  void plusIsNeverSeparator() {
    assertFalse(Phone.isValid("+55 11 99999-9999"));
    assertFalse(Phone.isValid("+1 (2)99999-9999"));
    assertEquals(
        "11 99999-9999", Phone.format(Phone.removeInternationalDialingCode("+55 11 99999-9999")));
  }

  @Test
  void formatUsesTheFixedAndMobileMasks() {
    assertEquals("11 3333-3333", Phone.format("1133333333"));
    assertEquals("11 99999-9999", Phone.format("(11) 99999-9999"));
  }

  @Test
  void formatRejectsPlusSignWithR2() {
    assertRule(() -> Phone.format("+55 11 99999-9999"), "phone.format", "phone.R2");
  }

  @Test
  void formatNamesR1ForAnyOtherShapeError() {
    assertRule(() -> Phone.format("1133333"), "phone.format", "phone.R1");
    assertRule(() -> Phone.format(null), "phone.format", "phone.R1");
    assertRule(() -> Phone.format("1133333333" + (char) 0x0660), "phone.format", "phone.R1");
  }

  @Test
  void formatRejectsMobileSubscriberWithR4() {
    assertRule(() -> Phone.format("11 66666-6666"), "phone.format", "phone.R4");
  }

  @Test
  void formatRejectsFixedSubscriberWithR5() {
    assertRule(() -> Phone.format("1199999999"), "phone.format", "phone.R5");
  }

  @Test
  void formatErrorsAreInvalidInput() {
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> Phone.format(null));
    assertEquals(ErrorKind.INVALID_INPUT, e.getKind());
    assertTrue(String.valueOf(e.getMessage()).startsWith("phone.format: "));
  }

  @Test
  void removesTheDialingCodeAndKeepsSeparators() {
    assertEquals("(11) 99999-9999", Phone.removeInternationalDialingCode("+55 (11) 99999-9999"));
    assertEquals("11 99999-9999", Phone.removeInternationalDialingCode("+5511 99999-9999"));
  }

  @Test
  void leavesOtherValuesTrimmedAndUnchanged() {
    assertEquals("55 3333-3333", Phone.removeInternationalDialingCode(" 55 3333-3333 "));
    assertEquals("11 99999-9999", Phone.removeInternationalDialingCode("11 99999-9999"));
  }

  @Test
  void removeNamesR9WhenNothingIsLeft() {
    assertRule(
        () -> Phone.removeInternationalDialingCode(null),
        "phone.removeInternationalDialingCode",
        "phone.R9");
    assertRule(
        () -> Phone.removeInternationalDialingCode(""),
        "phone.removeInternationalDialingCode",
        "phone.R9");
    assertRule(
        () -> Phone.removeInternationalDialingCode("   "),
        "phone.removeInternationalDialingCode",
        "phone.R9");
    assertRule(
        () -> Phone.removeInternationalDialingCode("+55 "),
        "phone.removeInternationalDialingCode",
        "phone.R9");
    assertRule(
        () -> Phone.removeInternationalDialingCode("1".repeat(257)),
        "phone.removeInternationalDialingCode",
        "phone.R9");
  }

  @Test
  void generatesValidNumbersInBothForms() {
    for (int i = 0; i < 200; i++) {
      String plain = Phone.generate();
      assertTrue(MOBILE_PLAIN.matcher(plain).matches(), plain);
      assertTrue(Phone.isValid(plain));
      String masked = Phone.generate(Phone.GenerateOptions.builder().formatted(true).build());
      assertTrue(MOBILE_MASKED.matcher(masked).matches(), masked);
      assertTrue(Phone.isValid(masked));
    }
  }

  @Test
  void nullOptionsMeanTheDefaults() {
    Function<Phone.GenerateOptions, String> generate = Phone::generate;
    assertTrue(MOBILE_PLAIN.matcher(generate.apply(null)).matches());
  }

  private static void assertRule(Runnable call, String fn, String rule) {
    BrasilInterfaceException e = assertThrows(BrasilInterfaceException.class, call::run);
    assertEquals(ErrorKind.INVALID_INPUT, e.getKind());
    assertEquals(fn, e.getFunction());
    assertEquals(rule, e.getRule());
    assertTrue(String.valueOf(e.getMessage()).startsWith(fn + ": "));
  }
}
