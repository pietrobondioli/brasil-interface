package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

final class BoletoTest {
  @Test
  void generatesBarcodeWithoutOptions() {
    String barcode = Boleto.generate(null);
    assertEquals(44, barcode.length());
    assertFalse(barcode.startsWith("8"));
    assertTrue(Boleto.isValid(barcode));
  }

  @Test
  void generatesBarcodeWithoutArguments() {
    assertTrue(Boleto.isValid(Boleto.generate()));
  }

  @Test
  void generatesFormattedLine() {
    String line = Boleto.generate(Boleto.GenerateOptions.builder().formatted(true).build());
    assertTrue(Boleto.isValid(line));
    assertEquals(54, line.length());
  }
}
