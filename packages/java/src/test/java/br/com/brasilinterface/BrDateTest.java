package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;

import org.junit.jupiter.api.Test;

class BrDateTest {
  @Test
  void businessDaysMatchTheHandCheckedValues() {
    assertFalse(BrDate.isBusinessDay("2026-12-25"));
    assertEquals("2026-12-28", BrDate.addBusinessDays("2026-12-24", 1));
    assertEquals("2026-12-24", BrDate.subBusinessDays("2026-12-28", 1));
    assertEquals(1, BrDate.differenceInBusinessDays("2026-12-24", "2026-12-28"));
    assertEquals("2102-06-30", BrDate.addBusinessDays("2000-01-03", 26_000));
    assertEquals(
        ErrorKind.OUT_OF_RANGE,
        assertThrows(BrasilInterfaceException.class, () -> BrDate.addBusinessDays("9999-12-31", 1))
            .getKind());
  }
}
