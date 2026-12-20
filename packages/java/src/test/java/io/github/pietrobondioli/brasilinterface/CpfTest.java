package io.github.pietrobondioli.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;

class CpfTest {
  @Test
  void acceptsMaskedAndCanonicalForms() {
    assertTrue(Cpf.isValid("529.982.247-25"));
    assertTrue(Cpf.isValid("52998224725"));
    assertFalse(Cpf.isValid("52998224726"));
    assertFalse(Cpf.isValid("11111111111"));
  }

  @Test
  void formatsWithMaskAndObfuscates() {
    assertEquals("529.982.247-25", Cpf.format("52998224725"));
    assertEquals(
        "***.982.247-**",
        Cpf.format("52998224725", Cpf.FormatOptions.builder().obfuscate(true).build()));
  }

  @Test
  void badShapeIsInvalidInputNamingTheFunction() {
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> Cpf.format("529.982.247"));
    assertEquals(ErrorKind.INVALID_INPUT, e.getKind());
    assertEquals("cpf.format", e.getFunction());
  }

  @Test
  void generatesValidValuesInBothForms() {
    Pattern mask = Pattern.compile("[0-9]{3}\\.[0-9]{3}\\.[0-9]{3}-[0-9]{2}");
    for (int i = 0; i < 200; i++) {
      String plain = Cpf.generate();
      assertTrue(Cpf.isValid(plain));
      String masked = Cpf.generate(Cpf.GenerateOptions.builder().formatted(true).build());
      assertTrue(mask.matcher(masked).matches());
      assertTrue(Cpf.isValid(masked));
    }
  }

  @Test
  void getInfoReturnsTheFiscalRegionAndItsUfs() {
    Cpf.CpfInfo info = Cpf.getInfo("529.982.247-25");
    assertEquals("7", info.fiscalRegion());
    assertEquals(List.of("ES", "RJ"), info.states());
  }

  @Test
  void getInfoRejectsWrongCheckDigits() {
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> Cpf.getInfo("52998224726"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, e.getKind());
    assertEquals("cpf.getInfo", e.getFunction());
  }
}
