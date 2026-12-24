package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class CnsTest {
  @Test
  void checksDefinitiveAndProvisionalNumbers() {
    assertTrue(Cns.isValid("123456789010000"));
    assertTrue(Cns.isValid("100000000060018"));
    assertTrue(Cns.isValid("700000000000005"));
    assertTrue(Cns.isValid("898001161218361"));
    assertTrue(Cns.isValid("900012345678906"));
    assertTrue(Cns.isValid("123 456 789 010 000"));
    assertFalse(Cns.isValid("123456789010001"));
    assertFalse(Cns.isValid("100000000060010"));
    assertFalse(Cns.isValid("700000000000006"));
    assertFalse(Cns.isValid("300000000000000"));
    assertFalse(Cns.isValid(null));
  }

  @Test
  void formatsAndParsesTheDigitsWithNoCheck() {
    assertEquals("123456789010000", Cns.format("123 456 789 010 000"));
    assertEquals("700000000000006", Cns.parse("  700000000000006  "));
  }

  @Test
  void wrongShapeNamesTheRule() {
    BrasilInterfaceException length =
        assertThrows(BrasilInterfaceException.class, () -> Cns.format("12345"));
    assertEquals("cns.R1", length.getRule());
    BrasilInterfaceException characters =
        assertThrows(BrasilInterfaceException.class, () -> Cns.parse("123.456.789-010000"));
    assertEquals("cns.R2", characters.getRule());
    BrasilInterfaceException letter =
        assertThrows(BrasilInterfaceException.class, () -> Cns.parse("12345678901000a"));
    assertEquals("cns.R2", letter.getRule());
    assertEquals(ErrorKind.INVALID_INPUT, characters.getKind());
  }

  @Test
  void checksTheRemainderOneCase() {
    assertTrue(Cns.isValid("100001234560018"));
    assertFalse(Cns.isValid("100001234560019"));
    assertFalse(Cns.isValid("100001234560008"));
  }

  @Test
  void digitOnlyValuesOfTheWrongLengthBreakTheLengthRule() {
    assertEquals("cns.R1", ruleOf("00000000000000"));
    assertEquals("cns.R1", ruleOf("99999999999999"));
  }

  private static String ruleOf(String value) {
    return assertThrows(BrasilInterfaceException.class, () -> Cns.format(value)).getRule();
  }
}
