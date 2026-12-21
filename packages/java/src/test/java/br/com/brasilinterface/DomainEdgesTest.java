package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import java.util.Optional;
import java.util.OptionalLong;
import java.util.function.BiFunction;
import java.util.function.Function;
import org.jspecify.annotations.Nullable;
import org.junit.jupiter.api.Test;

/**
 * The one-argument overloads, the null options and the shape paths that the spec cases do not
 * reach.
 */
class DomainEdgesTest {
  private static final String BARCODE = "00196100000000123450000001234567890123456789";

  @Test
  void overloadsWithoutOptionsUseTheDefaults() {
    assertTrue(Ie.isValid("110.042.490.114", "SP"));
    assertEquals("R$ 1,00", BrCurrency.format("1"));
    assertEquals("um real", BrCurrency.convertToWords("1"));
    assertTrue(BrDate.isHoliday("2026-01-01"));
    assertFalse(BrDate.getHolidays(2026).isEmpty());
    assertEquals("bancario", Boleto.getInfo(BARCODE).type());
  }

  @Test
  void nullOptionsMeanTheDefaults() {
    BiFunction<String, BrCurrency.ConvertToWordsOptions, String> words = BrCurrency::convertToWords;
    assertEquals("quatorze reais", words.apply("14", null));
    BiFunction<String, BrDate.IsHolidayOptions, Boolean> holiday = BrDate::isHoliday;
    assertTrue(holiday.apply("2026-01-01", null));
    BiFunction<Long, BrDate.GetHolidaysOptions, List<BrDate.Holiday>> holidays =
        BrDate::getHolidays;
    assertFalse(holidays.apply(2026L, null).isEmpty());
    BiFunction<String, Boleto.GetInfoOptions, Boleto.BoletoInfo> info = Boleto::getInfo;
    assertEquals("bancario", info.apply(BARCODE, null).type());
  }

  @Test
  void saturdayHolidayStaysOnItsDay() {
    // 2023-11-25 is a Saturday: the SC holiday does not move (date.R13).
    List<BrDate.Holiday> sc =
        BrDate.getHolidays(2023, BrDate.GetHolidaysOptions.builder().uf("SC").build());
    assertTrue(sc.stream().anyMatch(h -> "2023-11-25".equals(h.date())));
  }

  @Test
  void sundayHolidayStaysOnItsDay() {
    // 2018-11-25 is a Sunday: the SC holiday does not move (date.R13).
    List<BrDate.Holiday> sc =
        BrDate.getHolidays(2018, BrDate.GetHolidaysOptions.builder().uf("SC").build());
    assertTrue(sc.stream().anyMatch(h -> "2018-11-25".equals(h.date())));
  }

  @Test
  void ruleOutsideItsValidityIsNoHoliday() {
    assertEquals(
        Optional.empty(),
        BrDate.dateOf(
            new BrDate.HolidayRow("BR", "01-01", "2026-06-01", "", "holiday", "x"), 2026));
    assertEquals(
        Optional.empty(),
        BrDate.dateOf(
            new BrDate.HolidayRow("BR", "01-01", "", "2000-01-01", "holiday", "x"), 2026));
    assertEquals(
        Optional.of("2026-01-01"),
        BrDate.dateOf(new BrDate.HolidayRow("BR", "01-01", "", "", "holiday", "x"), 2026));
  }

  @Test
  void nullsAndYearZeroAreNotDays() {
    Function<String, OptionalLong> parse = IsoDate::parseDay;
    assertTrue(parse.apply(null).isEmpty());
    assertTrue(parse.apply("0000-01-01").isEmpty());
    Function<String, Boolean> holiday = BrDate::isHoliday;
    assertFalse(holiday.apply(null));
  }

  @Test
  void nullUfIsAnInvalidArgument() {
    BiFunction<String, String, String> of = Uf::of;
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> of.apply("ie.format", null));
    assertEquals(ErrorKind.INVALID_ARGUMENT, e.getKind());
  }

  @Test
  void pixCodeWithNullOrMissingFieldsIsRefused() throws ReflectiveOperationException {
    Function<String, Boolean> valid = PixCode::isValid;
    assertFalse(valid.apply(null));
    Function<PixCode.PixCodeInput, String> build = PixCode::build;
    assertThrows(BrasilInterfaceException.class, () -> build.apply(null));
    assertThrows(
        BrasilInterfaceException.class,
        () ->
            build.apply(
                input(null, "A", "B", Optional.empty(), Optional.empty(), Optional.empty())));
    assertThrows(
        BrasilInterfaceException.class,
        () -> build.apply(input("k", "A", "B", null, Optional.empty(), Optional.empty())));
  }

  @Test
  void pixCodeShapeFailuresAreNotValid() {
    // Not ending in field 63.
    assertFalse(PixCode.isValid("000201"));
    // A required field is missing.
    assertFalse(PixCode.isValid("000201" + "6304ABCD"));
    // Every required field, but field 00 is not 01.
    assertFalse(
        PixCode.isValid(
            "000202"
                + "52040000"
                + "5303986"
                + "5802BR"
                + "5901A"
                + "6001B"
                + "62070503***"
                + "6304ABCD"));
    // A template of fields 26 to 51 with no GUI field 00.
    assertFalse(
        PixCode.isValid(
            "000201"
                + "52040000"
                + "5303986"
                + "5802BR"
                + "5901A"
                + "6001B"
                + "62070503***"
                + "2605"
                + "0301X"
                + "6304ABCD"));
    // A template of fields 26 to 51 that does not parse.
    assertFalse(
        PixCode.isValid(
            "000201"
                + "52040000"
                + "5303986"
                + "5802BR"
                + "5901A"
                + "6001B"
                + "62070503***"
                + "2605xxxxx"
                + "6304ABCD"));
  }

  /** A PixCodeInput with the given components, null ones included, which NullAway would refuse. */
  private static PixCode.PixCodeInput input(@Nullable Object... parts)
      throws ReflectiveOperationException {
    return (PixCode.PixCodeInput)
        PixCode.PixCodeInput.class.getDeclaredConstructors()[0].newInstance(parts);
  }
}
