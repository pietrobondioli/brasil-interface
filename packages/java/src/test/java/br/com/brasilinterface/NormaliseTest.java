package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.function.Function;
import org.junit.jupiter.api.Test;

class NormaliseTest {
  @Test
  void trimsUnicodeWhiteSpaceOnly() {
    assertTrue(Cpf.isValid("\u00A017286809725\u3000"));
    // U+FEFF is not White_Space, so it is not trimmed and makes the value invalid.
    assertFalse(Cpf.isValid("﻿17286809725"));
  }

  @Test
  void rejectsInputLongerThan256CodePoints() {
    assertFalse(Cpf.isValid(" ".repeat(300) + "17286809725"));
  }

  @Test
  void foldsAsciiLettersOnlyForUpperCaseDomains() {
    assertEquals("12.ABC.345/01DE-35", Cnpj.format("12.abc.345/01de-35"));
    assertFalse(Cnpj.isValid("12çbc34501de35"));
  }

  @Test
  void rejectsUnicodeDigits() {
    assertFalse(Cpf.isValid("１７２８６８０９７２"));
  }

  @Test
  void trimsEveryWhiteSpaceCodePoint() {
    for (int cp : WHITE_SPACE) {
      String ws = String.valueOf((char) cp);
      assertEquals("17286809725", Cpf.parse(ws + "17286809725" + ws));
    }
  }

  @Test
  void keepsTheCodePointsNextToWhiteSpaceAsContent() {
    for (int cp : NEXT_TO_WHITE_SPACE) {
      BrasilInterfaceException e =
          assertThrows(
              BrasilInterfaceException.class,
              () -> Cpf.parse(String.valueOf((char) cp) + "17286809725"));
      assertEquals(ErrorKind.INVALID_INPUT, e.getKind());
    }
  }

  @Test
  void treatsNullAsAnInvalidValue() {
    Function<String, Boolean> isValid = Cpf::isValid;
    assertFalse(isValid.apply(null));
  }

  /** Unicode White_Space (C-NORM-2). */
  private static final int[] WHITE_SPACE = {
    0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x20, 0x85, 0xA0, 0x1680, 0x2000, 0x2001, 0x2002, 0x2003, 0x2004,
    0x2005, 0x2006, 0x2007, 0x2008, 0x2009, 0x200A, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000
  };

  /** Code points just outside White_Space, on either side of each range. */
  private static final int[] NEXT_TO_WHITE_SPACE = {
    0x00, 0x08, 0x0E, 0x1F, 0x21, 0x84, 0x86, 0x9F, 0xA1, 0x167F, 0x1681, 0x1FFF, 0x200B, 0x2027,
    0x202A, 0x202E, 0x2030, 0x205E, 0x2060, 0x2FFF, 0x3001, 0xFEFF
  };
}
