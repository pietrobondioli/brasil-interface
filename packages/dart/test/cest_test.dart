import 'package:brasil_interface/cest.dart' as cest;
import 'package:test/test.dart';

Matcher _error(cest.ErrorKind kind, String fn, String rule) => throwsA(
  isA<cest.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.function, 'function', fn)
      .having((e) => e.rule, 'rule', rule),
);

void main() {
  test('formats 7 digits as SS.III.SS, with or without separators, without '
      'checking the segment list', () {
    expect(cest.format('0100100'), '01.001.00');
    expect(cest.format(' 01 001 00 '), '01.001.00');
    expect(cest.format('99.999.99'), '99.999.99');
  });

  test('names R1 for a wrong length, a letter or an empty value, and R3 for '
      'another symbol', () {
    expect(
      () => cest.format('01.001.0'),
      _error(cest.ErrorKind.invalidInput, 'cest.format', 'cest.R1'),
    );
    expect(
      () => cest.format('01.001.0A'),
      _error(cest.ErrorKind.invalidInput, 'cest.format', 'cest.R1'),
    );
    expect(
      () => cest.format('01/001/00'),
      _error(cest.ErrorKind.invalidInput, 'cest.format', 'cest.R3'),
    );
    expect(
      () => cest.format(''),
      _error(cest.ErrorKind.invalidInput, 'cest.format', 'cest.R1'),
    );
    expect(
      () => cest.format('0' * 257),
      _error(cest.ErrorKind.invalidInput, 'cest.format', 'cest.R1'),
    );
  });

  test('returns the 7-digit canonical form', () {
    expect(cest.parse('01.001.00'), '0100100');
    expect(cest.parse('0100100'), '0100100');
    expect(cest.parse('27.000.00'), '2700000');
    expect(
      () => cest.parse('01.001.0'),
      _error(cest.ErrorKind.invalidInput, 'cest.parse', 'cest.R1'),
    );
  });

  test('isValid and get read only the items in force', () {
    expect(cest.isValid('03.010.00'), isTrue);
    expect(cest.isValid('01.110.00'), isFalse);
    final info = cest.get('01.001.00')!;
    expect(info.cest, '0100100');
    expect(info.segment, 'Autopeças');
    expect(info.items.map((i) => (i.annex, i.item)), [('II', '1.0')]);
    expect(cest.get('01.110.00'), isNull);
  });
}
