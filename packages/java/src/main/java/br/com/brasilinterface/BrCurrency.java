package br.com.brasilinterface;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import org.jspecify.annotations.Nullable;

/** Brazilian real amounts: the formatted value and the words (currency.R1 to R23). */
public final class BrCurrency {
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
    "quatorze",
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
  // One of each class of three digits: the word for one, then the word that follows the others.
  private static final String[] ONE = {"um bilhão", "um milhão", "mil", "um"};
  private static final String[] MANY = {" bilhões", " milhões", " mil", ""};
  private static final int MAX_DIGITS = 12; // R16: below one trillion
  private static final Pattern AMOUNT = Pattern.compile("0*([0-9]+)(?:\\.([0-9]{1,2}))?");
  private static final Pattern DISPLAY =
      Pattern.compile("(?:R\\$ )?([0-9]{1,3}(?:\\.[0-9]{3})+|[0-9]+),([0-9]{2})");
  private static final Pattern GROUPED = Pattern.compile("(?:R\\$ )?[0-9.]+,[0-9]{2}");
  private static final Pattern LEADING_ZEROS = Pattern.compile("^0+(?=[0-9])");

  private BrCurrency() {}

  /** Options for {@link #convertToWords(String, ConvertToWordsOptions)}. */
  public static final class ConvertToWordsOptions {
    private final Fourteen fourteen;

    private ConvertToWordsOptions(Fourteen fourteen) {
      this.fourteen = fourteen;
    }

    /** A builder with every option at its default. */
    public static Builder builder() {
      return new Builder();
    }

    /** Builds a {@link ConvertToWordsOptions}. */
    public static final class Builder {
      private Fourteen fourteen = Fourteen.QUATORZE;

      private Builder() {}

      /** The spelling of 14 in every place it appears. Default {@code QUATORZE}. */
      public Builder fourteen(Fourteen value) {
        this.fourteen = value == null ? Fourteen.QUATORZE : value;
        return this;
      }

      /** Builds the options. */
      public ConvertToWordsOptions build() {
        return new ConvertToWordsOptions(fourteen);
      }
    }
  }

  /** An amount: whole reais with no leading zeros, and two digits of centavos. */
  private record Amount(String whole, String cents) {}

  /** The value as {@code R$ 1.234,50} (currency.R1, R2, R14). */
  public static String format(@Nullable String value) {
    Amount a = amountOf("currency.format", value);
    return "R$ " + thousands(a.whole()) + "," + a.cents();
  }

  /** The amount in Portuguese words, with the default spelling of 14 (currency.R9 to R19). */
  public static String convertToWords(@Nullable String value) {
    return convertToWords(value, ConvertToWordsOptions.builder().build());
  }

  /** The amount in Portuguese words (currency.R9 to R19). */
  public static String convertToWords(@Nullable String value, ConvertToWordsOptions options) {
    String fn = "currency.convertToWords";
    String fourteen =
        options == null || options.fourteen == Fourteen.QUATORZE ? "quatorze" : "catorze";
    Amount a = amountOf(fn, value);
    if (a.whole().length() > MAX_DIGITS) {
      throw new BrasilInterfaceException(
          ErrorKind.OUT_OF_RANGE, fn, "currency.R16", fn + ": value is one trillion or more");
    }
    List<String> parts = new ArrayList<>();
    if (!"0".equals(a.whole())) {
      parts.add(wholeWords(a.whole(), fourteen) + ("1".equals(a.whole()) ? " real" : " reais"));
    }
    if (!"00".equals(a.cents())) {
      parts.add(
          smallWords(Integer.parseInt(a.cents()), fourteen)
              + ("01".equals(a.cents()) ? " centavo" : " centavos"));
    }
    return parts.isEmpty() ? "zero reais" : String.join(" e ", parts);
  }

  /**
   * The canonical form of a display amount (R20 to R23): {@code R$ 1.234,56} is {@code 1234.56}.
   */
  public static String parse(@Nullable String value) {
    String fn = "currency.parse";
    if (value == null) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, fn, "currency.R20", fn + ": value is not text");
    }
    Optional<String> bounded = Normalise.bounded(value);
    if (bounded.isEmpty()) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, fn, "currency.R23", fn + ": value is over 256 code points");
    }
    String s = bounded.get();
    Matcher m = DISPLAY.matcher(s);
    if (!m.matches()) {
      String rule = GROUPED.matcher(s).matches() ? "currency.R21" : "currency.R20";
      if (s.contains("-")) {
        rule = "currency.R23";
      }
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, fn, rule, fn + ": value is not an amount like R$ 1.234,56");
    }
    String whole = LEADING_ZEROS.matcher(m.group(1).replace(".", "")).replaceFirst("");
    return whole + "." + m.group(2);
  }

  /** The amount of a decimal string (R1, R2, R14, R19), or {@code INVALID_INPUT}. */
  private static Amount amountOf(String fn, @Nullable String value) {
    Matcher m = AMOUNT.matcher(Normalise.bounded(value).orElse(""));
    if (!m.matches()) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, fn, "currency.R1", fn + ": value is not an amount like 1234.5");
    }
    String cents = Optional.ofNullable(m.group(2)).orElse("");
    return new Amount(m.group(1), (cents + "00").substring(0, 2));
  }

  /** Inserts a dot before every group of three digits, counted from the right. */
  private static String thousands(String digits) {
    StringBuilder out = new StringBuilder();
    for (int i = 0; i < digits.length(); i++) {
      if (i > 0 && (digits.length() - i) % 3 == 0) {
        out.append('.');
      }
      out.append(digits.charAt(i));
    }
    return out.toString();
  }

  /** 1 to 999 in words, {@code fourteen} being the word for 14. */
  private static String smallWords(int n, String fourteen) {
    if (n == 100) {
      return "cem";
    }
    List<String> words = new ArrayList<>();
    if (n >= 100) {
      words.add(HUNDREDS[n / 100]);
    }
    int rest = n % 100;
    if (rest == 14) {
      words.add(fourteen);
    } else if (rest >= 20) {
      words.add(TENS[rest / 10]);
      words.add(UNITS[rest % 10]);
    } else {
      words.add(UNITS[rest]);
    }
    return words.stream().filter(w -> !w.isEmpty()).collect(Collectors.joining(" e "));
  }

  /** A whole number of reais in words, from 1 (R9 to R13). */
  private static String wholeWords(String whole, String fourteen) {
    String padded = "0".repeat(MAX_DIGITS - whole.length()) + whole;
    StringBuilder words = new StringBuilder();
    for (int i = 0; i < ONE.length; i++) {
      int end = 3 * i + 3;
      int n = Integer.parseInt(padded.substring(end - 3, end));
      if (n > 0) {
        boolean last = padded.substring(end).matches("0*") && (n < 100 || n % 100 == 0);
        if (!words.isEmpty()) {
          words.append(last ? " e " : " ");
        }
        words.append(n == 1 ? ONE[i] : smallWords(n, fourteen) + MANY[i]);
      }
    }
    return padded.endsWith("000000") ? words + " de" : words.toString();
  }
}
