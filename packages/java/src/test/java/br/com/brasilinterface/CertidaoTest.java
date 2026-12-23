package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import org.jspecify.annotations.Nullable;
import org.junit.jupiter.api.Test;

class CertidaoTest {
  @Test
  void formatBuildsTheMaskedFormFromTheSixteenDigits() {
    assertEquals("123456.2.0000001-88", Certidao.format("1234562000000188"));
    assertEquals("123456.3.0000001-88", Certidao.format("123456.3.0000001-88"));
    assertEquals("123456.2.0000001-88", Certidao.format(" 123456.2.0000001-88 "));
  }

  @Test
  void parseReturnsTheSixteenDigits() {
    assertEquals("1234562000000188", Certidao.parse("123456.2.0000001-88"));
    assertEquals("1234562000000188", Certidao.parse("1234562000000188"));
  }

  @Test
  void formatAndParseDoNotCheckTheCheckDigits() {
    assertEquals("123456.2.0000001-00", Certidao.format("123456.2.0000001-00"));
    assertEquals("1234562000000100", Certidao.parse("123456.2.0000001-00"));
  }

  @Test
  void theBookMustBeTwoOrThree() {
    assertEquals(
        "certidao.R3",
        assertThrows(BrasilInterfaceException.class, () -> Certidao.parse("1234564000000188"))
            .getRule());
    assertEquals(
        ErrorKind.INVALID_INPUT,
        assertThrows(BrasilInterfaceException.class, () -> Certidao.format("123456.1.0000001-88"))
            .getKind());
  }

  @Test
  void symbolInWrongPlaceOrSlashGivesRuleTwo() {
    assertEquals("certidao.R2", ruleOf(".23456.2.0000001-88"));
    assertEquals("certidao.R2", ruleOf("123456-2.0000001-88"));
    assertEquals("certidao.R2", ruleOf("123456.2.0000001/88"));
    assertEquals("certidao.R2", ruleOf("123456/2.0000001-88"));
    assertEquals("certidao.R2", ruleOf("123456 2.0000001-88"));
  }

  @Test
  void letterLengthOrNullGivesRuleOne() {
    assertEquals("certidao.R1", ruleOf("A23456.2.0000001-88"));
    assertEquals("certidao.R1", ruleOf("123456220000018"));
    assertEquals("certidao.R1", ruleOf("12345620000001889"));
    assertEquals("certidao.R1", ruleOf("1".repeat(257)));
    assertEquals("certidao.R1", ruleOf(null));
  }

  @Test
  void getInfoGivesTheFourFields() {
    Certidao.CertidaoInfo info = Certidao.getInfo("123456.2.0000001-88");
    assertEquals("123456", info.cns());
    assertEquals("2", info.book());
    assertEquals("0000001", info.number());
    assertEquals("88", info.checkDigits());
  }

  @Test
  void getInfoAcceptsTheEdgeWithCheckDigitNinetyEight() {
    assertEquals("98", Certidao.getInfo("970000.2.0000042-98").checkDigits());
  }

  @Test
  void getInfoRaisesInvalidCheckDigitForWrongDigits() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Certidao.getInfo("970000.2.0000042-01"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, error.getKind());
    assertEquals("certidao.R4", error.getRule());
    assertEquals("certidao.getInfo", error.getFunction());
  }

  @Test
  void getInfoChecksTheShapeFirst() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Certidao.getInfo("97000020000042"));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("certidao.R1", error.getRule());
  }

  @Test
  void formatRaisesInvalidInputForNull() {
    BrasilInterfaceException error =
        assertThrows(BrasilInterfaceException.class, () -> Certidao.format(null));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("certidao.format", error.getFunction());
  }

  private static String ruleOf(@Nullable String value) {
    return assertThrows(BrasilInterfaceException.class, () -> Certidao.parse(value)).getRule();
  }
}
