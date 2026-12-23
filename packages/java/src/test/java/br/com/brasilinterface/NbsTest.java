package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Optional;
import org.jspecify.annotations.Nullable;
import org.junit.jupiter.api.Test;

class NbsTest {
  @Test
  void acceptsTheCodesOfTheTableWithTheDotsWithoutThemAndWithSpaces() {
    assertTrue(Nbs.isValid("1.0101.11.00"));
    assertTrue(Nbs.isValid("101011100"));
    assertTrue(Nbs.isValid(" 1 0101.11.00\n"));
    assertTrue(Nbs.isValid("1.0101..11.00"));
  }

  @Test
  void rejectsHeadingRowCodeOutsideTableDisputedCodeAndWrongShape() {
    assertFalse(Nbs.isValid("1.0101.2"));
    assertFalse(Nbs.isValid("1.0101.99.00"));
    assertFalse(Nbs.isValid("1.0402.11.10"));
    assertFalse(Nbs.isValid("1.0402.11.11"));
    assertFalse(Nbs.isValid("2.0101.11.00"));
    assertFalse(Nbs.isValid("1.0101.11"));
    assertFalse(Nbs.isValid("1-0101-11-00"));
    assertFalse(Nbs.isValid("１.0101.11.00"));
    assertFalse(Nbs.isValid(""));
  }

  @Test
  void givesFalseForNullOrOverCapWithoutThrowing() {
    assertFalse(Nbs.isValid(null));
    assertFalse(Nbs.isValid("1".repeat(257)));
  }

  @Test
  void returnsTheCodeAndTheTitle() {
    assertEquals(
        Optional.of(
            new Nbs.NbsInfo(
                "101011100",
                "Serviços de construção de edificações residenciais de um e dois pavimentos")),
        Nbs.get("1.0101.11.00"));
    assertEquals(
        "Serviços de instalação de maquinários, equipamentos, instrumentos e aparelhos "
            + "médico-hospitalares, óticos e de precisão",
        Nbs.get("1.2003.24.00").orElseThrow().title());
  }

  @Test
  void givesNoneForHeadingRowDisputedCodeWrongShapeEmptyAndNull() {
    assertEquals(Optional.empty(), Nbs.get("1.0101.2"));
    assertEquals(Optional.empty(), Nbs.get("1.0402.11.90"));
    assertEquals(Optional.empty(), Nbs.get("2.0101.11.00"));
    assertEquals(Optional.empty(), Nbs.get(""));
    assertEquals(Optional.empty(), Nbs.get(null));
  }

  @Test
  void formatsAsNnnnnNnNnAndNamesRuleOfWrongShape() {
    assertEquals("1.0101.11.00", Nbs.format("101011100"));
    assertEquals("1.0101.11.00", Nbs.format(" 1.0101.11.00 "));
    assertEquals("1.0402.11.10", Nbs.format("1.0402.11.10"));
    assertEquals("nbs.R4", ruleOf("1.0101.11"));
    assertEquals("nbs.R4", ruleOf("2.0101.11.00"));
    assertEquals("nbs.R4", ruleOf(null));
  }

  @Test
  void formatRaisesInvalidInputNamingTheFunction() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Nbs.format("1.0101.11"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("nbs.format", error.getFunction());
  }

  @Test
  void parseReturnsTheNineDigitFormWithoutCheckingTheTable() {
    assertEquals("101011100", Nbs.parse("1.0101.11.00"));
    assertEquals("104021110", Nbs.parse("1.0402.11.10"));
    assertEquals(
        "nbs.R4",
        assertThrows(BrasilInterfaceException.class, () -> Nbs.parse("2.0101.11.00")).getRule());
  }

  @Test
  void parseRaisesInvalidInputNamingTheFunction() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Nbs.parse("2.0101.11.00"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("nbs.parse", error.getFunction());
  }

  private static String ruleOf(@Nullable String value) {
    return assertThrows(BrasilInterfaceException.class, () -> Nbs.format(value)).getRule();
  }
}
