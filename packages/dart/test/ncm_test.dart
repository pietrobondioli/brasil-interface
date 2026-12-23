import 'package:brasil_interface/ncm.dart' as ncm;
import 'package:test/test.dart';

Matcher _error(ncm.ErrorKind kind, String fn, String rule) => throwsA(
  isA<ncm.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.function, 'function', fn)
      .having((e) => e.rule, 'rule', rule),
);

void main() {
  test('accepts an item with its dots, without them, and with dots or spaces '
      'anywhere', () {
    expect(ncm.isValid('0101.21.00'), isTrue);
    expect(ncm.isValid('01012100'), isTrue);
    expect(ncm.isValid('0101 21 00'), isTrue);
    expect(ncm.isValid('0101 .21.00'), isTrue);
    expect(ncm.isValid(' 9706.90.00 '), isTrue);
  });

  test('rejects a heading, a subheading, a subdivision, an unknown item and a '
      'letter', () {
    expect(ncm.isValid('0101.2'), isFalse);
    expect(ncm.isValid('0101.21'), isFalse);
    expect(ncm.isValid('0102.29.1'), isFalse);
    expect(ncm.isValid('0101.21.01'), isFalse);
    expect(ncm.isValid('0101.21.00 Ex 01'), isFalse);
    expect(ncm.isValid('0101.21.0A'), isFalse);
    expect(ncm.isValid(''), isFalse);
  });

  test('refuses a dot out of place on a complete code, as R3', () {
    expect(ncm.isValid('01.01.21.00'), isFalse);
    expect(ncm.isValid('0101.2100'), isFalse);
    expect(
      () => ncm.format('0101.2100'),
      _error(ncm.ErrorKind.invalidInput, 'ncm.format', 'ncm.R3'),
    );
    expect(
      () => ncm.parse('01.01.21.00'),
      _error(ncm.ErrorKind.invalidInput, 'ncm.parse', 'ncm.R3'),
    );
  });

  test('formats an item as NNNN.NN.NN and parses it to eight digits', () {
    expect(ncm.format('01012100'), '0101.21.00');
    expect(ncm.format('0101.21.01'), '0101.21.01');
    expect(ncm.parse('0101.21.00'), '01012100');
    expect(ncm.parse(' 0101 21 00 '), '01012100');
  });

  test('raises invalid_input with ncm.R1 for a value of the wrong shape', () {
    expect(
      () => ncm.format('0101.21'),
      _error(ncm.ErrorKind.invalidInput, 'ncm.format', 'ncm.R1'),
    );
    expect(
      () => ncm.parse('0101-21.00'),
      _error(ncm.ErrorKind.invalidInput, 'ncm.parse', 'ncm.R1'),
    );
  });
}
