package br.com.brasilinterface;

import java.security.SecureRandom;
import java.util.Random;

/** Digit arithmetic and test-data helpers shared by every domain. */
final class Digits {
  static final String DIGITS = "0123456789";
  static final String ALNUM_UPPER = DIGITS + "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

  /** The random source for generated test data. Tests replace it to make generation repeatable. */
  static Random source = new SecureRandom();

  private Digits() {}

  /** Character value: the code minus 48, so 0-9 give 0-9 and A-Z give 17-42 (CNPJ R4). */
  static int value(char c) {
    return c - '0';
  }

  /** Sum of character values times weights, the weights applied from {@code offset} on. */
  static int weightedSum(String s, int offset, int... weights) {
    int sum = 0;
    for (int i = 0; i < weights.length; i++) {
      sum += value(s.charAt(offset + i)) * weights[i];
    }
    return sum;
  }

  /** Mod-11 check digit (CPF R3, CNPJ R5, PIS R4): 0 for remainder 0 or 1, else 11 minus it. */
  static int mod11(int sum) {
    int r = sum % 11;
    return r < 2 ? 0 : 11 - r;
  }

  /** Weights 2 to 9 cycling from the right, the last character weighing 2 (NF-e R5, NFS-e R8). */
  static int[] weightsFromRight(int n) {
    int[] weights = new int[n];
    for (int i = 0; i < n; i++) {
      weights[i] = (n - 1 - i) % 8 + 2;
    }
    return weights;
  }

  /** The check digit of a key body (NF-e R5, NFS-e R8): mod 11 of the weighted sum. */
  static int keyCheckDigit(String body) {
    return mod11(weightedSum(body, 0, weightsFromRight(body.length())));
  }

  static boolean allSame(String s) {
    return s.chars().distinct().count() == 1;
  }

  /** Uniform random integer in [0, n). */
  static int randomIndex(int n) {
    return source.nextInt(n);
  }

  /** {@code n} characters drawn uniformly from {@code alphabet}. */
  static String random(int n, String alphabet) {
    StringBuilder out = new StringBuilder(n);
    for (int i = 0; i < n; i++) {
      out.append(alphabet.charAt(randomIndex(alphabet.length())));
    }
    return out.toString();
  }

  /** Writes {@code chars} into {@code pattern}: each {@code d} takes the next character. */
  static String mask(String pattern, String chars) {
    StringBuilder out = new StringBuilder(pattern.length());
    int next = 0;
    for (int i = 0; i < pattern.length(); i++) {
      char c = pattern.charAt(i);
      if (c == 'd') {
        out.append(chars.charAt(next));
        next++;
      } else {
        out.append(c);
      }
    }
    return out.toString();
  }
}
