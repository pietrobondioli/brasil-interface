package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class BankTest {
  @Test
  void findsParticipantByClearingCodeAfterTrimming() {
    Bank.BankInfo bb = Bank.getByCode(" 001 ").orElseThrow();
    assertEquals("00000000", bb.ispb());
    assertEquals("BCO DO BRASIL S.A.", bb.shortName());
    assertEquals("001", bb.code().orElseThrow());
    assertTrue(bb.participatesInCompe());
    assertEquals("2002-04-22", bb.startDate());
  }

  @Test
  void participantWithNoClearingCodeHasEmptyCodeAndNaoIsFalse() {
    Bank.BankInfo bacen = Bank.getByIspb("00038166").orElseThrow();
    assertTrue(bacen.code().isEmpty());
    assertFalse(bacen.participatesInCompe());
  }

  @Test
  void absentOrMalformedKeysAreEmpty() {
    assertTrue(Bank.getByCode("000").isEmpty());
    assertTrue(Bank.getByCode("n/a").isEmpty());
    assertTrue(Bank.getByCode(null).isEmpty());
    assertTrue(Bank.getByIspb("0000000a").isEmpty());
    assertTrue(Bank.getByIspb("99999999").isEmpty());
  }

  @Test
  void listHasAllParticipantsInIspbOrder() {
    assertEquals(474, Bank.list().size());
    assertEquals("00000000", Bank.list().get(0).ispb());
  }
}
