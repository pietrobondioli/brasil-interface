package io.github.pietrobondioli.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertThrows;

import org.junit.jupiter.api.Test;

class ErrorTest {
  @Test
  void theOneErrorTypeCarriesKindAndFunction() {
    RuntimeException e = assertThrows(RuntimeException.class, () -> Cpf.parse(""));
    BrasilInterfaceException typed = assertInstanceOf(BrasilInterfaceException.class, e);
    assertEquals(ErrorKind.INVALID_INPUT, typed.getKind());
    assertEquals("cpf.parse", typed.getFunction());
  }
}
