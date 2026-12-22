package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** Brazilian municipalities by IBGE code, name and UF (municipality.R1 to R8). */
public final class Municipality {
  private static final Normalise.Shape CODE =
      new Normalise.Shape("", false, Pattern.compile("[0-9]{7}"), "municipality.R1");
  // The accented letters that fold, and the base letter of each (C-NORM-10).
  private static final String ACCENTED = "áàâãäÁÀÂÃÄçÇéêÉÊíÍóôõÓÔÕúüÚÜ";
  private static final String PLAIN = "aaaaaaaaaa" + "cc" + "eeee" + "ii" + "oooooo" + "uuuu";
  private static final List<MunicipalityInfo> ROWS = parse(MunicipalityMunicipalitiesData.ROWS);

  private Municipality() {}

  /** One municipality: the 7-digit IBGE code, the name and the UF. */
  public record MunicipalityInfo(String code, String name, String uf) {}

  /**
   * The municipality with this 7-digit code, or empty. Never throws for a bad code
   * (municipality.R1, R2).
   */
  public static Optional<MunicipalityInfo> getByCode(@Nullable String code) {
    return Normalise.canonical(code, CODE)
        .flatMap(s -> ROWS.stream().filter(r -> r.code().equals(s)).findFirst());
  }

  /** The IBGE code of the municipality with this name in this UF, or empty (municipality.R3). */
  public static Optional<String> getCodeByName(@Nullable String name, @Nullable String uf) {
    String state = Uf.of("municipality.getCodeByName", uf);
    Optional<String> wanted = Normalise.bounded(name).filter(s -> !s.isEmpty());
    if (wanted.isEmpty()) {
      return Optional.empty();
    }
    String key = fold(wanted.get());
    return ROWS.stream()
        .filter(r -> r.uf().equals(state) && fold(r.name()).equals(key))
        .map(MunicipalityInfo::code)
        .findFirst();
  }

  private static List<MunicipalityInfo> parse(List<String> blocks) {
    return Rows.of(blocks).stream().map(c -> new MunicipalityInfo(c[0], c[1], c[2])).toList();
  }

  /** The form two names compare in: one space between words, no accents, ASCII lower case (R3). */
  private static String fold(String name) {
    StringBuilder out = new StringBuilder();
    for (char c : Normalise.collapse(name).toCharArray()) {
      char lower = c >= 'A' && c <= 'Z' ? (char) (c + 32) : c;
      int at = ACCENTED.indexOf(lower);
      out.append(at < 0 ? lower : PLAIN.charAt(at));
    }
    return out.toString();
  }
}
