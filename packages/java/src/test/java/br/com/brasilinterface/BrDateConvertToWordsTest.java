package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import org.junit.jupiter.api.Test;

class BrDateConvertToWordsTest {
  @Test
  void writesTheDateAndRaisesForAnythingElse() {
    assertEquals("dois de março de dois mil e vinte e quatro", BrDate.convertToWords("2024-03-02"));
    assertThrows(BrasilInterfaceException.class, () -> BrDate.convertToWords(null));
    assertThrows(BrasilInterfaceException.class, () -> BrDate.convertToWords("2024-04-31"));
  }
}
