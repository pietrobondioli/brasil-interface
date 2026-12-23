package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import org.junit.jupiter.api.Test;

class BrCurrencyTest {
  @Test
  void parsesTheDisplayFormToTheCanonicalAmount() {
    assertEquals("1234.56", BrCurrency.parse("R$ 1.234,56"));
    assertEquals("1234.56", BrCurrency.parse("1.234,56"));
    assertEquals("1234.56", BrCurrency.parse("1234,56"));
    assertEquals("0.50", BrCurrency.parse("0,50"));
    assertEquals("1.00", BrCurrency.parse("01,00"));
    assertEquals("0.01", BrCurrency.parse("000,01"));
    assertEquals("100.00", BrCurrency.parse("0.100,00"));
    assertEquals("12345678.90", BrCurrency.parse("12.345.678,90"));
    assertEquals("1.00", BrCurrency.parse("  R$ 1,00 \t"));
  }

  @Test
  void errorsNameTheRuleOfTheShape() {
    assertRule("currency.R20", "1234.56");
    assertRule("currency.R20", "R$1,00");
    assertRule("currency.R20", "1,234.56");
    assertRule("currency.R20", "");
    assertRule("currency.R21", "1.23,45");
    assertRule("currency.R21", "1.234.56,00");
    assertRule("currency.R23", "-1,00");
    assertRule("currency.R23", "R$ -1,00");
    assertRule("currency.R23", "1".repeat(257));
  }

  @Test
  void nullIsNotText() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> BrCurrency.parse(null));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("currency.R20", error.getRule());
  }

  private static void assertRule(String rule, String value) {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> BrCurrency.parse(value));
    assertEquals(rule, error.getRule());
  }
}
