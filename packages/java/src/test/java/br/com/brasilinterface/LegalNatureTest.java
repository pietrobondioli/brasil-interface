package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Arrays;
import java.util.List;
import java.util.Optional;
import org.jspecify.annotations.Nullable;
import org.junit.jupiter.api.Test;

class LegalNatureTest {
  @Test
  void acceptsCodeWithOrWithoutHyphenAndWithSpacesAtTheEnds() {
    assertTrue(LegalNature.isValid("206-2"));
    assertTrue(LegalNature.isValid("2062"));
    assertTrue(LegalNature.isValid(" 2 06-2 "));
    assertTrue(
        LegalNature.isValid(
            new String(Character.toChars(0xA0)) + "2062" + new String(Character.toChars(0x3000))));
  }

  @Test
  void theCapCountsCodePointsBeforeTheTrim() {
    assertTrue(LegalNature.isValid("2062" + " ".repeat(252)));
    assertFalse(LegalNature.isValid(" ".repeat(253) + "2062"));
  }

  @Test
  void rejectsOtherCodesAndWrongShapes() {
    for (String v :
        List.of(
            "1000",
            "0000",
            "2062x",
            "206.2",
            "206-",
            "20622",
            "206",
            new String(new int[] {0xFF12, 0xFF10, 0xFF16, 0xFF12}, 0, 4),
            "2\n062",
            "",
            "2_062")) {
      assertFalse(LegalNature.isValid(v), v);
    }
  }

  @Test
  void givesFalseForNullNonTextAndOverCapWithoutThrowing() {
    assertFalse(LegalNature.isValid(null));
    assertFalse(LegalNature.isValid("2062".repeat(65)));
  }

  @Test
  void looksUpTheRecordAndItsCategory() {
    assertEquals(
        Optional.of(new LegalNature.LegalNatureInfo("2062", "Sociedade Empresária Limitada", "2")),
        LegalNature.get("2062"));
    assertEquals("1015", LegalNature.get("101-5").orElseThrow().code());
  }

  @Test
  void givesNoRecordOutsideTheTable() {
    assertEquals(Optional.empty(), LegalNature.get("1000"));
    assertEquals(Optional.empty(), LegalNature.get(null));
    assertEquals(Optional.empty(), LegalNature.getDescription("206"));
    assertEquals(Optional.of("Sociedade Empresária Limitada"), LegalNature.getDescription("206-2"));
  }

  @Test
  void formatPrintsTheHyphenAndChecksOnlyTheShape() {
    assertEquals("206-2", LegalNature.format("2062"));
    assertEquals("100-0", LegalNature.format("1000"));
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> LegalNature.format("206.2"));
    assertEquals(ErrorKind.INVALID_INPUT, e.getKind());
    assertEquals("legalNature.format", e.getFunction());
    assertEquals("legalNature.R8", e.getRule());
    assertThrows(BrasilInterfaceException.class, () -> LegalNature.format(null));
    assertThrows(BrasilInterfaceException.class, () -> LegalNature.format("2062".repeat(65)));
  }

  @Test
  void parseGivesTheFourDigitsOrNamesTheShapeRule() {
    assertEquals("2062", LegalNature.parse("206-2"));
    BrasilInterfaceException e =
        assertThrows(BrasilInterfaceException.class, () -> LegalNature.parse("20622"));
    assertEquals("legalNature.parse", e.getFunction());
    assertEquals("legalNature.R8", e.getRule());
  }

  @Test
  void generateGivesOneCodeOfTheTable() {
    for (int i = 0; i < 20; i++) {
      assertTrue(LegalNature.isValid(LegalNature.generate()));
    }
  }

  @Test
  void listGivesTheNinetyTwoRecordsInCodeOrder() {
    List<String> codes =
        LegalNature.list().stream().map(LegalNature.LegalNatureInfo::code).toList();
    assertEquals(92, codes.size());
    assertEquals(codes.stream().sorted().toList(), codes);
  }

  @Test
  void listByCategoryGivesOneCategoryAndTrimsIt() {
    assertEquals(32, LegalNature.listByCategory("1").size());
    assertEquals(6, LegalNature.listByCategory(" 4 ").size());
    assertEquals(32, LegalNature.listByCategory(" ".repeat(256) + "1").size());
    assertEquals(
        List.of("5"),
        LegalNature.listByCategory("5").stream()
            .map(LegalNature.LegalNatureInfo::category)
            .distinct()
            .toList());
  }

  @Test
  void listByCategoryRejectsAnythingThatIsNotOneToFiveAsInvalidArgument() {
    for (@Nullable String v :
        Arrays.asList(null, "0", "6", "", "15", "1.0", new String(Character.toChars(0x661)))) {
      BrasilInterfaceException e =
          assertThrows(BrasilInterfaceException.class, () -> LegalNature.listByCategory(v));
      assertEquals(ErrorKind.INVALID_ARGUMENT, e.getKind(), String.valueOf(v));
      assertEquals("legalNature.listByCategory", e.getFunction());
      assertEquals("legalNature.R10", e.getRule());
      assertEquals(Optional.of("category"), e.getField());
    }
  }
}
