package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class EmailTest {
  @Test
  void acceptsAddressesTheWhatwgSyntaxAllows() {
    assertTrue(Email.isValid("pietro@example.com"));
    assertTrue(Email.isValid("USER@EXAMPLE.COM"));
    assertTrue(Email.isValid("a@b"));
    assertTrue(Email.isValid("user@192.168.0.1"));
    assertTrue(Email.isValid("user@localhost"));
    assertTrue(Email.isValid(".a@example.com"));
    assertTrue(Email.isValid("a..b@example.com"));
    assertTrue(Email.isValid("user@xn--exemplo-9ta.com.br"));
  }

  @Test
  void trimsTheValueBeforeChecking() {
    assertTrue(Email.isValid("user@example.com "));
    assertTrue(Email.isValid("\tuser@example.com\u00a0"));
  }

  @Test
  void rejectsBrokenSyntax() {
    assertFalse(Email.isValid("userexample.com"));
    assertFalse(Email.isValid("@example.com"));
    assertFalse(Email.isValid("user@"));
    assertFalse(Email.isValid("user name@example.com"));
    assertFalse(Email.isValid("\"a b\"@example.com"));
    assertFalse(Email.isValid("user@@example.com"));
    assertFalse(Email.isValid("user@[192.168.0.1]"));
    assertFalse(Email.isValid("user@example.com."));
    assertFalse(Email.isValid("user@exa_mple.com"));
    assertFalse(Email.isValid("user@-example.com"));
    assertFalse(Email.isValid("user@example-.com"));
    assertFalse(Email.isValid("usuário@exemplo.com.br"));
  }

  @Test
  void labelIsAtMostSixtyThreeCharacters() {
    assertTrue(Email.isValid("user@" + "a".repeat(63) + ".com"));
    assertFalse(Email.isValid("user@" + "a".repeat(64) + ".com"));
  }

  @Test
  void theCapCountsTheRawValueBeforeTheTrim() {
    String valid256 = "a".repeat(244) + "@example.com";
    assertTrue(Email.isValid(valid256));
    assertFalse(Email.isValid(valid256 + "a"));
    assertFalse(Email.isValid(" " + valid256));
  }

  @Test
  void emptyBlankAndNonTextValuesAreFalse() {
    assertFalse(Email.isValid(""));
    assertFalse(Email.isValid("   "));
    assertFalse(Email.isValid(null));
  }
}
