package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.Optional;
import org.junit.jupiter.api.Test;

class BrasilInterfaceApiExceptionTest {
  @Test
  void fieldIsEmptyWhenTheErrorNamesNoArgument() {
    BrasilInterfaceApiException error =
        new BrasilInterfaceApiException(
            ApiErrorKind.UPSTREAM,
            "bcbSgs.getSeries",
            "bcbSgs.R7",
            "upstream",
            new RuntimeException());
    assertEquals(Optional.empty(), error.getField());
  }
}
