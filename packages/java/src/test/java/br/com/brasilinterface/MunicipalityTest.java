package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import org.junit.jupiter.api.Test;

class MunicipalityTest {
  @Test
  void listHasEveryMunicipalityInCodeOrder() {
    List<Municipality.MunicipalityInfo> all = Municipality.list();
    assertEquals(5571, all.size());
    assertEquals(
        new Municipality.MunicipalityInfo("1100015", "Alta Floresta D'Oeste", "RO"), all.get(0));
    assertEquals(
        new Municipality.MunicipalityInfo("5300108", "Brasília", "DF"), all.get(all.size() - 1));
  }

  @Test
  void listByAreaCodeHasTheMunicipalitiesOfTheDdd() {
    List<Municipality.MunicipalityInfo> rows = Municipality.listByAreaCode(" 61 ");
    assertFalse(rows.isEmpty());
    assertTrue(rows.stream().allMatch(m -> "DF".equals(m.uf()) || "GO".equals(m.uf())));
  }

  @Test
  void listByAreaCodeRaisesInvalidInputForBadShapeOrUnknownDdd() {
    for (String value : List.of("1", "6.1", "10")) {
      BrasilInterfaceException error =
          assertThrows(BrasilInterfaceException.class, () -> Municipality.listByAreaCode(value));
      assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
      assertEquals("municipality.R11", error.getRule());
    }
  }
}
