package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.security.SecureRandom;
import java.util.List;
import java.util.function.BiFunction;
import java.util.function.Function;
import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;

class CpfTest {
  @Test
  void acceptsMaskedAndCanonicalForms() {
    assertTrue(Cpf.isValid("724.245.617-70"));
    assertTrue(Cpf.isValid("72424561770"));
    assertFalse(Cpf.isValid("72424561771"));
    assertFalse(Cpf.isValid("11111111111"));
  }

  @Test
  void formatsWithMaskAndObfuscates() {
    assertEquals("724.245.617-70", Cpf.format("72424561770"));
    assertEquals("***.245.617-**", Cpf.format("72424561770", Cpf.FormatOptions.obfuscate()));
  }

  @Test
  void badShapeIsInvalidInputNamingTheFunction() {
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> Cpf.format("724.245.617"));
    assertEquals(ErrorKind.INVALID_INPUT, e.getKind());
    assertEquals("cpf.format", e.getFunction());
  }

  @Test
  void generatesValidValuesInBothForms() {
    Pattern mask = Pattern.compile("[0-9]{3}\\.[0-9]{3}\\.[0-9]{3}-[0-9]{2}");
    for (int i = 0; i < 200; i++) {
      String plain = Cpf.generate();
      assertTrue(Cpf.isValid(plain));
      String masked = Cpf.generate(Cpf.GenerateOptions.formatted());
      assertTrue(mask.matcher(masked).matches());
      assertTrue(Cpf.isValid(masked));
    }
  }

  @Test
  void getInfoReturnsTheFiscalRegionAndItsUfs() {
    Cpf.CpfInfo info = Cpf.getInfo("123.456.789-09");
    assertEquals("9", info.fiscalRegion());
    assertEquals(List.of("PR", "SC"), info.states());
  }

  @Test
  void getInfoRejectsWrongCheckDigits() {
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> Cpf.getInfo("72424561771"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, e.getKind());
    assertEquals("cpf.getInfo", e.getFunction());
    assertEquals("cpf.R4", e.getRule());
  }

  @Test
  void getInfoNamesTheFirstCheckDigitThatIsWrong() {
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> Cpf.getInfo("72424561735"));
    assertEquals("cpf.R3", e.getRule());
  }

  @Test
  void nullOptionsMeanTheDefaults() {
    BiFunction<String, Cpf.FormatOptions, String> format = Cpf::format;
    Function<Cpf.GenerateOptions, String> generate = Cpf::generate;
    assertEquals("724.245.617-70", format.apply("72424561770", null));
    assertTrue(Cpf.isValid(generate.apply(null)));
  }

  @Test
  void rejectsWrongFirstCheckDigit() {
    assertFalse(Cpf.isValid("72424561735"));
  }

  @Test
  void generateRedrawsAllTheSameDigits() {
    Digits.source = new ScriptedRandom(0, 0, 0, 0, 0, 0, 0, 0, 0);
    try {
      String value = Cpf.generate();
      assertTrue(Cpf.isValid(value));
      assertTrue(value.chars().distinct().count() > 1);
    } finally {
      Digits.source = new SecureRandom();
    }
  }
}
