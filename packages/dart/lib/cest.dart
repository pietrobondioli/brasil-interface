/// CEST (Código Especificador da Substituição Tributária): 7 digits, written
/// `SS.III.SS` (cest.R1 to R9), with the items in force of the table.
///
/// Import with a prefix: `import 'package:brasil_interface/cest.dart' as cest;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/cest_data.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// One item in force of a CEST code (cest.R6).
final class CestItem {
  /// The item in force, with its annex, NCM entries and description.
  const new({
    required this.annex,
    required this.item,
    required this.ncm,
    required this.description,
  });

  /// The annex, in Roman numerals.
  final String annex;

  /// The item as printed in the annex.
  final String item;

  /// The NCM entries as printed, in order (R9). Empty when the item has none.
  final List<String> ncm;

  /// The description as printed.
  final String description;
}

/// The record of a CEST code (cest.R6).
final class CestInfo {
  /// The record of one code: its segment and its items.
  const new({required this.cest, required this.segment, required this.items});

  /// The 7-digit canonical code.
  final String cest;

  /// The segment name (Annex I, R4).
  final String segment;

  /// The items in force of the code, in annex order (R5).
  final List<CestItem> items;
}

// C-NORM-3: the dot and the space are removed. Seven ASCII digits remain (R1,
// R2, R3).
final Shape _shape = Shape(
  rule: 'cest.R1',
  separators: '. ',
  upper: false,
  pattern: RegExp(r'^[0-9]{7}$'),
);
final RegExp _symbol = RegExp(r'[^\p{L}\p{N}]', unicode: true);

/// The rule a value of the wrong shape breaks: a symbol (R3), else a letter or
/// a length other than 7 or a value over 256 code points (R1).
String _brokenRule(String value) {
  final bare = (bounded(value) ?? '').replaceAll(RegExp('[. ]'), '');
  return bare.contains(_symbol) ? 'cest.R3' : 'cest.R1';
}

/// The canonical form of [value] (R1 to R3), or `invalid_input` raised by [fn].
String _canonicalOrThrow(String fn, String value) {
  final s = canonical(value, _shape);
  if (s != null) return s;
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: _brokenRule(value),
  );
}

/// Formats the 7 digits as `SS.III.SS` (R7). Checks the shape only, not the
/// segment list or the items in force (C-SIG-2).
String format(String value) =>
    mask('dd.ddd.dd', _canonicalOrThrow('cest.format', value));

/// The 7-digit canonical form of [value] (R8). Checks the shape only (C-SIG-2).
String parse(String value) => _canonicalOrThrow('cest.parse', value);

/// Whether [value] is an item in force in the table of 22/12/2026 (R1 to R5).
bool isValid(String value) => get(value) != null;

/// The record of [value], or null when it is not an item in force (R4, R5,
/// C-NULL-1). Never throws.
CestInfo? get(String value) {
  final s = canonical(value, _shape);
  if (s == null) return null;
  String? segment;
  for (final (code, name) in cestSegments) {
    if (code == s.substring(0, 2)) segment = name;
  }
  if (segment == null) return null;
  final items = _itemsByCode[s];
  if (items == null) return null;
  return CestInfo(cest: s, segment: segment, items: [...items]);
}

/// The items of each code, in table order (annex, then item). Dart runs this
/// once, on the first call of [get].
final Map<String, List<CestItem>> _itemsByCode = _indexItems();

Map<String, List<CestItem>> _indexItems() {
  final index = <String, List<CestItem>>{};
  for (final (cest, annex, item, ncm, description) in cestCest) {
    index
        .putIfAbsent(cest.replaceAll('.', ''), () => [])
        .add(
          CestItem(
            annex: annex,
            item: item,
            ncm: ncm,
            description: description,
          ),
        );
  }
  return index;
}
