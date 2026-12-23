package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class CboTest {
  private static String ruleOf(Runnable call) {
    BrasilInterfaceException e = assertThrows(BrasilInterfaceException.class, call::run);
    assertEquals(ErrorKind.INVALID_INPUT, e.getKind());
    return e.getRule();
  }

  @Test
  void acceptsSixDigitsAndTheHyphenatedFormWithSpacesAnywhere() {
    assertTrue(Cbo.isValid("612510"));
    assertTrue(Cbo.isValid("6125-10"));
    assertTrue(Cbo.isValid(" 6 1 2 5 1 0 "));
    assertTrue(Cbo.isValid("6125 - 10"));
    assertFalse(Cbo.isValid(null));
  }

  @Test
  void formatsAndParses() {
    assertEquals("6125-10", Cbo.format("612510"));
    assertEquals("6125-10", Cbo.format(" 6125-10 "));
    assertEquals("612510", Cbo.parse(" 6125-10 "));
  }

  @Test
  void symbolBreaksR2() {
    assertEquals("cbo.R2", ruleOf(() -> Cbo.format("6125.10")));
    assertEquals("cbo.R2", ruleOf(() -> Cbo.parse("612-510")));
    assertEquals("cbo.R2", ruleOf(() -> Cbo.parse("6125-1-0")));
    assertEquals("cbo.R2", ruleOf(() -> Cbo.parse("-612510")));
    assertEquals("cbo.R2", ruleOf(() -> Cbo.parse("6125_10")));
    assertEquals("cbo.R2", ruleOf(() -> Cbo.parse("6125§10")));
    assertFalse(Cbo.isValid("6125.10"));
  }

  @Test
  void wrongLengthLetterFullwidthDigitOrAccentBreaksR1() {
    assertEquals("cbo.R1", ruleOf(() -> Cbo.parse("61251")));
    assertEquals("cbo.R1", ruleOf(() -> Cbo.parse("6125100")));
    assertEquals("cbo.R1", ruleOf(() -> Cbo.parse("61251A")));
    assertEquals("cbo.R1", ruleOf(() -> Cbo.parse("６12510")));
    assertEquals("cbo.R1", ruleOf(() -> Cbo.parse("6125é0")));
    assertEquals("cbo.R1", ruleOf(() -> Cbo.parse("6125-1")));
    assertEquals("cbo.R1", ruleOf(() -> Cbo.parse("²12510")));
    assertEquals("cbo.R1", ruleOf(() -> Cbo.parse("Ⅰ12510"))); // a roman numeral is a number
    assertEquals("cbo.R1", ruleOf(() -> Cbo.parse(null)));
    assertEquals("cbo.R1", ruleOf(() -> Cbo.parse("")));
    assertFalse(Cbo.isValid("6125é0"));
  }

  @Test
  void theCapCountsBeforeTheTrim() {
    assertTrue(Cbo.isValid(" ".repeat(250) + "010105"));
    assertEquals("cbo.R1", ruleOf(() -> Cbo.parse(" ".repeat(251) + "010105")));
  }

  @Test
  void getReturnsTheRecordAndEmptyForAbsentOrMalformed() {
    Cbo.CboInfo info = Cbo.get("6125-10").orElseThrow();
    assertEquals("612510", info.code());
    assertFalse(info.title().isEmpty());
    assertTrue(Cbo.get("999999").isEmpty());
    assertTrue(Cbo.get("61251").isEmpty());
    assertTrue(Cbo.get("6125.10").isEmpty());
  }

  @Test
  void theTableHasEveryRowAndEachIsFound() {
    assertEquals(2694, Rows.of(CboCboData.ROWS).size());
    for (String[] row : Rows.of(CboCboData.ROWS)) {
      Cbo.CboInfo info = Cbo.get(row[0]).orElseThrow();
      assertEquals(row[1], info.title());
      assertTrue(Cbo.isValid(row[0]));
    }
  }
}
