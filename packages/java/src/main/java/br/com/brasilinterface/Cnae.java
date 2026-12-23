package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** CNAE, the economic activity subclass: seven digits, shown as NNNN-N/NN (cnae.R1 to R6). */
public final class Cnae {
  // C-NORM-3: spaces go anywhere. Seven digits, or the printed form (cnae.R1, cnae.R3).
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(
          " ", false, Pattern.compile("[0-9]{7}|[0-9]{4}-[0-9]/[0-9]{2}"), "cnae.R1");
  // A symbol: anything but an ASCII letter or digit, the hyphen or the slash (cnae.R3, DEC-330).
  private static final Pattern SYMBOL = Pattern.compile("[^0-9A-Za-z/-]");
  private static final Pattern OTHER = Pattern.compile("[^0-9/-]");
  private static final Pattern PRINTED_MARK = Pattern.compile("[/-]");
  private static final String MASK = "dddd-d/dd";
  private static final List<CnaeInfo> ROWS = rows(CnaeCnaeData.ROWS);

  private Cnae() {}

  /** The record of a subclass: the seven-digit code and the description as served (cnae.R4). */
  public record CnaeInfo(String code, String description) {}

  /** Whether the value is one of the 1,332 codes of the table (cnae.R2). Never throws. */
  public static boolean isValid(@Nullable String value) {
    return get(value).isPresent();
  }

  /** The record of a code, or empty when the value is not one of the 1,332 codes (C-NULL-1). */
  public static Optional<CnaeInfo> get(@Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .map(Cnae::digits)
        .flatMap(code -> ROWS.stream().filter(r -> r.code().equals(code)).findFirst());
  }

  /** Formats as {@code NNNN-N/NN} (cnae.R5). Checks the shape only. */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, canonical("cnae.format", value));
  }

  /** The seven-digit canonical form (cnae.R3). Does not check the table. */
  public static String parse(@Nullable String value) {
    return canonical("cnae.parse", value);
  }

  /** The canonical form, or {@code invalid_input} naming the rule the value breaks. */
  private static String canonical(String fn, @Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .map(Cnae::digits)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT, fn, failedRule(value), fn + ": wrong shape"));
  }

  private static String digits(String printed) {
    return PRINTED_MARK.matcher(printed).replaceAll("");
  }

  /**
   * The rule a bad value breaks, in the order of cnae.R6 (DEC-211): a symbol (R3), then any
   * character but a digit, hyphen or slash (R1), then a hyphen or slash outside the printed form
   * (R3), then the count (R1).
   */
  private static String failedRule(@Nullable String value) {
    String bare = Normalise.bounded(value).orElse("").replace(" ", "");
    if (SYMBOL.matcher(bare).find()) {
      return "cnae.R3";
    }
    if (OTHER.matcher(bare).find()) {
      return "cnae.R1";
    }
    return PRINTED_MARK.matcher(bare).find() ? "cnae.R3" : "cnae.R1";
  }

  private static List<CnaeInfo> rows(List<String> blocks) {
    return Rows.of(blocks).stream().map(c -> new CnaeInfo(c[0], c[1])).toList();
  }
}
