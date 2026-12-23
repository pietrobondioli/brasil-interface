/// Service list subitem, `N.NN`: item 1 to 40 with no leading zero, a dot, two
/// digits, checked against the 200 subitems with a wording (serviceItem.R1 to
/// R3).
///
/// Import with a prefix: `import 'package:brasil_interface/service_item.dart' as service_item;`
library;

import 'package:brasil_interface/src/generated/service_item_data.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// What [get] returns for a subitem of the table.
final class ServiceItemInfo {
  /// Creates the record of one subitem.
  const new({required this.code, required this.description});

  /// The subitem code in the `N.NN` form.
  final String code;

  /// The wording in force (R3).
  final String description;
}

// C-NORM-3: the space is removed; the dot is part of the code. Item 1 to 40, no
// leading zero (R1).
final Shape _shape = Shape(
  rule: 'serviceItem.R1',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^(?:[1-9]|[1-3][0-9]|40)\.[0-9]{2}$'),
);

/// Whether [value] is one of the 200 subitems with a wording (R2). Never throws
/// for a bad value.
bool isValid(String value) => get(value) != null;

/// The record of a subitem, or null when [value] is not one of the 200 subitems
/// (C-NULL-1). Never throws for a bad value.
ServiceItemInfo? get(String value) {
  final s = canonical(value, _shape);
  if (s == null) return null;
  for (final row in serviceItemSubitems) {
    if (row.$1 == s) {
      return ServiceItemInfo(code: row.$1, description: row.$2);
    }
  }
  return null;
}
