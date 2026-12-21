package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.function.Function;
import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;

class CnpjTest {
  @Test
  void acceptsNumericAndAlphanumericForms() {
    assertTrue(Cnpj.isValid("11.222.333/0001-81"));
    assertTrue(Cnpj.isValid("12.ABC.345/01DE-35"));
    assertFalse(Cnpj.isValid("12.ABC.345/01DE-36"));
  }

  @Test
  void formatsAlphanumericPositions() {
    assertEquals("12.ABC.345/01DE-35", Cnpj.format("12abc34501de35"));
  }

  @Test
  void generatesValidValuesOverTheAlphanumericAlphabet() {
    Pattern shape = Pattern.compile("[0-9A-Z]{12}[0-9]{2}");
    for (int i = 0; i < 200; i++) {
      String value = Cnpj.generate();
      assertTrue(shape.matcher(value).matches());
      assertTrue(Cnpj.isValid(value));
    }
  }

  @Test
  void nullOptionsMeanTheDefaults() {
    Function<Cnpj.GenerateOptions, String> generate = Cnpj::generate;
    assertTrue(Cnpj.isValid(generate.apply(null)));
  }

  @Test
  void rejectsWrongFirstCheckDigit() {
    assertFalse(Cnpj.isValid("11.222.333/0001-91"));
  }
}
