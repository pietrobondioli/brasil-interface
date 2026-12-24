import 'package:brasil_interface/cep.dart' as cep;
import 'package:test/test.dart';

Matcher _error(cep.ErrorKind kind, String rule) => throwsA(
  isA<cep.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('cep.')),
);

void main() {
  test('accepts 8 digits with the mask, spaces or none (R1, R2)', () {
    expect(cep.isValid('01311-000'), isTrue);
    expect(cep.isValid('01311000'), isTrue);
    expect(cep.isValid(' 01310 100 '), isTrue);
    expect(cep.isValid('00000000'), isTrue);
  });

  test('rejects a wrong length, a letter, a slash and full-width digits', () {
    expect(cep.isValid('1310100'), isFalse);
    expect(cep.isValid('013101000'), isFalse);
    expect(cep.isValid('01310-10a'), isFalse);
    expect(cep.isValid('01310/100'), isFalse);
    expect(cep.isValid('０１３１０１００'), isFalse);
    expect(cep.isValid(''), isFalse);
  });

  test('returns false, not an error, for a value over 256 code points', () {
    expect(cep.isValid('0' * 257), isFalse);
    expect(
      () => cep.format('0' * 257),
      throwsA(isA<cep.BrasilInterfaceException>()),
    );
  });

  test('formats 8 digits as 00000-000 (R6)', () {
    expect(cep.format('01310100'), '01310-100');
    expect(cep.format(' 01310-100 '), '01310-100');
  });

  test('format names the rule that fails: R1 length, R2 symbol, R3 letter', () {
    expect(
      () => cep.format('1310100'),
      _error(cep.ErrorKind.invalidInput, 'cep.R1'),
    );
    expect(() => cep.format(''), _error(cep.ErrorKind.invalidInput, 'cep.R1'));
    expect(
      () => cep.format('01310/100'),
      _error(cep.ErrorKind.invalidInput, 'cep.R2'),
    );
    expect(
      () => cep.format('01310-10a'),
      _error(cep.ErrorKind.invalidInput, 'cep.R3'),
    );
    expect(
      () => cep.format('０１３１０１００'),
      _error(cep.ErrorKind.invalidInput, 'cep.R2'),
    );
  });

  test('generates a CEP that passes isValid, plain or masked', () {
    expect(cep.isValid(cep.generate()), isTrue);
    expect(cep.generate(), matches(RegExp(r'^[0-9]{8}$')));
    expect(
      cep.generate(formatted: true),
      matches(RegExp(r'^[0-9]{5}-[0-9]{3}$')),
    );
  });

  test('parse gives the 8 digits without the mask (R16)', () {
    expect(cep.parse('01310-100'), '01310100');
    expect(cep.parse(' 01310.100 '), '01310100');
  });

  test('parse names the rule of each wrong shape', () {
    expect(
      () => cep.parse('1310100'),
      _error(cep.ErrorKind.invalidInput, 'cep.R1'),
    );
    expect(
      () => cep.parse('01310/100'),
      _error(cep.ErrorKind.invalidInput, 'cep.R2'),
    );
    expect(
      () => cep.parse('01310-10a'),
      _error(cep.ErrorKind.invalidInput, 'cep.R3'),
    );
  });

  test('a symbol is R2 even after a letter, as in the TS package', () {
    expect(
      () => cep.parse('0131a/100'),
      _error(cep.ErrorKind.invalidInput, 'cep.R2'),
    );
  });

  test('getState gives the UF that owns the range (R19)', () {
    expect(cep.getState('01311-000').uf, 'SP');
    expect(cep.getState('78900000').uf, 'RO');
  });

  test('getState names the shape rule of a wrong value', () {
    expect(
      () => cep.getState('1310100'),
      _error(cep.ErrorKind.invalidInput, 'cep.R1'),
    );
    expect(
      () => cep.getState('01310-10a'),
      _error(cep.ErrorKind.invalidInput, 'cep.R3'),
    );
  });

  test('getState raises out_of_range below 01000000 (R21)', () {
    expect(
      () => cep.getState('00500-000'),
      _error(cep.ErrorKind.outOfRange, 'cep.R21'),
    );
  });

  test('getState raises unsupported for a range with no UF (R20)', () {
    expect(
      () => cep.getState('69300-000'),
      _error(cep.ErrorKind.unsupported, 'cep.R20'),
    );
  });
}
