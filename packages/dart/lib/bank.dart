/// Bank: the STR participants (ISPB, clearing code, names, start date), by
/// clearing code or ISPB, and the whole list (bank.R1 to bank.R8).
///
/// Import with a prefix: `import 'package:brasil_interface/bank.dart' as bank;`
library;

import 'package:brasil_interface/src/generated/bank_data.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _code = Shape(
  rule: 'bank.R2',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-9]{3}$'),
);
final Shape _ispb = Shape(
  rule: 'bank.R2',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-9]{8}$'),
);

/// One participant of the STR, as [getByCode], [getByIspb] and [list] return
/// it (bank.R8). [code] is null when the participant has none.
final class BankInfo {
  /// Creates one participant.
  const new({
    required this.ispb,
    required this.shortName,
    required this.code,
    required this.participatesInCompe,
    required this.mainAccess,
    required this.fullName,
    required this.startDate,
  });

  /// The 8-digit ISPB.
  final String ispb;

  /// The short name.
  final String shortName;

  /// The 3-digit clearing code, or null.
  final String? code;

  /// Whether the participant takes part in compensation (`Sim` is true).
  final bool participatesInCompe;

  /// The main access channel.
  final String mainAccess;

  /// The full name.
  final String fullName;

  /// The start date, `YYYY-MM-DD`.
  final String startDate;
}

/// The participant with this 3-digit clearing code, or null when there is none
/// (C-NULL-1).
BankInfo? getByCode(String code) {
  final key = canonical(code, _code);
  if (key == null) return null;
  for (final row in bankBanks) {
    if (row.$3 == key) return _info(row);
  }
  return null;
}

/// The participant with this 8-digit ISPB, or null when there is none
/// (C-NULL-1).
BankInfo? getByIspb(String ispb) {
  final key = canonical(ispb, _ispb);
  if (key == null) return null;
  for (final row in bankBanks) {
    if (row.$1 == key) return _info(row);
  }
  return null;
}

/// All 474 participants, in ascending ISPB order (bank.R7).
List<BankInfo> list() => [for (final row in bankBanks) _info(row)];

BankInfo _info((String, String, String?, String, String, String, String) row) =>
    BankInfo(
      ispb: row.$1,
      shortName: row.$2,
      code: row.$3,
      participatesInCompe: row.$4 == 'Sim',
      mainAccess: row.$5,
      fullName: row.$6,
      startDate: row.$7,
    );
