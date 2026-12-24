package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.LocalDate;
import java.util.Arrays;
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
    Function<Fourteen, BrCurrency.ConvertToWordsOptions.Builder> fourteen =
        BrCurrency.ConvertToWordsOptions.builder()::fourteen;
    assertEquals("quatorze reais", BrCurrency.convertToWords("14", fourteen.apply(null).build()));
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
    assertThrows(
        BrasilInterfaceException.class,
        () -> build.apply(input("k", "A", "B", Optional.empty(), null, Optional.empty())));
    assertThrows(
        BrasilInterfaceException.class,
        () -> build.apply(input("k", "A", "B", Optional.empty(), Optional.empty(), null)));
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

  @Test
  void goodFridaysOverSeveralCenturies() {
    // Good Friday is two days before Easter, which moves with the lunar year (date.R11).
    for (String day :
        List.of(
            "1818-03-20",
            "1886-04-23",
            "1943-04-23",
            "1954-04-16",
            "1981-04-17",
            "2008-03-21",
            "2016-03-25",
            "2038-04-23",
            "2049-04-16",
            "2076-04-17",
            "2100-03-26",
            "2285-03-20",
            "1605-04-08",
            "1612-04-20",
            "1615-04-17",
            "1653-04-11")) {
      assertTrue(BrDate.isHoliday(day), day);
    }
  }

  @Test
  void holidayYearsRunFrom1To9999() {
    assertFalse(BrDate.getHolidays(1).isEmpty());
    assertFalse(BrDate.getHolidays(9999).isEmpty());
    for (long year : new long[] {0, 10_000}) {
      assertEquals(
          ErrorKind.INVALID_ARGUMENT,
          assertThrows(BrasilInterfaceException.class, () -> BrDate.getHolidays(year)).getKind());
    }
  }

  @Test
  void optionsReachTheFunction() {
    Ie.IsValidOptions strict = Ie.IsValidOptions.builder().mode(Mode.STRICT).build();
    assertNotNull(strict);
    assertTrue(Ie.isValid("110.042.490.114", "SP", strict));
    assertEquals(14, Pis.generate(Pis.GenerateOptions.formatted()).length());
    assertEquals(18, Cnpj.generate(Cnpj.GenerateOptions.formatted()).length());
    // 9 July is a holiday in SP only.
    assertFalse(BrDate.isHoliday("2026-07-09"));
    assertTrue(BrDate.isHoliday("2026-07-09", BrDate.IsHolidayOptions.builder().uf("SP").build()));
    assertEquals(
        "catorze reais",
        BrCurrency.convertToWords(
            "14", BrCurrency.ConvertToWordsOptions.builder().fourteen(Fourteen.CATORZE).build()));
    assertEquals(
        Optional.of("2000-07-03"),
        Boleto.getInfo(
                "00193100000000123450123456789012345678901234",
                Boleto.GetInfoOptions.builder().asOf("2000-07-03").build())
            .dueDate());
  }

  @Test
  void ieAndVoterIdCheckTheirDigits() {
    assertFalse(Ie.isValid("123", "SP"));
    // Remainder 10 takes check digit 0 only: 3 is refused, 0 is taken.
    assertFalse(VoterId.isValid("788762321031"));
    assertTrue(VoterId.isValid("788762321007"));
  }

  @Test
  void municipalityNamesFoldAccentsAndCaseLetterByLetter() {
    assertEquals(Optional.of("5100201"), Municipality.getCodeByName("água boa", "MT"));
    assertEquals(Optional.of("5100201"), Municipality.getCodeByName("ÁGUA BOA", "MT"));
    assertEquals(Optional.of("1100015"), Municipality.getCodeByName("alta floresta d'oeste", "RO"));
    assertEquals(Optional.of("1600402"), Municipality.getCodeByName("mazagao", "AP"));
    assertEquals(Optional.of("1600402"), Municipality.getCodeByName("MAZAGÃO", "AP"));
    assertEquals(Optional.of("2933307"), Municipality.getCodeByName("VITÓRIA DA CONQUISTA", "BA"));
    assertEquals(Optional.of("4205407"), Municipality.getCodeByName("florianopolis", "SC"));
    assertEquals(Optional.of("3530706"), Municipality.getCodeByName("mogi guacu", "SP"));
    assertEquals(Optional.of("5208707"), Municipality.getCodeByName("GOIÂNIA", "GO"));
  }

  @Test
  void spacesCollapseAndAsciiLettersFoldUpper() {
    assertEquals("a b c", Normalise.collapse("  a   b\u00a0c\t"));
    assertEquals("a b", Normalise.collapse("a b"));
    assertEquals("AAAAAAAAAAAA35", Cnpj.parse("aaaaaaaaaaaa35"));
    assertEquals("ZZZZZZZZZZZZ35", Cnpj.parse("zzzzzzzzzzzz35"));
  }

  @Test
  void rowsKeepEveryNonBlankLine() {
    assertEquals(
        List.of(List.of("a", "b"), List.of("c", "d")),
        Rows.of(List.of("a|b\n\nc|d\n")).stream().map(Arrays::asList).toList());
  }

  @Test
  void isoDatesKeepTheWholeRangeFrom0001To9999() {
    assertTrue(IsoDate.parseDay("0001-01-01").isPresent());
    assertTrue(IsoDate.parseDay("9999-12-31").isPresent());
    assertTrue(IsoDate.parseDay("0000-12-31").isEmpty());
    long first = LocalDate.of(1, 1, 1).toEpochDay();
    long last = LocalDate.of(9999, 12, 31).toEpochDay();
    assertTrue(IsoDate.inRange(first) && IsoDate.inRange(last));
    assertFalse(IsoDate.inRange(first - 1) || IsoDate.inRange(last + 1));
  }

  @Test
  void twentyAndFourteenInWordsFollowTheirRules() {
    assertEquals("vinte reais", BrCurrency.convertToWords("20.00"));
    assertEquals("quatorze reais", BrCurrency.convertToWords("14.00"));
    assertEquals(
        "catorze reais",
        BrCurrency.convertToWords(
            "14.00",
            BrCurrency.ConvertToWordsOptions.builder().fourteen(Fourteen.CATORZE).build()));
  }

  @Test
  void bankDueDateOnTheLastTwoDaysOfItsWindowIsKept() {
    Boleto.GetInfoOptions asOf2026 = Boleto.GetInfoOptions.builder().asOf("2026-06-15").build();
    Boleto.GetInfoOptions asOf1999 = Boleto.GetInfoOptions.builder().asOf("1999-03-01").build();
    assertEquals(
        Optional.of("2038-10-10"),
        Boleto.getInfo("00195597800000123450000001234567890123456789", asOf2026).dueDate());
    assertEquals(
        Optional.of("2038-10-09"),
        Boleto.getInfo("00191597700000123450000001234567890123456789", asOf2026).dueDate());
    assertEquals(
        Optional.of("2011-06-26"),
        Boleto.getInfo("00191501000000123450000001234567890123456789", asOf1999).dueDate());
    assertEquals(
        Optional.of("2011-06-25"),
        Boleto.getInfo("00196500900000123450000001234567890123456789", asOf1999).dueDate());
  }

  @Test
  void pixTemplatesFrom26To51AndTheCrc() {
    // Template 26 and template 51 are both read.
    assertTrue(
        PixCode.isValid(
            "00020126330014br.gov.bcb.pix0111123456789015204000053039865802BR5910LOJA TESTE"
                + "6009SAO PAULO62070503***630414D5"));
    assertTrue(
        PixCode.isValid(
            "00020151330014br.gov.bcb.pix0111123456789015204000053039865802BR5910LOJA TESTE"
                + "6009SAO PAULO62070503***6304EC14"));
    // A second template with no GUI field makes the payload invalid.
    assertFalse(
        PixCode.isValid(
            "00020126330014br.gov.bcb.pix01111234567890127150111123456789015204000053039865802BR"
                + "5910LOJA TESTE6009SAO PAULO62070503***6304951A"));
    // The CRC of this name passes through the state 0x8000.
    assertTrue(
        PixCode.isValid(
            "00020126330014br.gov.bcb.pix0111123456789015204000053039865802BR5910YZLUGMXMGA"
                + "6009SAO PAULO62070503***6304EF7D"));
  }

  @Test
  void pixDescriptionIsChecked() {
    PixCode.PixCodeInput bad =
        new PixCode.PixCodeInput(
            "12345678901",
            "LOJA",
            "SAO PAULO",
            Optional.empty(),
            Optional.empty(),
            Optional.of("é"));
    assertEquals(
        ErrorKind.INVALID_ARGUMENT,
        assertThrows(BrasilInterfaceException.class, () -> PixCode.build(bad)).getKind());
  }

  @Test
  void pixAmountFormAndNumberHaveTheirOwnRules() {
    assertEquals("pixCode.R22", buildRule("12.345"));
    assertEquals("pixCode.R21", buildRule("1234567890123.45"));
    assertEquals("pixCode.R21", buildRule("1,00"));
    assertEquals("pixCode.R22", buildRule("1000000000000"));
  }

  @Test
  void pixFieldsNameTheirOwnRules() {
    String base =
        "00020126330014br.gov.bcb.pix0111123456789015204000053039865802BR5910YZLUGMXMGA"
            + "6009SAO PAULO";
    // The currency (53) must be 986.
    assertEquals(
        "pixCode.R23",
        assertThrows(
                BrasilInterfaceException.class,
                () ->
                    PixCode.getInfo(
                        base.replace("5303986", "5303840") + "62070503***6304CE5D"))
            .getRule());
    // A printed field (59) holds only printable ASCII.
    assertEquals(
        "pixCode.R2",
        assertThrows(
                BrasilInterfaceException.class,
                () ->
                    PixCode.getInfo(
                        "00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-426655440000"
                            + "5204000053039865802BR5915Fulano de T\u00e1lio6008BRASILIA"
                            + "62070503***630426D2"))
            .getRule());
    // Template 62 of 29 characters is the longest that passes.
    String longest = base + "6229" + "0503***" + "5018" + "x".repeat(18) + "63041275";
    assertNotNull(PixCode.getInfo(longest));
  }

  @Test
  void pixTxidAndTemplate62LengthIsR18() {
    String base =
        "00020126330014br.gov.bcb.pix0111123456789015204000053039865802BR5910YZLUGMXMGA"
            + "6009SAO PAULO";
    // An empty txid (05 with no value).
    assertEquals(
        "pixCode.R18",
        assertThrows(
                BrasilInterfaceException.class,
                () -> PixCode.getInfo(base + "62040500" + "6304EF7D"))
            .getRule());
    // Template 62 longer than 29 characters, with a valid sub-field after 05.
    assertEquals(
        "pixCode.R18",
        assertThrows(
                BrasilInterfaceException.class,
                () ->
                    PixCode.getInfo(
                        base + "6231" + "0503***" + "5020" + "x".repeat(20) + "6304EF7D"))
            .getRule());
  }

  private static String buildRule(String amount) {
    PixCode.PixCodeInput fields =
        new PixCode.PixCodeInput(
            "12345678901",
            "LOJA",
            "SAO PAULO",
            Optional.of(amount),
            Optional.empty(),
            Optional.empty());
    return assertThrows(BrasilInterfaceException.class, () -> PixCode.build(fields)).getRule();
  }

  /** A PixCodeInput with the given components, null ones included, which NullAway would refuse. */
  private static PixCode.PixCodeInput input(@Nullable Object... parts)
      throws ReflectiveOperationException {
    return (PixCode.PixCodeInput)
        PixCode.PixCodeInput.class.getDeclaredConstructors()[0].newInstance(parts);
  }
}
