package br.com.brasilinterface;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class CreditCardTest {
  @Test
  void checksLuhnOverTwelveToNineteenDigits() {
    assertTrue(CreditCard.isValid("4242424242424242"));
    assertTrue(CreditCard.isValid("4242 4242 4242 4242"));
    assertTrue(CreditCard.isValid("  378282246310005  "));
    assertTrue(CreditCard.isValid("424242424242"));
    assertTrue(CreditCard.isValid("4242424242424242428"));
    assertFalse(CreditCard.isValid("4242424242424243"));
    assertFalse(CreditCard.isValid("42424242424"));
    assertFalse(CreditCard.isValid("42424242424242424242"));
  }

  @Test
  void onlyTheSpaceSeparates() {
    assertFalse(CreditCard.isValid("4242-4242-4242-4242"));
    assertFalse(CreditCard.isValid("4242\t4242 4242 4242"));
    assertFalse(CreditCard.isValid("4242a42424242424"));
    assertFalse(CreditCard.isValid("４２４２４２４２４２４２４２４２"));
  }

  @Test
  void badInputIsFalseAndNeverThrows() {
    assertFalse(CreditCard.isValid(null));
    assertFalse(CreditCard.isValid(""));
    assertFalse(CreditCard.isValid("   "));
    assertFalse(CreditCard.isValid("4".repeat(300)));
  }
}
