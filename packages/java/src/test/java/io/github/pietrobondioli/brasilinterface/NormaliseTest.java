package io.github.pietrobondioli.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class NormaliseTest {
  @Test
  void trimsUnicodeWhiteSpaceOnly() {
    assertTrue(Cpf.isValid(" 52998224725　"));
    // U+FEFF is not White_Space, so it is not trimmed and makes the value invalid.
    assertFalse(Cpf.isValid("﻿52998224725"));
  }

  @Test
  void rejectsInputLongerThan256CodePoints() {
    assertFalse(Cpf.isValid(" ".repeat(300) + "52998224725"));
  }

  @Test
  void foldsAsciiLettersOnlyForUpperCaseDomains() {
    assertEquals("12.ABC.345/01DE-35", Cnpj.format("12.abc.345/01de-35"));
    assertFalse(Cnpj.isValid("12çbc34501de35"));
  }

  @Test
  void rejectsUnicodeDigits() {
    assertFalse(Cpf.isValid("５２９８２２４７２５"));
  }
}
