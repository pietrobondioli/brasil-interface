import 'package:brasil_interface/cns.dart' as cns;
import 'package:test/test.dart';

Matcher _error(cns.ErrorKind kind, String rule) => throwsA(
  isA<cns.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('cns.')),
);

void main() {
  test('accepts a definitive number with the check digit right', () {
    expect(cns.isValid('123456789010000'), isTrue);
    expect(cns.isValid('200055910360003'), isTrue);
    expect(cns.isValid('111111111110000'), isTrue);
  });

  test('accepts the remainder 0 and the remainder 1 cases', () {
    expect(cns.isValid('100700000000000'), isTrue);
    expect(cns.isValid('100000000060018'), isTrue);
  });

  test(
    'accepts a provisional number whose weighted sum is a multiple of 11',
    () {
      expect(cns.isValid('700000000000005'), isTrue);
      expect(cns.isValid('898001161218361'), isTrue);
      expect(cns.isValid('900012345678906'), isTrue);
    },
  );

  test('rejects a wrong check digit and a wrong prefix', () {
    for (final value in [
      '123456789010001',
      '111111111111111',
      '100700000000001',
      '100700000001000',
      '100000000060010',
      '100000000060008',
      '123456789011000',
      '700000000000006',
    ]) {
      expect(cns.isValid(value), isFalse, reason: value);
    }
  });

  test('rejects a first digit with no type and a bad shape', () {
    expect(cns.isValid('000000000000000'), isFalse);
    expect(cns.isValid('300000000000000'), isFalse);
    expect(cns.isValid('123.456.789-010000'), isFalse);
    expect(cns.isValid('12345678901000'), isFalse);
    expect(cns.isValid(''), isFalse);
  });

  test('spaces go, other separators do not', () {
    expect(cns.isValid('123 456 789 010 000'), isTrue);
    expect(cns.isValid('  123456789010000\t'), isTrue);
  });

  test('format and parse give the digits with no check', () {
    expect(cns.format('123 456 789 010 000'), '123456789010000');
    expect(cns.format('123456789010001'), '123456789010001');
    expect(cns.parse('  100000000060010  '), '100000000060010');
    expect(cns.parse('700000000000006'), '700000000000006');
  });

  test('a wrong length is cns.R1, a non-digit is cns.R2', () {
    expect(
      () => cns.format('12345'),
      _error(cns.ErrorKind.invalidInput, 'cns.R1'),
    );
    expect(() => cns.parse(''), _error(cns.ErrorKind.invalidInput, 'cns.R1'));
    expect(
      () => cns.format('123.456.789-010000'),
      _error(cns.ErrorKind.invalidInput, 'cns.R2'),
    );
    expect(
      () => cns.parse('１２３４５６７８９０１００００'),
      _error(cns.ErrorKind.invalidInput, 'cns.R2'),
    );
  });
}
