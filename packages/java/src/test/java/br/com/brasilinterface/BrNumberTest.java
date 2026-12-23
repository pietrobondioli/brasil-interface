package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.util.List;
import java.util.function.Function;
import org.junit.jupiter.api.Test;

class BrNumberTest {
  private static final BrNumber.ConvertToWordsOptions FEMININE =
      BrNumber.ConvertToWordsOptions.builder().gender(Gender.FEMININE).build();
  private static final BrNumber.ConvertToWordsOptions CATORZE =
      BrNumber.ConvertToWordsOptions.builder().fourteen(Fourteen.CATORZE).build();

  @Test
  void writesTheClassesWithTheJoins() {
    assertEquals("zero", BrNumber.convertToWords("000"));
    assertEquals("um", BrNumber.convertToWords("1"));
    assertEquals("cem", BrNumber.convertToWords("100"));
    assertEquals("cento e um", BrNumber.convertToWords("101"));
    assertEquals("mil duzentos e cinco", BrNumber.convertToWords("1205"));
    assertEquals("mil", BrNumber.convertToWords("1000"));
    assertEquals("um milhão", BrNumber.convertToWords("1000000"));
    assertEquals("dois bilhões e um", BrNumber.convertToWords("2000000001"));
    assertEquals("novecentos e noventa e nove bilhões", BrNumber.convertToWords("999000000000"));
    assertEquals("um milhão mil e um", BrNumber.convertToWords("1001001"));
    assertEquals("cinco milhões e cem", BrNumber.convertToWords("5000100"));
    assertEquals("um milhão cento e um", BrNumber.convertToWords("1000101"));
    assertEquals("dois mil e quinze", BrNumber.convertToWords("2015"));
  }

  @Test
  void fourteenIsQuatorzeUnlessAskedForCatorze() {
    assertEquals("quatorze", BrNumber.convertToWords("14"));
    assertEquals("catorze", BrNumber.convertToWords("14", CATORZE));
    assertEquals("trinta e quatro", BrNumber.convertToWords("34"));
    assertEquals("cento e catorze", BrNumber.convertToWords("114", CATORZE));
  }

  @Test
  void feminineChangesOnlyUnitsAndTheMilClass() {
    assertEquals("uma", BrNumber.convertToWords("1", FEMININE));
    assertEquals("duas", BrNumber.convertToWords("2", FEMININE));
    assertEquals("duzentas e uma mil e uma", BrNumber.convertToWords("201001", FEMININE));
    assertEquals("um milhão", BrNumber.convertToWords("1000000", FEMININE));
    assertEquals("duas mil", BrNumber.convertToWords("2000", FEMININE));
    assertEquals("cem", BrNumber.convertToWords("100", FEMININE));
  }

  @Test
  void nullOptionsKeepTheDefaults() {
    Function<Gender, BrNumber.ConvertToWordsOptions.Builder> gender =
        BrNumber.ConvertToWordsOptions.builder()::gender;
    Function<Fourteen, BrNumber.ConvertToWordsOptions.Builder> fourteen =
        BrNumber.ConvertToWordsOptions.builder()::fourteen;
    var options = gender.apply(null).build();
    assertEquals("dois", BrNumber.convertToWords("2", options));
    assertEquals("quatorze", BrNumber.convertToWords("14", fourteen.apply(null).build()));
    assertEquals("quatorze", BrNumber.convertToWords("14", null));
  }

  @Test
  void trimsTheValueAndRejectsWhatIsNotDigits() {
    assertEquals("doze", BrNumber.convertToWords("  012 "));
    for (String bad : List.of("1,5", "1 000", "-1", "")) {
      BrasilInterfaceException e =
          assertThrows(BrasilInterfaceException.class, () -> BrNumber.convertToWords(bad));
      assertEquals(ErrorKind.INVALID_INPUT, e.getKind());
      assertEquals("number.R1", e.getRule());
    }
  }

  @Test
  void errorsCarryTheirKindAndRule() {
    BrasilInterfaceException shape =
        assertThrows(BrasilInterfaceException.class, () -> BrNumber.convertToWords(null));
    assertEquals(ErrorKind.INVALID_INPUT, shape.getKind());
    assertEquals("number.R1", shape.getRule());
    BrasilInterfaceException length =
        assertThrows(
            BrasilInterfaceException.class, () -> BrNumber.convertToWords("1".repeat(257)));
    assertEquals("number.R2", length.getRule());
    BrasilInterfaceException range =
        assertThrows(
            BrasilInterfaceException.class, () -> BrNumber.convertToWords("1000000000000"));
    assertEquals(ErrorKind.OUT_OF_RANGE, range.getKind());
    assertEquals("number.R10", range.getRule());
    assertEquals("number.convertToWords", range.getFunction());
  }
}
