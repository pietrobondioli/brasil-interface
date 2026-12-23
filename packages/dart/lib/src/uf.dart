import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

const Set<String> _ufs = {
  'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', //
  'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', //
  'SP', 'SE', 'TO', //
};
final RegExp _twoLetters = RegExp(r'^[A-Za-z]{2}$');

/// The canonical UF of an argument or option, or `invalid_argument` naming
/// [rule] (C-NORM-9 unless a domain has its own rule for a bad UF).
String ufOf(String fn, String value, [String rule = 'C-NORM-9']) {
  final code = trim(value);
  final uf = code.toUpperCase();
  if (!_twoLetters.hasMatch(code) || !_ufs.contains(uf)) {
    throw badArgument(fn, 'uf', rule, 'uf is not one of the 27 codes');
  }
  return uf;
}
