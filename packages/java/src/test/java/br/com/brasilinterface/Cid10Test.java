package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class Cid10Test {
  private static String ruleOf(Runnable call) {
    BrasilInterfaceException e = assertThrows(BrasilInterfaceException.class, call::run);
    assertEquals(ErrorKind.INVALID_INPUT, e.getKind());
    return e.getRule();
  }

  @Test
  void acceptsTheListWithOrWithoutTheDot() {
    assertTrue(Cid10.isValid("A00.0"));
    assertTrue(Cid10.isValid("a000"));
    assertTrue(Cid10.isValid("A09"));
    assertFalse(Cid10.isValid("A00"));
    assertFalse(Cid10.isValid(null));
  }

  @Test
  void formatsAndParses() {
    assertEquals("A00.0", Cid10.format("a000"));
    assertEquals("A09", Cid10.format("A09"));
    assertEquals("U801", Cid10.parse(" U80.1 "));
  }

  @Test
  void symbolBreaksR2AndOtherBadShapesBreakR1() {
    assertEquals("cid10.R2", ruleOf(() -> Cid10.parse("A!00")));
    assertEquals("cid10.R2", ruleOf(() -> Cid10.parse("A§00"))); // a section sign is a symbol
    assertEquals("cid10.R1", ruleOf(() -> Cid10.parse("A²00"))); // a superscript two is a number
    assertEquals("cid10.R1", ruleOf(() -> Cid10.parse("AⅠ00"))); // a roman numeral is a number
    assertEquals("cid10.R1", ruleOf(() -> Cid10.parse("AŠ00")));
    assertEquals("cid10.R1", ruleOf(() -> Cid10.parse("A0O0")));
    assertEquals("cid10.R1", ruleOf(() -> Cid10.parse(null)));
  }

  @Test
  void getReturnsTheRecordWithEmptyFlagsAsNull() {
    Cid10.Cid10Info a00 = Cid10.get("A00.0").orElseThrow();
    assertEquals("A000", a00.code());
    assertTrue(a00.classif().isEmpty());
    assertTrue(a00.restrSexo().isEmpty());
    assertTrue(a00.causaObito().isEmpty());
    assertTrue(Cid10.get("A00").isEmpty());
  }
}
