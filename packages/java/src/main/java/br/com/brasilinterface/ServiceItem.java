package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** A service list subitem, N.NN: the 200 subitems with a wording (serviceItem.R1 to R3). */
public final class ServiceItem {
  // C-NORM-3: the space is removed; the dot is part of the code. Item 1 to 40, no leading zero.
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(
          " ", false, Pattern.compile("(?:[1-9]|[1-3][0-9]|40)\\.[0-9]{2}"), "serviceItem.R1");
  private static final List<ServiceItemInfo> ROWS = rows(ServiceItemSubitemsData.ROWS);

  private ServiceItem() {}

  /** The record of a subitem: the code in the {@code N.NN} form and the wording in force (R3). */
  public record ServiceItemInfo(String code, String description) {}

  /** Whether the value is one of the 200 subitems with a wording (serviceItem.R2). Never throws. */
  public static boolean isValid(@Nullable String value) {
    return get(value).isPresent();
  }

  /**
   * The record of a subitem, or empty when the value is not one of the 200 subitems (C-NULL-1).
   * Never throws.
   */
  public static Optional<ServiceItemInfo> get(@Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .flatMap(s -> ROWS.stream().filter(r -> r.code().equals(s)).findFirst());
  }

  private static List<ServiceItemInfo> rows(List<String> blocks) {
    return Rows.of(blocks).stream().map(c -> new ServiceItemInfo(c[0], c[1])).toList();
  }
}
