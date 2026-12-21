package br.com.brasilinterface;

import java.util.ArrayList;
import java.util.List;

/** Reads the row tables of the data classes: one row per line, {@code |} between cells. */
final class Rows {
  private Rows() {}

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
