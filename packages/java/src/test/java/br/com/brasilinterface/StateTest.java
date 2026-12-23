package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.Test;

class StateTest {
  @Test
  void looksUpByIbgeCodeAfterTrimming() {
    assertEquals(
        Optional.of(new State.StateInfo("35", "SP", "São Paulo", "SE")),
        State.getByIbgeCode(" 35 "));
    assertEquals("São Paulo", State.getNameByCode("35").orElseThrow());
  }

  @Test
  void overCapIbgeCodeGivesNone() {
    assertTrue(State.getByIbgeCode("35" + " ".repeat(300)).isEmpty());
  }

  @Test
  void absentOrMalformedCodesGiveNone() {
    assertTrue(State.getByIbgeCode("99").isEmpty());
    assertTrue(State.getByIbgeCode("3").isEmpty());
    assertTrue(State.getByIbgeCode("003").isEmpty());
    assertTrue(State.getByIbgeCode("SP").isEmpty());
    assertTrue(State.getByIbgeCode(null).isEmpty());
    assertTrue(State.getNameByCode("99").isEmpty());
  }

  @Test
  void findsCodeByNameIgnoringAccentsCaseAndRepeatedSpaces() {
    assertEquals("15", State.getCodeByName("Para").orElseThrow());
    assertEquals("15", State.getCodeByName("PARÁ").orElseThrow());
    assertEquals("35", State.getCodeByName("  São   Paulo ").orElseThrow());
    assertEquals("35", State.getCodeByName("sao  paulo").orElseThrow());
    assertEquals("51", State.getCodeByName("Mato Grosso").orElseThrow());
  }

  @Test
  void nameLookupHasNoPartialMatchAndNoneForEmptyOrNull() {
    assertTrue(State.getCodeByName("Par").isEmpty());
    assertTrue(State.getCodeByName("Fernando de Noronha").isEmpty());
    assertTrue(State.getCodeByName("   ").isEmpty());
    assertTrue(State.getCodeByName(null).isEmpty());
  }

  @Test
  void timezoneIsTheOffsetOfTheUf() {
    assertEquals("-05:00", State.getTimezone("AC"));
    assertEquals("-03:00", State.getTimezone("sp"));
    assertEquals("-04:00", State.getTimezone(" MS "));
    assertEquals("-03:00", State.getTimezone("SP" + " ".repeat(300)));
  }

  @Test
  void timezoneOfAmazonasIsUnsupported() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> State.getTimezone("AM"));
    assertEquals(ErrorKind.UNSUPPORTED, error.getKind());
    assertEquals("state.R11", error.getRule());
  }

  @Test
  void timezoneOfAnUnknownUfIsInvalidArgument() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> State.getTimezone("XX"));
    assertEquals(ErrorKind.INVALID_ARGUMENT, error.getKind());
    assertEquals(Optional.of("uf"), error.getField());
  }

  @Test
  void nullUfOrRegionIsInvalidArgument() {
    BrasilInterfaceException uf =
        assertThrows(BrasilInterfaceException.class, () -> State.getTimezone(null));
    assertEquals(ErrorKind.INVALID_ARGUMENT, uf.getKind());
    assertEquals(Optional.of("uf"), uf.getField());
    assertEquals("state.R5", uf.getRule());

    BrasilInterfaceException region =
        assertThrows(BrasilInterfaceException.class, () -> State.listByRegion(null));
    assertEquals(ErrorKind.INVALID_ARGUMENT, region.getKind());
    assertEquals(Optional.of("region"), region.getField());
    assertEquals("state.R6", region.getRule());
  }

  @Test
  void capitalIsTheMunicipalityOfTheUf() {
    assertEquals("São Paulo", State.getCapital("SP"));
    assertEquals("Brasília", State.getCapital("df"));
    assertEquals("Rio Branco", State.getCapital(" AC "));
  }

  @Test
  void capitalOfAmazonasIsManausNotUnsupported() {
    assertEquals("Manaus", State.getCapital("AM"));
  }

  @Test
  void capitalOfAnUnknownUfIsInvalidArgument() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> State.getCapital("XX"));
    assertEquals(ErrorKind.INVALID_ARGUMENT, error.getKind());
    assertEquals(Optional.of("uf"), error.getField());
    assertEquals("state.R5", error.getRule());
  }

  @Test
  void listHasEveryUfInCodeOrder() {
    List<State.StateInfo> all = State.list();
    assertEquals(27, all.size());
    assertEquals("11", all.get(0).ibgeCode());
    assertEquals("DF", all.get(26).uf());
  }

  @Test
  void listByRegionReturnsItsUfsInCodeOrder() {
    List<String> southeast = State.listByRegion("SE").stream().map(State.StateInfo::uf).toList();
    assertEquals(List.of("MG", "ES", "RJ", "SP"), southeast);
    assertEquals(7, State.listByRegion(" n ").size());
    assertEquals(7, State.listByRegion("N" + " ".repeat(300)).size());
  }

  @Test
  void listByRegionRejectsAnUnknownRegion() {
    for (String bad : new String[] {"XX", "", null, "ſ"}) {
      BrasilInterfaceException error =
          assertThrows(BrasilInterfaceException.class, () -> State.listByRegion(bad));
      assertEquals(ErrorKind.INVALID_ARGUMENT, error.getKind());
      assertEquals(Optional.of("region"), error.getField());
      assertEquals("state.R6", error.getRule());
    }
  }

  @Test
  void getRegionsGivesTheFiveRegionsInCodeOrder() {
    assertEquals(
        List.of(
            new State.RegionInfo("CO", "Centro-Oeste"),
            new State.RegionInfo("N", "Norte"),
            new State.RegionInfo("NE", "Nordeste"),
            new State.RegionInfo("S", "Sul"),
            new State.RegionInfo("SE", "Sudeste")),
        State.getRegions());
  }
}
