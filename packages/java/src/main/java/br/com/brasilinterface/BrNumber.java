package br.com.brasilinterface;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** Whole numbers in Brazilian Portuguese words (number.R1 to R11). */
public final class BrNumber {
  private static final String[] UNITS = {
    "",
    "um",
    "dois",
    "três",
    "quatro",
    "cinco",
    "seis",
    "sete",
    "oito",
    "nove",
    "dez",
    "onze",
    "doze",
    "treze",
    "",
    "quinze",
    "dezesseis",
    "dezessete",
    "dezoito",
    "dezenove"
  };
  private static final String[] TENS = {
    "", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"
  };
  private static final String[] HUNDREDS = {
    "",
    "cento",
    "duzentos",
    "trezentos",
    "quatrocentos",
    "quinhentos",
    "seiscentos",
    "setecentos",
    "oitocentos",
    "novecentos"
  };
  private static final String[] HUNDREDS_FEMININE = {
    "",
    "cento",
    "duzentas",
    "trezentas",
    "quatrocentas",
    "quinhentas",
    "seiscentas",
    "setecentas",
    "oitocentas",
    "novecentas"
  };
  // The classes from the largest: each power of ten and its scale words (number.R4, R7).
  private static final long[] POWERS = {1_000_000_000L, 1_000_000L, 1_000L, 1L};
  private static final String[] ONE = {"um bilhão", "um milhão", "mil", ""};
  private static final String[] MANY = {" bilhões", " milhões", " mil", ""};
  private static final int MAX_DIGITS = 12; // number.R10: below 10^12
  private static final Pattern DIGITS = Pattern.compile("[0-9]+");
  private static final Pattern LEADING_ZEROS = Pattern.compile("^0+(?=[0-9])");

  private BrNumber() {}

  /** Options for {@link #convertToWords(String, ConvertToWordsOptions)}. */
  public static final class ConvertToWordsOptions {
    private final Gender gender;
    private final Fourteen fourteen;

    private ConvertToWordsOptions(Gender gender, Fourteen fourteen) {
      this.gender = gender;
      this.fourteen = fourteen;
    }

    /** A builder with every option at its default. */
    public static Builder builder() {
      return new Builder();
    }

    /** Builds a {@link ConvertToWordsOptions}. */
    public static final class Builder {
      private Gender gender = Gender.MASCULINE;
      private Fourteen fourteen = Fourteen.QUATORZE;

      private Builder() {}

      /**
       * The gender of "um", "dois" and the hundreds in the units and mil classes. Default {@code
       * MASCULINE}.
       */
      public Builder gender(Gender value) {
        this.gender = value == null ? Gender.MASCULINE : value;
        return this;
      }

      /** The spelling of 14. Default {@code QUATORZE}. */
      public Builder fourteen(Fourteen value) {
        this.fourteen = value == null ? Fourteen.QUATORZE : value;
        return this;
      }

      /** Builds the options. */
      public ConvertToWordsOptions build() {
        return new ConvertToWordsOptions(gender, fourteen);
      }
    }
  }

  /** The whole number in words, with the default options (number.R1 to R11). */
  public static String convertToWords(@Nullable String value) {
    return convertToWords(value, ConvertToWordsOptions.builder().build());
  }

  /** The whole number in words, in lower case: {@code 1205} is {@code mil duzentos e cinco}. */
  public static String convertToWords(
      @Nullable String value, @Nullable ConvertToWordsOptions options) {
    String fn = "number.convertToWords";
    var trimmed = Normalise.bounded(value);
    if (trimmed.isEmpty()) {
      String rule = value == null ? "number.R1" : "number.R2";
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, fn, rule, fn + ": value is not digits");
    }
    if (!DIGITS.matcher(trimmed.get()).matches()) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, fn, "number.R1", fn + ": value is not digits");
    }
    String digits = LEADING_ZEROS.matcher(trimmed.get()).replaceFirst("");
    if (digits.length() > MAX_DIGITS) {
      throw new BrasilInterfaceException(
          ErrorKind.OUT_OF_RANGE, fn, "number.R10", fn + ": value is ten to the twelfth or more");
    }
    if ("0".equals(digits)) {
      return "zero";
    }
    boolean feminine = options != null && options.gender == Gender.FEMININE;
    String fourteen =
        options == null || options.fourteen == Fourteen.QUATORZE ? "quatorze" : "catorze";
    return wordsOf(Long.parseLong(digits), feminine, fourteen);
  }

  /** The words of a whole number from 1 to 10^12 - 1, with the joins of number.R6. */
  private static String wordsOf(long n, boolean feminine, String fourteen) {
    List<Integer> values = new ArrayList<>();
    List<String> texts = new ArrayList<>();
    for (int i = 0; i < POWERS.length; i++) {
      int value = (int) (n / POWERS[i] % 1000);
      if (value > 0) {
        values.add(value);
        boolean one = value == 1 && !ONE[i].isEmpty();
        texts.add(one ? ONE[i] : classWords(value, feminine && i >= 2, fourteen) + MANY[i]);
      }
    }
    StringBuilder words = new StringBuilder(texts.get(0));
    for (int k = 1; k < texts.size(); k++) {
      int value = values.get(k);
      boolean last = k == texts.size() - 1;
      words.append(last && (value < 100 || value % 100 == 0) ? " e " : " ").append(texts.get(k));
    }
    return words.toString();
  }

  /** A class of value 1 to 999 in words (number.R5). */
  private static String classWords(int value, boolean feminine, String fourteen) {
    if (value == 100) {
      return "cem";
    }
    List<String> parts = new ArrayList<>();
    int hundreds = value / 100;
    int rest = value % 100;
    if (hundreds > 0) {
      parts.add((feminine ? HUNDREDS_FEMININE : HUNDREDS)[hundreds]);
    }
    if (rest >= 20) {
      parts.add(TENS[rest / 10]);
      if (rest % 10 > 0) {
        parts.add(unitWord(rest % 10, feminine, fourteen));
      }
    } else if (rest > 0) {
      parts.add(unitWord(rest, feminine, fourteen));
    }
    return String.join(" e ", parts);
  }

  /** One word for 1 to 19, {@code fourteen} being the word for 14 (number.R5, R8, R9). */
  private static String unitWord(int n, boolean feminine, String fourteen) {
    if (n == 14) {
      return fourteen;
    }
    if (feminine && n == 1) {
      return "uma";
    }
    if (feminine && n == 2) {
      return "duas";
    }
    return UNITS[n];
  }
}
