package br.com.brasilinterface;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** Pix static payloads: the check, the fields, and the build of a new one (pixCode.R1 to R35). */
public final class PixCode {
  private static final int MAX_CHARS = 512; // R1, instead of the 256 of C-NORM-8
  private static final String GUI = "br.gov.bcb.pix";
  private static final String NO_TXID = "***";
  private static final int MAX_TEMPLATE = 99; // R16: a length has two digits
  private static final int MAX_ADDITIONAL = 29; // R18
  private static final int AMOUNT_MAX = 13; // R22
  private static final int CRC_LENGTH = 4;
  private static final Pattern PRINTABLE = Pattern.compile("[ -~]*"); // R2
  private static final Pattern FIELD = Pattern.compile("[0-9]{4}");
  private static final Pattern CRC = Pattern.compile("[0-9A-Fa-f]{4}"); // R9
  private static final Pattern AMOUNT = Pattern.compile("(?:0|[1-9][0-9]{0,9})(?:\\.[0-9]{1,2})?");
  private static final Pattern AMOUNT_CHARS = Pattern.compile("[+-]?[0-9]+(?:\\.[0-9]+)?");
  // The root fields that must match when present, in the order they are checked (R23 to R27).
  private static final List<Check> ROOT =
      List.of(
          check("52", "[0-9]{4}", "pixCode.R23"),
          check("53", "986", "pixCode.R23"),
          check("58", "BR", "pixCode.R23"),
          check("59", ".{1,25}", "pixCode.R24"),
          check("60", ".{1,15}", "pixCode.R25"),
          check("61", ".+", "pixCode.R26"),
          check("01", ".{2}", "pixCode.R27"));
  // The fields of the Pix template that must match when present (R14, R15, R17).
  private static final List<Check> PIX =
      List.of(
          check("01", ".{1,77}", "pixCode.R14"),
          check("02", ".{1,72}", "pixCode.R15"),
          check("25", "(?![A-Za-z][A-Za-z0-9+.-]*://).{1,77}", "pixCode.R17"));
  private static final List<String> REQUIRED =
      List.of("00", "52", "53", "58", "59", "60", "62", "63");
  // What each text field of build must match (R15, R20, R24, R25, R33).
  private static final Pattern PIX_KEY = Pattern.compile("[!-~]{1,77}");
  private static final Pattern MERCHANT_NAME = Pattern.compile("[ -~]{1,25}");
  private static final Pattern MERCHANT_CITY = Pattern.compile("[ -~]{1,15}");
  private static final Pattern TXID = Pattern.compile("\\*{3}|[A-Za-z0-9]{1,25}");
  private static final Pattern DESCRIPTION = Pattern.compile("[ -~]{1,72}");

  private PixCode() {}

  /** The fields of a static payload, as {@link #build(PixCodeInput)} takes them. */
  public record PixCodeInput(
      @Nullable String pixKey,
      @Nullable String merchantName,
      @Nullable String merchantCity,
      Optional<String> amount,
      Optional<String> txid,
      Optional<String> description) {}

  /** The fields of a valid payload. Optional fields are empty when the payload lacks them. */
  public record PixCodeInfo(
      Optional<String> pixKey,
      Optional<String> url,
      Optional<String> description,
      Optional<String> amount,
      String txid,
      String merchantName,
      String merchantCity) {}

  /** A payload that passed every shape rule, and whether its CRC matches. */
  private record Reading(PixCodeInfo info, boolean crcOk) {}

  /** One field that must match a pattern when it is there, and the rule it breaks. */
  private record Check(String id, Pattern pattern, String rule) {}

  /**
   * Whether the text is a Pix static payload whose CRC matches (pixCode.R1 to R30). Never throws
   * for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    try {
      return read("pixCode.isValid", value).crcOk();
    } catch (BrasilInterfaceException e) {
      return false;
    }
  }

  /** The fields of a valid payload (pixCode.R1 to R9). Throws when the CRC does not match. */
  public static PixCodeInfo getInfo(@Nullable String value) {
    String fn = "pixCode.getInfo";
    Reading reading = read(fn, value);
    if (!reading.crcOk()) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_CHECK_DIGIT, fn, "pixCode.R9", fn + ": the CRC does not match");
    }
    return reading.info();
  }

  /**
   * A static payload from its fields (pixCode.R31, R32). Nothing is trimmed, cut or changed (R34).
   */
  public static String build(PixCodeInput fields) {
    checkFields(fields);
    String pixKey = Objects.requireNonNull(fields.pixKey());
    String merchantName = Objects.requireNonNull(fields.merchantName());
    String merchantCity = Objects.requireNonNull(fields.merchantCity());
    String pix =
        tlv("00", GUI) + tlv("01", pixKey) + fields.description().map(d -> tlv("02", d)).orElse("");
    if (pix.length() > MAX_TEMPLATE) {
      throw badField("description", "pixCode.R16");
    }
    String body =
        tlv("00", "01")
            + tlv("26", pix)
            + tlv("52", "0000")
            + tlv("53", "986")
            + fields.amount().map(a -> tlv("54", a)).orElse("")
            + tlv("58", "BR")
            + tlv("59", merchantName)
            + tlv("60", merchantCity)
            + tlv("62", tlv("05", fields.txid().orElse(NO_TXID)))
            + "6304";
    return body + crc16(body);
  }

  /**
   * Reads a payload: its fields, and whether its CRC matches. Throws invalid_input naming the first
   * shape rule it breaks (R1 to R29, R35); the rules are checked in the order of the spec.
   */
  private static Reading read(String fn, @Nullable String value) {
    if (value == null) {
      throw shape(fn, "pixCode.R1");
    }
    String text = Normalise.trim(value);
    if (text.codePointCount(0, text.length()) > MAX_CHARS) {
      throw shape(fn, "pixCode.R1");
    }
    if (!PRINTABLE.matcher(text).matches()) {
      throw shape(fn, "pixCode.R2");
    }
    List<Map.Entry<String, String>> fields =
        layoutOf(text).orElseThrow(() -> shape(fn, "pixCode.R3"));
    Map<String, List<Map.Entry<String, String>>> templates = new HashMap<>();
    for (Map.Entry<String, String> field : fields) {
      if (isTemplate(field.getKey())) {
        templates.put(
            field.getKey(), layoutOf(field.getValue()).orElseThrow(() -> shape(fn, "pixCode.R4")));
      }
    }
    Map<String, String> root = asMap(fields);
    if (root.size() != fields.size()) {
      throw shape(fn, "pixCode.R5");
    }
    if (!"01".equals(root.getOrDefault("00", "01"))) {
      throw shape(fn, "pixCode.R6");
    }
    Map<String, String> sub = asMap(templates.getOrDefault("62", List.of()));
    if (!root.keySet().containsAll(REQUIRED) || !sub.containsKey("05")) {
      throw shape(fn, "pixCode.R7");
    }
    if (!"63".equals(fields.get(fields.size() - 1).getKey())) {
      throw shape(fn, "pixCode.R8");
    }
    String crc = root.getOrDefault("63", "");
    if (!CRC.matcher(crc).matches()) {
      throw shape(fn, "pixCode.R9");
    }
    if (!crc.equals(crc.toUpperCase(Locale.ROOT))) {
      throw shape(fn, "pixCode.R10");
    }
    List<Map<String, String>> others = new ArrayList<>();
    for (Map.Entry<String, List<Map.Entry<String, String>>> t : templates.entrySet()) {
      if (!"62".equals(t.getKey())) {
        others.add(asMap(t.getValue()));
      }
    }
    List<Map<String, String>> pix =
        others.stream()
            .filter(t -> GUI.equals(t.getOrDefault("00", "").toLowerCase(Locale.ROOT)))
            .toList();
    if (pix.isEmpty() || others.stream().anyMatch(t -> !t.containsKey("00"))) {
      throw shape(fn, "pixCode.R11");
    }
    if (pix.size() > 1) {
      throw shape(fn, "pixCode.R12");
    }
    Map<String, String> template = pix.get(0);
    if (!template.containsKey("01") && !template.containsKey("25")) {
      throw shape(fn, "pixCode.R13");
    }
    String mismatch = firstMismatch(template, PIX);
    if (mismatch != null) {
      throw shape(fn, mismatch);
    }
    String txid = sub.getOrDefault("05", "");
    if (txid.isEmpty() || root.getOrDefault("62", "").length() > MAX_ADDITIONAL) {
      throw shape(fn, "pixCode.R18");
    }
    String amount = root.get("54");
    String amountBreak = amount == null ? null : amountRule(amount);
    if (amountBreak != null) {
      throw shape(fn, amountBreak);
    }
    mismatch = firstMismatch(root, ROOT);
    if (mismatch != null) {
      throw shape(fn, mismatch);
    }
    for (List<Map.Entry<String, String>> t : templates.values()) {
      if (asMap(t).size() != t.size()) {
        throw shape(fn, "pixCode.R35");
      }
    }
    PixCodeInfo info =
        new PixCodeInfo(
            Optional.ofNullable(template.get("01")),
            Optional.ofNullable(template.get("25")),
            Optional.ofNullable(template.get("02")),
            Optional.ofNullable(amount),
            txid,
            root.getOrDefault("59", ""),
            root.getOrDefault("60", ""));
    String body = text.substring(0, text.length() - CRC_LENGTH);
    boolean crcOk = crc16(body).equals(text.substring(body.length()));
    return new Reading(info, crcOk);
  }

  /** The fields of a payload or template in order, repeats kept, or empty on a bad layout. */
  private static Optional<List<Map.Entry<String, String>>> layoutOf(String text) {
    List<Map.Entry<String, String>> fields = new ArrayList<>();
    int at = 0;
    while (at < text.length()) {
      int start = at + 4;
      if (start > text.length() || !FIELD.matcher(text.substring(at, start)).matches()) {
        return Optional.empty();
      }
      int end = start + Integer.parseInt(text.substring(at + 2, start));
      if (end > text.length()) {
        return Optional.empty();
      }
      fields.add(Map.entry(text.substring(at, at + 2), text.substring(start, end)));
      at = end;
    }
    return Optional.of(fields);
  }

  /** Templates are fields 26 to 51, and field 62 (the additional data). */
  private static boolean isTemplate(String id) {
    return ("26".compareTo(id) <= 0 && "51".compareTo(id) >= 0) || "62".equals(id);
  }

  /** The fields as a map. A repeated ID keeps its last value. */
  private static Map<String, String> asMap(List<Map.Entry<String, String>> fields) {
    Map<String, String> map = new HashMap<>();
    for (Map.Entry<String, String> field : fields) {
      map.put(field.getKey(), field.getValue());
    }
    return map;
  }

  private static Check check(String id, String regex, String rule) {
    return new Check(id, Pattern.compile(regex), rule);
  }

  /** The rule of the first check whose field is there and does not match, or null. */
  private static @Nullable String firstMismatch(Map<String, String> fields, List<Check> checks) {
    for (Check c : checks) {
      String value = fields.get(c.id());
      if (value != null && !c.pattern().matcher(value).matches()) {
        return c.rule();
      }
    }
    return null;
  }

  /**
   * The rule an amount breaks, or null: R21 for the form, R22 for a number that cannot be written.
   */
  private static @Nullable String amountRule(String amount) {
    if (AMOUNT.matcher(amount).matches()) {
      return null;
    }
    boolean written =
        amount.codePointCount(0, amount.length()) <= AMOUNT_MAX
            && AMOUNT_CHARS.matcher(amount).matches();
    return written ? "pixCode.R22" : "pixCode.R21";
  }

  /**
   * Every field keeps its rule, and nothing is trimmed or changed. A null or missing field is R34,
   * and the amount, txid and description are checked only when they are there.
   */
  private static void checkFields(PixCodeInput fields) {
    if (fields == null
        || fields.amount() == null
        || fields.txid() == null
        || fields.description() == null) {
      throw badField("fields", "pixCode.R34");
    }
    requireText("pixKey", fields.pixKey(), PIX_KEY, "pixCode.R33", false);
    requireText("merchantName", fields.merchantName(), MERCHANT_NAME, "pixCode.R24", true);
    requireText("merchantCity", fields.merchantCity(), MERCHANT_CITY, "pixCode.R25", true);
    fields.amount().ifPresent(PixCode::checkAmount);
    fields.txid().ifPresent(t -> requireText("txid", t, TXID, "pixCode.R20", false));
    fields
        .description()
        .ifPresent(d -> requireText("description", d, DESCRIPTION, "pixCode.R15", true));
  }

  private static void checkAmount(String amount) {
    String rule = amountRule(amount);
    if (rule != null) {
      throw badField("amount", rule);
    }
  }

  /**
   * Throws invalid_argument naming {@code field} when the value is null, or, for a printed field,
   * has a character outside printable ASCII (R2), or does not match its pattern.
   */
  private static void requireText(
      String field, @Nullable String value, Pattern pattern, String rule, boolean printed) {
    if (value == null) {
      throw badField(field, "pixCode.R34");
    }
    if (printed && !PRINTABLE.matcher(value).matches()) {
      throw badField(field, "pixCode.R2");
    }
    if (!pattern.matcher(value).matches()) {
      throw badField(field, rule);
    }
  }

  private static BrasilInterfaceException shape(String fn, String rule) {
    return new BrasilInterfaceException(
        ErrorKind.INVALID_INPUT, fn, rule, fn + ": value is not a Pix code");
  }

  private static BrasilInterfaceException badField(String field, String rule) {
    String fn = "pixCode.build";
    return BrasilInterfaceException.badArgument(fn, field, rule, fn + ": bad " + field);
  }

  /** One field: ID, two-digit length, value (R3). */
  private static String tlv(String id, String value) {
    return id + String.format(Locale.ROOT, "%02d", value.length()) + value;
  }

  /** CRC-16/CCITT-FALSE of ASCII text, as four upper-case hex digits (R9). */
  private static String crc16(String text) {
    int crc = 0xFFFF;
    for (int i = 0; i < text.length(); i++) {
      crc ^= text.charAt(i) << 8;
      for (int bit = 0; bit < 8; bit++) {
        crc = (crc << 1) ^ (crc >= 0x8000 ? 0x11021 : 0);
      }
    }
    return String.format(Locale.ROOT, "%04X", crc);
  }
}
