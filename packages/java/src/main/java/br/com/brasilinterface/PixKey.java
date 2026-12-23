package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * Pix keys: phone, e-mail, CPF, CNPJ and random key formats (pixKey.R1 to R9). Checks the format
 * only, not the DICT registration. A CPF or CNPJ key has its check digits checked here (DEC-303).
 */
public final class PixKey {
  // pixKey.R2: a phone key's DDD is one of the 67 codes of the table (strict mode, DEC-65).
  private static final Pattern PHONE = Pattern.compile("\\+55[1-9]{2}9[0-9]{8}");
  // DEC-304: printable ASCII with no space; the "@" is checked by R9 on its own.
  private static final Pattern EMAIL = Pattern.compile("[\\x21-\\x7E]+");
  private static final int EMAIL_MAX = 77;
  private static final Pattern CPF = Pattern.compile("[0-9]{11}");
  private static final Pattern CNPJ = Pattern.compile("[0-9A-Z]{14}");
  private static final Pattern RANDOM =
      Pattern.compile("[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}");
  private static final int[] CPF_DV1 = {10, 9, 8, 7, 6, 5, 4, 3, 2};
  private static final int[] CPF_DV2 = {11, 10, 9, 8, 7, 6, 5, 4, 3, 2};
  private static final int[] CNPJ_DV1 = {5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2};
  private static final int[] CNPJ_DV2 = {6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2};

  private static final List<String> DDDS =
      Rows.of(PixKeyAreaCodesData.ROWS).stream().map(row -> row[0]).toList();

  private PixKey() {}

  /**
   * The type of a valid key: {@code phone}, {@code email}, {@code cpf}, {@code cnpj} or {@code
   * random}.
   */
  public record PixKeyInfo(String type) {}

  /** The type of a value that passes its format, or null with the rule it fails. */
  private record Reading(@Nullable String type, String rule) {
    static Reading of(String type) {
      return new Reading(type, "");
    }

    static Reading failed(String rule) {
      return new Reading(null, rule);
    }
  }

  /** Whether the value is a Pix key of one of the five types. Never throws for a bad value. */
  public static boolean isValid(@Nullable String value) {
    return reading(value).type() != null;
  }

  /**
   * The type of a key that is valid by format. Throws {@link BrasilInterfaceException} (invalid
   * input) for any other value, with the rule it fails.
   */
  public static PixKeyInfo getInfo(@Nullable String value) {
    Reading r = reading(value);
    if (r.type() == null) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT,
          "pixKey.getInfo",
          r.rule(),
          "pixKey.getInfo: the value is not a Pix key");
    }
    return new PixKeyInfo(r.type());
  }

  private static Reading reading(@Nullable String value) {
    Optional<String> bounded = Normalise.bounded(value);
    if (bounded.isEmpty()) {
      return Reading.failed("pixKey.R1");
    }
    String s = bounded.get();
    if (s.startsWith("+")) {
      boolean ok = PHONE.matcher(s).matches() && DDDS.contains(s.substring(3, 5));
      return ok ? Reading.of("phone") : Reading.failed("pixKey.R2");
    }
    if (s.contains("@")) {
      return email(s);
    }
    int length = s.codePointCount(0, s.length());
    if (length == 11) {
      return cpfOk(s) ? Reading.of("cpf") : Reading.failed("pixKey.R4");
    }
    if (length == 14) {
      return cnpjOk(s) ? Reading.of("cnpj") : Reading.failed("pixKey.R5");
    }
    if (length == 36) {
      return RANDOM.matcher(s).matches() ? Reading.of("random") : Reading.failed("pixKey.R6");
    }
    return Reading.failed("pixKey.R1");
  }

  /**
   * A key with exactly one "@", both sides not empty (R9), printable and at most 77 characters
   * (R3).
   */
  private static Reading email(String s) {
    String[] parts = s.split("@", -1);
    if (parts.length != 2 || parts[0].isEmpty() || parts[1].isEmpty()) {
      return Reading.failed("pixKey.R9");
    }
    boolean ok = EMAIL.matcher(s).matches() && s.length() <= EMAIL_MAX;
    return ok ? Reading.of("email") : Reading.failed("pixKey.R3");
  }

  /** Eleven digits, not all the same, with the two check digits of a CPF (R4). DEC-303. */
  private static boolean cpfOk(String s) {
    return CPF.matcher(s).matches()
        && !Digits.allSame(s)
        && checkDigitOk(s, 9, CPF_DV1)
        && checkDigitOk(s, 10, CPF_DV2);
  }

  /** Fourteen characters 0-9 and A-Z, with the two check digits of a CNPJ (R5). DEC-303. */
  private static boolean cnpjOk(String s) {
    return CNPJ.matcher(s).matches()
        && checkDigitOk(s, 12, CNPJ_DV1)
        && checkDigitOk(s, 13, CNPJ_DV2);
  }

  /** Whether the character at {@code at} is the mod-11 check of the characters before it. */
  private static boolean checkDigitOk(String s, int at, int[] weights) {
    return Digits.mod11(Digits.weightedSum(s, 0, weights)) == Digits.value(s.charAt(at));
  }
}
