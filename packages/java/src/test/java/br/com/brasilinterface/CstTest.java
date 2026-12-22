package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class CstTest {
  @Test
  void acceptsOriginFromZeroToEightWithTableCodeInForce() {
    for (String v :
        new String[] {
          "000", "102", "590", "500", "051", "090", "040", "041", "015", "053", "061", "070"
        }) {
      assertTrue(Cst.isValid(v), v);
    }
    assertTrue(Cst.isValid(" 590 "));
  }

  @Test
  void rejectsRevokedCodesOutsideTableOriginNineAndWrongShapes() {
    for (String v :
        new String[] {
          "012", "013", "052", "072", "074", "101", "900", "930", "00", "0000", "A00", "0A0",
          "0 00", ""
        }) {
      assertFalse(Cst.isValid(v), v);
    }
  }

  @Test
  void givesFalseForNullWithoutThrowing() {
    assertFalse(Cst.isValid(null));
  }
}
