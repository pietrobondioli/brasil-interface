package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.util.List;
import org.junit.jupiter.api.Test;

class AreaCodeTest {
  @Test
  void getByMunicipalityCodeTrimsAndRemovesSpaces() {
    assertEquals("69", AreaCode.getByMunicipalityCode("1100015").orElseThrow());
    assertEquals("69", AreaCode.getByMunicipalityCode(" 1100 015 ").orElseThrow());
    assertEquals("61", AreaCode.getByMunicipalityCode("5300108").orElseThrow());
  }

  @Test
  void getByMunicipalityCodeIsEmptyAndNeverThrows() {
    assertFalse(AreaCode.getByMunicipalityCode("").isPresent());
    assertFalse(AreaCode.getByMunicipalityCode("abc").isPresent());
    assertFalse(AreaCode.getByMunicipalityCode("110001").isPresent());
    assertFalse(AreaCode.getByMunicipalityCode("0000000").isPresent());
    assertFalse(AreaCode.getByMunicipalityCode(null).isPresent());
  }

  @Test
  void getInfoListsTheUfsSorted() {
    AreaCode.AreaCodeInfo info = AreaCode.getInfo(" 6 1 ");
    assertEquals("61", info.ddd());
    assertEquals(List.of("DF", "GO"), info.states());
    assertEquals(List.of("SP"), AreaCode.getInfo("11").states());
  }

  @Test
  void getInfoRaisesInvalidInputForShapeAndForAnUnknownDdd() {
    BrasilInterfaceException shape =
        assertThrows(BrasilInterfaceException.class, () -> AreaCode.getInfo("1"));
    assertEquals(ErrorKind.INVALID_INPUT, shape.getKind());
    assertEquals("areaCode.R4", shape.getRule());

    BrasilInterfaceException unknown =
        assertThrows(BrasilInterfaceException.class, () -> AreaCode.getInfo("10"));
    assertEquals(ErrorKind.INVALID_INPUT, unknown.getKind());
    assertEquals("areaCode.R1", unknown.getRule());
    assertEquals("areaCode.getInfo", unknown.getFunction());
  }

  @Test
  void getInfoRaisesInvalidInputOver256CodePoints() {
    // 255 spaces and 61 are 257 code points before trim (C-NORM-8), so the cap rejects them.
    BrasilInterfaceException over =
        assertThrows(
            BrasilInterfaceException.class, () -> AreaCode.getInfo(" ".repeat(255) + "61"));
    assertEquals(ErrorKind.INVALID_INPUT, over.getKind());
    assertEquals("areaCode.R4", over.getRule());
  }

  @Test
  void listByStateIsTheDddsOfTheUf() {
    assertEquals(
        List.of("41", "42", "43", "44", "45", "46", "47", "49"), AreaCode.listByState(" pr "));
  }

  @Test
  void listByStateRaisesInvalidArgumentForAnUnknownUf() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> AreaCode.listByState("XX"));
    assertEquals(ErrorKind.INVALID_ARGUMENT, error.getKind());
    assertEquals("uf", error.getField().orElseThrow());
    assertEquals("C-NORM-9", error.getRule());
  }
}
