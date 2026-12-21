package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Optional;
import org.junit.jupiter.api.Test;

class ErrorTest {
  @Test
  void theOneErrorTypeCarriesKindAndFunction() {
    RuntimeException e = assertThrows(RuntimeException.class, () -> Cpf.parse(""));
    BrasilInterfaceException typed = assertInstanceOf(BrasilInterfaceException.class, e);
    assertEquals(ErrorKind.INVALID_INPUT, typed.getKind());
    assertEquals("cpf.parse", typed.getFunction());
  }

  @Test
  void invalidArgumentNamesItsFieldAndOtherKindsDoNot() {
    BrasilInterfaceException bad =
        assertThrows(BrasilInterfaceException.class, () -> Municipality.getCodeByName("x", "XX"));
    assertEquals(ErrorKind.INVALID_ARGUMENT, bad.getKind());
    assertEquals(Optional.of("uf"), bad.getField());
    assertEquals(
        Optional.of("year"),
        assertThrows(BrasilInterfaceException.class, () -> BrDate.getHolidays(0)).getField());
    assertEquals(Optional.empty(), bad.getRule());

    BrasilInterfaceException input =
        assertThrows(BrasilInterfaceException.class, () -> Cpf.parse(""));
    assertEquals(Optional.empty(), input.getField());
    assertEquals(Optional.empty(), input.getRule());
    assertTrue(String.valueOf(input.getMessage()).startsWith("cpf.parse: "));
  }
}
