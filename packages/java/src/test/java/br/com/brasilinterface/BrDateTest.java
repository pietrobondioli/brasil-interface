package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.function.BiFunction;
import org.junit.jupiter.api.Test;

class BrDateTest {
  @Test
  void nullOptionsMeanNoUf() {
    BiFunction<String, BrDate.IsBusinessDayOptions, Boolean> isBusinessDay = BrDate::isBusinessDay;
    assertFalse(isBusinessDay.apply("2026-12-25", null));
    BiFunction<String, BrDate.AddBusinessDaysOptions, String> add =
        (date, options) -> BrDate.addBusinessDays(date, 1, options);
    assertEquals("2026-12-28", add.apply("2026-12-24", null));
    BiFunction<String, BrDate.SubBusinessDaysOptions, String> sub =
        (date, options) -> BrDate.subBusinessDays(date, 1, options);
    assertEquals("2026-12-24", sub.apply("2026-12-28", null));
    BiFunction<String, BrDate.DifferenceInBusinessDaysOptions, Long> difference =
        (start, options) -> BrDate.differenceInBusinessDays(start, "2026-12-28", options);
    assertEquals(1L, difference.apply("2026-12-24", null));
  }

  @Test
  void theOneArgumentFormGivesTheBusinessDayAnswer() {
    assertTrue(BrDate.isBusinessDay("2026-12-23"));
    assertFalse(BrDate.isBusinessDay("2026-12-25"));
    assertFalse(BrDate.isBusinessDay("2026-12-26"));
  }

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
