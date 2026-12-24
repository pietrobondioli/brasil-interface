package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * The participants of the Brazilian payment system (STR), by clearing code or ISPB (bank.R1 to R8).
 */
public final class Bank {
  private static final Normalise.Shape CODE =
      new Normalise.Shape(" ", false, Pattern.compile("[0-9]{3}"), "bank.R2");
  private static final Normalise.Shape ISPB =
      new Normalise.Shape(" ", false, Pattern.compile("[0-9]{8}"), "bank.R2");
  private static final List<BankInfo> BANKS =
      Rows.of(BankBanksData.ROWS).stream().map(Bank::toInfo).toList();

  private Bank() {}

  /**
   * One participant. {@code code} is empty when the participant has no clearing code (DEC-110).
   * {@code participatesInCompe} is true for {@code Sim}.
   */
  public record BankInfo(
      String ispb,
      String shortName,
      Optional<String> code,
      boolean participatesInCompe,
      String mainAccess,
      String fullName,
      String startDate) {}

  private static BankInfo toInfo(String[] c) {
    return new BankInfo(c[0], c[1], nonEmpty(c[2]), "Sim".equals(c[3]), c[4], c[5], c[6]);
  }

  /** A cell as an optional value: empty for an absent cell. */
  static Optional<String> nonEmpty(String cell) {
    return cell.isEmpty() ? Optional.empty() : Optional.of(cell);
  }

  /** The participant with this 3-digit clearing code, or empty (C-NULL-1). */
  public static Optional<BankInfo> getByCode(@Nullable String code) {
    return Normalise.canonical(code, CODE)
        .flatMap(
            key ->
                BANKS.stream().filter(b -> b.code().filter(key::equals).isPresent()).findFirst());
  }

  /** The participant with this 8-digit ISPB, or empty (C-NULL-1). */
  public static Optional<BankInfo> getByIspb(@Nullable String ispb) {
    return Normalise.canonical(ispb, ISPB)
        .flatMap(key -> BANKS.stream().filter(b -> b.ispb().equals(key)).findFirst());
  }

  /** All 474 participants, in ascending ISPB order (bank.R7). */
  public static List<BankInfo> list() {
    return BANKS;
  }
}
