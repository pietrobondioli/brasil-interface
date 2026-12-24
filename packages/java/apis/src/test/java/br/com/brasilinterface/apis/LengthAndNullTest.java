package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.function.Executable;

/** The 256 cap (C-NORM-8) and a null identifier, both before any request (DEC-342, DEC-345). */
class LengthAndNullTest {
  // Nothing listens here: a value that reaches the network would fail with a network error instead.
  private static final ClientOptions NOWHERE =
      ClientOptions.builder().baseUrl("http://127.0.0.1:1").build();

  private static void assertKind(ApiErrorKind kind, Executable call) {
    assertEquals(kind, assertThrows(BrasilInterfaceApiException.class, call).getKind());
  }

  @Test
  void overTheCapIsInvalidArgumentForTheIbgeCodeCurrencyAndIndicator() {
    assertKind(ApiErrorKind.INVALID_ARGUMENT, () -> Ibge.getMunicipality("1".repeat(257), NOWHERE));
    assertKind(
        ApiErrorKind.INVALID_ARGUMENT,
        () -> BcbPtax.getRate("U".repeat(257), "2024-01-02", NOWHERE));
    assertKind(
        ApiErrorKind.INVALID_ARGUMENT, () -> BcbFocus.getExpectations("x".repeat(257), NOWHERE));
  }

  @Test
  void overTheCapIsInvalidInputForTheCepCity() {
    assertKind(
        ApiErrorKind.INVALID_INPUT,
        () -> Cep.getInfoByAddress("SP", "a".repeat(257), "Rua", NOWHERE));
  }

  @Test
  void nullIdentifierIsInvalidInput() {
    assertKind(ApiErrorKind.INVALID_INPUT, () -> BrasilApi.cnpj(null, NOWHERE));
    assertKind(ApiErrorKind.INVALID_INPUT, () -> BrasilApi.ddd(null, NOWHERE));
    assertKind(ApiErrorKind.INVALID_INPUT, () -> BrasilApi.isbn(null, NOWHERE));
    assertKind(ApiErrorKind.INVALID_INPUT, () -> BrasilApi.ncm(null, NOWHERE));
    assertKind(ApiErrorKind.INVALID_INPUT, () -> BrasilApi.registroBrAvailability(null, NOWHERE));
  }
}
