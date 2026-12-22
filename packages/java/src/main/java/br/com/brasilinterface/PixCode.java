package br.com.brasilinterface;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.SequencedMap;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** Pix static payloads: the check, the fields, and the build of a new one (pixCode.R1 to R35). */
public final class PixCode {
  private static final int MAX_CHARS = 512; // R1, instead of the 256 of C-NORM-8
  private static final String GUI = "br.gov.bcb.pix";
  private static final String NO_TXID = "***";
  private static final int MAX_TEMPLATE = 99; // R16: a length has two digits
  private static final int CRC_LENGTH = 4;
  private static final Pattern PRINTABLE = Pattern.compile("[ -~]+"); // R2
  private static final Pattern FIELD = Pattern.compile("[0-9]{4}");
  private static final Pattern AMOUNT =
      Pattern.compile("(?=.{1,13}\\z)(?:0|[1-9][0-9]{0,9})(?:\\.[0-9]{1,2})?"); // R21, R22
  // What each root field must match when it is there (R6, R8, R10, R23 to R27).
  private static final Map<String, Pattern> ROOT =
      Map.ofEntries(
          Map.entry("00", Pattern.compile("01")),
          Map.entry("01", Pattern.compile(".{2}")),
          Map.entry("52", Pattern.compile("[0-9]{4}")),
          Map.entry("53", Pattern.compile("986")),
          Map.entry("54", AMOUNT),
          Map.entry("58", Pattern.compile("BR")),
          Map.entry("59", Pattern.compile(".{1,25}")),
          Map.entry("60", Pattern.compile(".{1,15}")),
          Map.entry("61", Pattern.compile(".+")),
          Map.entry("62", Pattern.compile(".{0,29}")),
          Map.entry("63", Pattern.compile("[0-9A-F]{4}")));
  // R7; 63 is read apart, being last.
  private static final List<String> REQUIRED = List.of("00", "52", "53", "58", "59", "60", "62");
  // What each field of the Pix template must match (R14, R15, R17).
  private static final Map<String, Pattern> PIX =
      Map.of(
          "01", Pattern.compile(".{1,77}"),
          "02", Pattern.compile(".{1,72}"),
          "25", Pattern.compile("(?![A-Za-z][A-Za-z0-9+.-]*://).{1,77}"));
  // What each field of build must match (R20 to R22, R24, R25, R33, R34).
  private static final Pattern PIX_KEY = Pattern.compile("[!-~]{1,77}");
  private static final Pattern MERCHANT_NAME = Pattern.compile("[ -~]{1,25}");
  private static final Pattern MERCHANT_CITY = Pattern.compile("[ -~]{1,15}");
  private static final Pattern TXID = Pattern.compile("\\*{3}|[A-Za-z0-9]{1,25}");
  private static final Pattern DESCRIPTION = Pattern.compile("[ -~]{1,72}");

  private PixCode() {}

  /** The fields of a static payload, as {@link #build(PixCodeInput)} takes them. */
  public record PixCodeInput(
      String pixKey,
      String merchantName,
      String merchantCity,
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

  /** A payload that passed every shape rule, and whether its CRC matches (R30). */
  private record Reading(PixCodeInfo info, boolean crcOk) {}

  /**
   * Whether the text is a Pix static payload whose CRC matches (pixCode.R30). Never throws for a
   * bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return read(value).filter(Reading::crcOk).isPresent();
  }

  /** The fields of a valid payload (pixCode.R31). Throws when the CRC does not match. */
  public static PixCodeInfo getInfo(@Nullable String value) {
    String fn = "pixCode.getInfo";
    Reading reading =
        read(value)
            .orElseThrow(
                () ->
                    new BrasilInterfaceException(
                        ErrorKind.INVALID_INPUT,
                        fn,
                        "pixCode.R3",
                        fn + ": value is not a Pix code"));
    if (!reading.crcOk()) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_CHECK_DIGIT, fn, "pixCode.R30", fn + ": the CRC does not match");
    }
    return reading.info();
  }

  /**
   * A static payload from its fields (pixCode.R31, R32). Nothing is trimmed, cut or changed (R34).
   */
  public static String build(PixCodeInput fields) {
    checkFields(fields);
    String pix =
        tlv("00", GUI)
            + tlv("01", fields.pixKey())
            + fields.description().map(d -> tlv("02", d)).orElse("");
    if (pix.length() > MAX_TEMPLATE) {
      throw badField("description");
    }
    String body =
        tlv("00", "01")
            + tlv("26", pix)
            + tlv("52", "0000")
            + tlv("53", "986")
            + fields.amount().map(a -> tlv("54", a)).orElse("")
            + tlv("58", "BR")
            + tlv("59", fields.merchantName())
            + tlv("60", fields.merchantCity())
            + tlv("62", tlv("05", fields.txid().orElse(NO_TXID)))
            + "6304";
    return body + crc16(body);
  }

  /** Reads a payload, or empty when a shape rule fails (R1 to R29, R35). */
  private static Optional<Reading> read(@Nullable String value) {
    String text = value == null ? "" : Normalise.trim(value);
    if (text.length() > MAX_CHARS || !PRINTABLE.matcher(text).matches()) {
      return Optional.empty();
    }
    Optional<SequencedMap<String, String>> parsed = fieldsOf(text);
    if (parsed.isEmpty()) {
      return Optional.empty();
    }
    SequencedMap<String, String> root = parsed.get();
    if (!"63".equals(root.lastEntry().getKey())
        || !root.keySet().containsAll(REQUIRED)
        || !fieldsMatch(root, ROOT)) {
      return Optional.empty();
    }
    Optional<String> txid =
        fieldsOf(root.getOrDefault("62", "")).flatMap(m -> Optional.ofNullable(m.get("05")));
    Optional<SequencedMap<String, String>> pix = pixTemplate(root);
    if (txid.isEmpty()
        || txid.get().isEmpty()
        || pix.isEmpty()
        || !(pix.get().containsKey("01") || pix.get().containsKey("25"))
        || !fieldsMatch(pix.get(), PIX)) {
      return Optional.empty();
    }
    Map<String, String> p = pix.get();
    PixCodeInfo info =
        new PixCodeInfo(
            Optional.ofNullable(p.get("01")),
            Optional.ofNullable(p.get("25")),
            Optional.ofNullable(p.get("02")),
            Optional.ofNullable(root.get("54")),
            txid.get(),
            root.getOrDefault("59", ""),
            root.getOrDefault("60", ""));
    boolean crcOk =
        crc16(text.substring(0, text.length() - CRC_LENGTH))
            .equals(text.substring(text.length() - CRC_LENGTH));
    return Optional.of(new Reading(info, crcOk));
  }

  /**
   * The fields of a payload or template by ID, in order; empty on a bad layout or a repeated ID.
   */
  private static Optional<SequencedMap<String, String>> fieldsOf(String text) {
    SequencedMap<String, String> fields = new LinkedHashMap<>();
    int at = 0;
    while (at < text.length()) {
      int start = at + 4;
      String head = text.substring(at, Math.min(start, text.length()));
      if (!FIELD.matcher(head).matches()) {
        return Optional.empty();
      }
      String id = head.substring(0, 2);
      at = start + Integer.parseInt(head.substring(2));
      if (at > text.length() || fields.containsKey(id)) {
        return Optional.empty();
      }
      fields.put(id, text.substring(start, at));
    }
    return Optional.of(fields);
  }

  /** Every field the rules name matches its rule, when it is there. */
  private static boolean fieldsMatch(Map<String, String> fields, Map<String, Pattern> rules) {
    for (Map.Entry<String, String> f : fields.entrySet()) {
      Pattern rule = rules.get(f.getKey());
      if (rule != null && !rule.matcher(f.getValue()).matches()) {
        return false;
      }
    }
    return true;
  }

  /**
   * The one Pix template among fields 26 to 51 (R11, R12), or empty. Every one of them needs a GUI.
   */
  private static Optional<SequencedMap<String, String>> pixTemplate(Map<String, String> root) {
    List<Optional<SequencedMap<String, String>>> templates =
        root.entrySet().stream()
            .filter(e -> "26".compareTo(e.getKey()) <= 0 && "51".compareTo(e.getKey()) >= 0)
            .map(e -> fieldsOf(e.getValue()))
            .toList();
    if (templates.stream().anyMatch(t -> t.map(m -> !m.containsKey("00")).orElse(true))) {
      return Optional.empty();
    }
    List<SequencedMap<String, String>> pix =
        templates.stream()
            .flatMap(Optional::stream)
            .filter(m -> GUI.equals(m.getOrDefault("00", "").toLowerCase(Locale.ROOT)))
            .toList();
    return pix.size() == 1 ? Optional.of(pix.get(0)) : Optional.empty();
  }

  /**
   * Every field keeps its rule (R34). A missing required field arrives as an empty text, which no
   * rule takes.
   */
  private static void checkFields(PixCodeInput fields) {
    if (fields == null) {
      throw badField("fields");
    }
    require("pixKey", fields.pixKey(), PIX_KEY);
    require("merchantName", fields.merchantName(), MERCHANT_NAME);
    require("merchantCity", fields.merchantCity(), MERCHANT_CITY);
    optional("amount", fields.amount(), AMOUNT);
    optional("txid", fields.txid(), TXID);
    optional("description", fields.description(), DESCRIPTION);
  }

  private static void require(String field, @Nullable String value, Pattern rule) {
    if (value == null || !rule.matcher(value).matches()) {
      throw badField(field);
    }
  }

  private static void optional(String field, Optional<String> value, Pattern rule) {
    if (value == null || (value.isPresent() && !rule.matcher(value.get()).matches())) {
      throw badField(field);
    }
  }

  private static BrasilInterfaceException badField(String field) {
    String fn = "pixCode.build";
    return BrasilInterfaceException.badArgument(fn, field, "pixCode.R34", fn + ": bad " + field);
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
