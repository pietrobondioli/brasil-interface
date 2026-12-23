package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import org.junit.jupiter.api.Test;

class TextTest {
  private static final String ASTRAL = new String(Character.toChars(0x10428));

  @Test
  void capitalizesOnlyTheFirstLetter() {
    assertEquals("José da silva", Text.capitalize("josé da silva"));
    assertEquals("Ápice", Text.capitalize("ápice"));
    assertEquals("Ação", Text.capitalize("ação"));
    assertEquals("ı", Text.capitalize("ı"));
    assertEquals("ßa", Text.capitalize("ßa"));
    assertEquals("1a", Text.capitalize("1a"));
    assertEquals("", Text.capitalize(""));
  }

  @Test
  void keepsTheWhitespaceAndAnAstralFirstLetter() {
    assertEquals("  x", Text.capitalize("  x"));
    assertEquals(ASTRAL + "a", Text.capitalize(ASTRAL + "a"));
  }

  @Test
  void removesTheAccentsOfThePortugueseLetters() {
    assertEquals("acao", Text.removeAccents("ação"));
    assertEquals("ACAO", Text.removeAccents("AÇÃO"));
    assertEquals("aaaaacoeeioouu", Text.removeAccents("áàâãäçôéêíóõú" + "ü"));
    assertEquals("AAAAACEEIOOOUU", Text.removeAccents("ÁÀÂÃÄÇÉÊÍÓÔÕÚÜ"));
    assertEquals("ı ß ñ", Text.removeAccents("ı ß ñ"));
    assertEquals("a" + ASTRAL, Text.removeAccents("a" + ASTRAL));
    assertEquals("", Text.removeAccents(""));
  }

  @Test
  void capsTheLengthAtTwoHundredFiftySixCodePoints() {
    String full = "a".repeat(256);
    assertEquals("A" + "a".repeat(255), Text.capitalize(full));
    assertEquals(ASTRAL.repeat(256), Text.capitalize(ASTRAL.repeat(256)));
    assertThrows(BrasilInterfaceException.class, () -> Text.capitalize("a".repeat(257)));
    assertThrows(BrasilInterfaceException.class, () -> Text.removeAccents(ASTRAL.repeat(257)));
  }

  @Test
  void rejectsNullWithTheRuleOfTheShape() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Text.capitalize(null));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("text.R5", error.getRule());
    assertThrows(BrasilInterfaceException.class, () -> Text.removeAccents(null));
  }

  @Test
  void loneSurrogateIsNotTextButPairIs() {
    String high = String.valueOf((char) 0xD800);
    String low = String.valueOf((char) 0xDC00);
    assertThrows(BrasilInterfaceException.class, () -> Text.capitalize(high + "a"));
    assertThrows(BrasilInterfaceException.class, () -> Text.removeAccents("a" + low));
    assertEquals(ASTRAL, Text.capitalize(ASTRAL));
  }

  @Test
  void theLastLoneLowSurrogateIsNotTextEither() {
    String low = String.valueOf((char) 0xDFFF);
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Text.capitalize("a" + low));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("text.R5", error.getRule());
  }
}
