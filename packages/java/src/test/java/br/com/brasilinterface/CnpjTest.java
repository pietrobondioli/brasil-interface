package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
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

  @Test
  void getInfoSplitsRootBranchAndCheckDigits() {
    assertEquals(new Cnpj.CnpjInfo("12ABC345", "01DE", "35"), Cnpj.getInfo("12.ABC.345/01DE-35"));
    assertEquals(new Cnpj.CnpjInfo("11222333", "0001", "81"), Cnpj.getInfo("11222333000181"));
  }

  @Test
  void getInfoNamesTheRuleOfTheWrongCheckDigit() {
    BrasilInterfaceException r6 =
        assertThrows(BrasilInterfaceException.class, () -> Cnpj.getInfo("12ABC34501DE36"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, r6.getKind());
    assertEquals("cnpj.getInfo", r6.getFunction());
    assertEquals("cnpj.R6", r6.getRule());
    BrasilInterfaceException r5 =
        assertThrows(BrasilInterfaceException.class, () -> Cnpj.getInfo("11222333000191"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, r5.getKind());
    assertEquals("cnpj.R5", r5.getRule());
  }

  @Test
  void getInfoChecksTheShapeBeforeTheCheckDigits() {
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> Cnpj.getInfo("12ABC34501DE3"));
    assertEquals(ErrorKind.INVALID_INPUT, e.getKind());
    assertEquals("cnpj.R1", e.getRule());
  }
}
