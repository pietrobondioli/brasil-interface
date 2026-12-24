package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import java.util.Optional;
import java.util.function.Function;
import org.junit.jupiter.api.Test;

/**
 * Text with half of a surrogate pair is not a value of any type (C-NORM-1). No JSON case can send
 * one to a typed library, so these tests do.
 */
class LoneSurrogateTest {
  private static final String HALF = String.valueOf((char) 0xd800);

  private static void assertKind(ErrorKind kind, String field, Function<String, ?> call) {
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> call.apply(HALF));
    assertEquals(kind, e.getKind());
    assertEquals(field, e.getField().orElse(""));
  }

  @Test
  void predicatesAreFalse() {
    List<Function<String, Boolean>> predicates =
        List.of(
            Cpf::isValid,
            Cnpj::isValid,
            Pis::isValid,
            Cnh::isValid,
            Renavam::isValid,
            VoterId::isValid,
            Boleto::isValid,
            PixCode::isValid,
            BrDate::isHoliday,
            v -> Ie.isValid(v, "SP"));
    for (Function<String, Boolean> isValid : predicates) {
      assertFalse(isValid.apply(HALF));
    }
    assertFalse(Cpf.isValid("72424561770" + HALF));
  }

  @Test
  void otherFunctionsRaiseInvalidInput() {
    List<Function<String, ?>> calls =
        List.of(
            Cpf::format,
            Cpf::parse,
            Cpf::getInfo,
            Cnpj::format,
            Cnpj::parse,
            Pis::format,
            Pis::parse,
            Cnh::parse,
            VoterId::parse,
            VoterId::getInfo,
            Boleto::parse,
            Boleto::getInfo,
            PixCode::getInfo,
            BrCurrency::format,
            BrCurrency::convertToWords,
            v -> Ie.format(v, "SP"),
            v -> Ie.parse(v, "SP"));
    for (Function<String, ?> call : calls) {
      assertKind(ErrorKind.INVALID_INPUT, "", call);
    }
  }

  @Test
  void lookupsFindNothing() {
    assertTrue(Municipality.getByCode(HALF).isEmpty());
    assertTrue(Municipality.getCodeByName(HALF, "SP").isEmpty());
  }

  @Test
  void otherArgumentsAndOptionsRaiseInvalidArgument() {
    assertKind(ErrorKind.INVALID_ARGUMENT, "uf", v -> Ie.isValid("110042490114", v));
    assertKind(ErrorKind.INVALID_ARGUMENT, "uf", v -> Municipality.getCodeByName("Santos", v));
    assertKind(
        ErrorKind.INVALID_ARGUMENT,
        "uf",
        v -> BrDate.getHolidays(2026, BrDate.GetHolidaysOptions.builder().uf(v).build()));
    assertKind(
        ErrorKind.INVALID_ARGUMENT,
        "asOf",
        v -> Boleto.getInfo("", Boleto.GetInfoOptions.builder().asOf(v).build()));
    assertKind(ErrorKind.INVALID_ARGUMENT, "merchantName", v -> PixCode.build(input(v)));
  }

  private static PixCode.PixCodeInput input(String name) {
    return new PixCode.PixCodeInput(
        "12345678909", name, "BRASILIA", Optional.empty(), Optional.empty(), Optional.empty());
  }
}
