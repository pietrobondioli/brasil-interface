package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.jspecify.annotations.Nullable;
import org.junit.jupiter.api.Test;

class NfseKeyTest {
  private static final String CNPJ = "35503082299999999000191000000000012326100000045674";
  private static final String CNPJ_ALNUM = "35503082212ABC34501DE350000000000001260700001A1B23";
  private static final String CPF = "355030821000529982247250000000000001260700001A1B22";
  private static final String CPF_LOWER = "355030821000529982247250000000000001260700001a1b22";

  @Test
  void acceptsValidCnpjAndCpfKeysWithSpacesAndLowerCaseRandomCode() {
    assertTrue(NfseKey.isValid(CNPJ));
    assertTrue(NfseKey.isValid("  " + CNPJ + " "));
    assertTrue(NfseKey.isValid(CNPJ_ALNUM));
    assertTrue(NfseKey.isValid(CPF));
    assertTrue(NfseKey.isValid(CPF_LOWER));
  }

  @Test
  void rejectsWrongCheckDigitWithoutRaising() {
    assertFalse(NfseKey.isValid(CNPJ.substring(0, 49) + "5"));
  }

  @Test
  void rejectsFederalIdOfWrongShape() {
    assertFalse(NfseKey.isValid(CNPJ.substring(0, 8) + "3" + CNPJ.substring(9)));
    assertEquals("nfseKey.R5", ruleOf(CNPJ.substring(0, 8) + "3" + CNPJ.substring(9)));
    assertEquals("nfseKey.R5", ruleOf(CPF.substring(0, 9) + "123" + CPF.substring(12)));
    assertEquals("nfseKey.R5", ruleOf(CPF.substring(0, 12) + "A" + CPF.substring(13)));
  }

  @Test
  void rejectsOtherShapesWithoutRaising() {
    assertFalse(NfseKey.isValid(""));
    assertFalse(NfseKey.isValid(null));
    assertFalse(NfseKey.isValid("NFS" + CNPJ));
    assertFalse(NfseKey.isValid(CNPJ.substring(1)));
    assertFalse(NfseKey.isValid("3550-" + CNPJ.substring(5)));
    assertFalse(NfseKey.isValid("1".repeat(257)));
  }

  @Test
  void formatAndParseRaiseInvalidInputWithTheRuleOfTheFailedCheck() {
    assertEquals("nfseKey.R1", ruleOf(""));
    assertEquals("nfseKey.R1", ruleOf(null));
    assertEquals("nfseKey.R1", ruleOf("1".repeat(257)));
    assertEquals("nfseKey.R1", ruleOf(CNPJ.substring(1)));
    assertEquals("nfseKey.R1", ruleOf("NFS" + CNPJ));
    assertEquals("nfseKey.R2", ruleOf("3550-" + CNPJ.substring(5)));
    assertEquals("nfseKey.R4", ruleOf("A" + CNPJ.substring(1)));
    assertEquals("nfseKey.R2", ruleOf("é" + CNPJ.substring(1)));
  }

  @Test
  void parseReturnsTheCanonicalFormWithoutCheckingTheCheckDigit() {
    assertEquals(CNPJ, NfseKey.parse("  " + CNPJ + " "));
    assertEquals(CPF, NfseKey.parse(CPF_LOWER));
    assertEquals(CNPJ.substring(0, 49) + "5", NfseKey.parse(CNPJ.substring(0, 49) + "5"));
  }

  @Test
  void getInfoReturnsFieldsOfValidKey() {
    assertEquals(
        new NfseKey.NfseKeyInfo(
            "3550308",
            "2",
            "2",
            "80449521000160",
            "0000000000123",
            "2026-10",
            "00000",
            "4567",
            "4"),
        NfseKey.getInfo(CNPJ));
    assertEquals(
        new NfseKey.NfseKeyInfo(
            "3550308",
            "2",
            "2",
            "12ABC34501DE35",
            "0000000000001",
            "2026-07",
            "00001",
            "A1B2",
            "3"),
        NfseKey.getInfo(CNPJ_ALNUM));
    assertEquals(
        new NfseKey.NfseKeyInfo(
            "3550308",
            "2",
            "1",
            "00052998224725",
            "0000000000001",
            "2026-07",
            "00001",
            "A1B2",
            "2"),
        NfseKey.getInfo(CPF));
  }

  @Test
  void getInfoRaisesInvalidCheckDigitWithTheRuleOfR8() {
    BrasilInterfaceException error =
        assertThrows(
            BrasilInterfaceException.class, () -> NfseKey.getInfo(CNPJ.substring(0, 49) + "5"));
    assertEquals(ErrorKind.INVALID_CHECK_DIGIT, error.getKind());
    assertEquals("nfseKey.getInfo", error.getFunction());
    assertEquals("nfseKey.R8", error.getRule());
  }

  @Test
  void getInfoRaisesInvalidInputForWrongFederalId() {
    BrasilInterfaceException error =
        assertThrows(
            BrasilInterfaceException.class,
            () -> NfseKey.getInfo(CNPJ.substring(0, 8) + "3" + CNPJ.substring(9)));
    assertEquals(ErrorKind.INVALID_INPUT, error.getKind());
    assertEquals("nfseKey.getInfo", error.getFunction());
    assertEquals("nfseKey.R5", error.getRule());
  }

  private static String ruleOf(@Nullable String value) {
    return assertThrows(BrasilInterfaceException.class, () -> NfseKey.parse(value)).getRule();
  }
}
