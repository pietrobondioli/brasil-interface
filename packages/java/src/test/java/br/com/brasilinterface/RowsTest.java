package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.Optional;
import org.junit.jupiter.api.Test;

final class RowsTest {
  @Test
  void anEmptyCellIsEmptyAndAnyOtherCellIsKept() {
    assertEquals(Optional.empty(), Rows.optional(""));
    assertEquals(Optional.of("x"), Rows.optional("x"));
  }
}
