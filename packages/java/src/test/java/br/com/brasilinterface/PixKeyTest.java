package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;

import org.junit.jupiter.api.Test;

final class PixKeyTest {
  @Test
  void nullIsNoKey() {
    assertFalse(PixKey.isValid(null));
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> PixKey.getInfo(null));
    assertEquals("pixKey.R1", e.getRule());
  }

  @Test
  void wrongCharactersAreNoKey() {
    assertFalse(PixKey.isValid("1234567890a"));
    assertFalse(PixKey.isValid("1234567890123a"));
    assertFalse(PixKey.isValid("11111111111"));
  }

  @Test
  void cpfNeedsBothCheckDigits() {
    assertEquals("cpf", PixKey.getInfo("72424561770").type());
    assertFalse(PixKey.isValid("72424561771"));
    assertFalse(PixKey.isValid("52998225725"));
  }

  @Test
  void cnpjNeedsBothCheckDigits() {
    assertEquals("cnpj", PixKey.getInfo("18256702000104").type());
    assertFalse(PixKey.isValid("18256702000114"));
    assertFalse(PixKey.isValid("18256702000105"));
  }

  @Test
  void phoneWithUnknownDddIsNoKey() {
    assertFalse(PixKey.isValid("+5523987654321"));
  }
}
