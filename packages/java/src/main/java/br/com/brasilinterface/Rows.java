package br.com.brasilinterface;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/** Reads the row tables of the data classes: one row per line, {@code |} between cells. */
final class Rows {
  private Rows() {}

  /**
   * A cell as an optional value: empty when the cell is blank, such as an absent end date
   * (DEC-245).
   */
  static Optional<String> optional(String cell) {
    return Optional.of(cell).filter(s -> !s.isEmpty());
  }

  /** Every row of every block, cut into cells. An absent cell is an empty string. */
  static List<String[]> of(List<String> blocks) {
    List<String[]> rows = new ArrayList<>();
    for (String block : blocks) {
      for (String line : block.split("\n", -1)) {
        if (!line.isEmpty()) {
          rows.add(line.split("\\|", -1));
        }
      }
    }
    return rows;
  }
}
