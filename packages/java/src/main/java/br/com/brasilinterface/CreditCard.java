package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** Payment card number, the PAN, with a Luhn check digit (creditCard.R1 to R7). */
public final class CreditCard {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(" ", false, Pattern.compile("[0-9]{12,19}"), "creditCard.R1");

  private CreditCard() {}

  /**
   * Whether the value is a card number of 12 to 19 digits whose Luhn sum is divisible by 10
   * (creditCard.R1 to R4). Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(CreditCard::luhn).isPresent();
  }

  /** Luhn (creditCard.R4): from the right, every second digit doubles and loses 9 above 9. */
  private static boolean luhn(String s) {
    int sum = 0;
    for (int i = 0; i < s.length(); i++) {
      int d = Digits.value(s.charAt(s.length() - 1 - i));
      if (i % 2 == 1) {
        d = d * 2 > 9 ? d * 2 - 9 : d * 2;
      }
      sum += d;
    }
    return sum % 10 == 0;
  }
}
