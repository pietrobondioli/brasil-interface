import 'package:brasil_interface/certidao.dart' as certidao;
import 'package:test/test.dart';

Matcher _error(certidao.ErrorKind kind, String rule) => throwsA(
  isA<certidao.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('certidao.')),
);

void main() {
  test('format builds the mask from 16 digits or keeps a mask', () {
    expect(certidao.format('1234562000000188'), '123456.2.0000001-88');
    expect(certidao.format('123456.2.0000001-88'), '123456.2.0000001-88');
    expect(certidao.format('123456.3.0000001-88'), '123456.3.0000001-88');
    expect(certidao.format(' 123456.2.0000001-88 '), '123456.2.0000001-88');
  });

  test('parse returns the 16 digits', () {
    expect(certidao.parse('123456.2.0000001-88'), '1234562000000188');
    expect(certidao.parse('1234562000000188'), '1234562000000188');
  });

  test('format and parse do not check the check digits', () {
    expect(certidao.format('123456.2.0000001-00'), '123456.2.0000001-00');
    expect(certidao.parse('123456.2.0000001-00'), '1234562000000100');
  });

  test('the book must be 2 or 3 (R3)', () {
    expect(
      () => certidao.format('1234564000000188'),
      _error(certidao.ErrorKind.invalidInput, 'certidao.R3'),
    );
    expect(
      () => certidao.parse('123456.4.0000001-88'),
      _error(certidao.ErrorKind.invalidInput, 'certidao.R3'),
    );
  });

  test('a separator in another place or a slash breaks R2', () {
    expect(
      () => certidao.parse('.23456.2.0000001-88'),
      _error(certidao.ErrorKind.invalidInput, 'certidao.R2'),
    );
    expect(
      () => certidao.parse('123456-2.0000001-88'),
      _error(certidao.ErrorKind.invalidInput, 'certidao.R2'),
    );
    expect(
      () => certidao.parse('123456.2.0000001/88'),
      _error(certidao.ErrorKind.invalidInput, 'certidao.R2'),
    );
    expect(
      () => certidao.parse('123456 2.0000001-88'),
      _error(certidao.ErrorKind.invalidInput, 'certidao.R2'),
    );
  });

  test('a letter, a length or an empty value breaks R1', () {
    expect(
      () => certidao.parse('A23456.2.0000001-88'),
      _error(certidao.ErrorKind.invalidInput, 'certidao.R1'),
    );
    expect(
      () => certidao.parse('123456220000018'),
      _error(certidao.ErrorKind.invalidInput, 'certidao.R1'),
    );
    expect(
      () => certidao.parse('12345620000001889'),
      _error(certidao.ErrorKind.invalidInput, 'certidao.R1'),
    );
    expect(
      () => certidao.parse(''),
      _error(certidao.ErrorKind.invalidInput, 'certidao.R1'),
    );
    expect(
      () => certidao.format('1' * 257),
      _error(certidao.ErrorKind.invalidInput, 'certidao.R1'),
    );
  });

  test('getInfo gives the four fields', () {
    final info = certidao.getInfo('123456.2.0000001-88');
    expect(info.cns, '123456');
    expect(info.book, '2');
    expect(info.number, '0000001');
    expect(info.checkDigits, '88');
    expect(info.toString(), contains('cns: 123456'));
  });

  test('getInfo accepts DD 98 and rejects DD 01 for one number', () {
    expect(certidao.getInfo('970000.2.0000042-98').checkDigits, '98');
    expect(
      () => certidao.getInfo('970000.2.0000042-01'),
      _error(certidao.ErrorKind.invalidCheckDigit, 'certidao.R4'),
    );
  });

  test('getInfo checks the shape before the check digits', () {
    expect(
      () => certidao.getInfo('97000020000042'),
      _error(certidao.ErrorKind.invalidInput, 'certidao.R1'),
    );
  });
}
