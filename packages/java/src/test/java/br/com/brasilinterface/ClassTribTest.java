package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Optional;
import org.junit.jupiter.api.Test;

class ClassTribTest {
  @Test
  void acceptsTheSixDigitsWithSpacesAtAnyPlaceAndAtTheEnds() {
    assertTrue(ClassTrib.isValid("000001"));
    assertTrue(ClassTrib.isValid(" 410999 "));
    assertTrue(ClassTrib.isValid("41 0999"));
    assertTrue(ClassTrib.isValid("000006"));
  }

  @Test
  void keepsAnEndedCodeValidWithItsEndDate() {
    assertTrue(ClassTrib.isValid("220001"));
    ClassTrib.ClassTribInfo info = ClassTrib.get("220001").orElseThrow();
    assertEquals("2025-05-05", info.validFrom());
    assertEquals(Optional.of("2026-01-01"), info.validUntil());
  }

  @Test
  void rejectsCodesOffThePageWrongLengthsHyphensDotsAndLetters() {
    assertFalse(ClassTrib.isValid("000007"));
    assertFalse(ClassTrib.isValid("999999"));
    assertFalse(ClassTrib.isValid("000-001"));
    assertFalse(ClassTrib.isValid("000.001"));
    assertFalse(ClassTrib.isValid("00001"));
    assertFalse(ClassTrib.isValid("0000é1"));
    assertFalse(ClassTrib.isValid(""));
    assertFalse(ClassTrib.isValid(null));
  }

  @Test
  void givesFalseForAnOverCapValueWithoutThrowing() {
    assertFalse(ClassTrib.isValid("0".repeat(257)));
  }

  @Test
  void returnsTheRecordOfCodeWithItsCst() {
    assertEquals(
        Optional.of(
            new ClassTrib.ClassTribInfo(
                "550029",
                "Zona de Processamento de Exportação",
                "550",
                "2026-01-01",
                Optional.empty())),
        ClassTrib.get("550029"));
    ClassTrib.ClassTribInfo info = ClassTrib.get("41 0999").orElseThrow();
    assertEquals("410999", info.code());
    assertEquals("410", info.cst());
  }

  @Test
  void givesNoneForUnknownCodeMalformedKeyAndNull() {
    assertEquals(Optional.empty(), ClassTrib.get("000007"));
    assertEquals(Optional.empty(), ClassTrib.get("000-001"));
    assertEquals(Optional.empty(), ClassTrib.get("0".repeat(257)));
    assertEquals(Optional.empty(), ClassTrib.get(null));
  }
}
