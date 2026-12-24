import 'package:brasil_interface/cnpj.dart' as cnpj;
import 'package:test/test.dart';

void main() {
  test('accepts numeric and alphanumeric forms, lower case included', () {
    expect(cnpj.isValid('18.256.702/0001-04'), isTrue);
    expect(cnpj.isValid('12.ABC.345/01DE-35'), isTrue);
    expect(cnpj.isValid('12.abc.345/01de-35'), isTrue);
    expect(cnpj.isValid('12.ABC.345/01DE-36'), isFalse);
  });

  test('formats and parses without checking the check digits', () {
    expect(cnpj.format('12ABC34501DE35'), '12.ABC.345/01DE-35');
    expect(cnpj.parse('12.abc.345/01de-35'), '12ABC34501DE35');
  });

  test('generates values that pass isValid', () {
    expect(cnpj.isValid(cnpj.generate()), isTrue);
    expect(cnpj.generate(formatted: true), hasLength(18));
  });

  test('getInfo splits root, branch and check digits', () {
    final info = cnpj.getInfo('18.256.702/0001-04');
    expect(info.root, '18256702');
    expect(info.branch, '0001');
    expect(info.checkDigits, '81');

    final alphanumeric = cnpj.getInfo('12abc34501de35');
    expect(alphanumeric.root, '12ABC345');
    expect(alphanumeric.branch, '01DE');
  });

  test('getInfo names R5 for a wrong first check digit', () {
    expect(
      () => cnpj.getInfo('18256702000114'),
      throwsA(
        isA<cnpj.BrasilInterfaceException>()
            .having((e) => e.kind, 'kind', cnpj.ErrorKind.invalidCheckDigit)
            .having((e) => e.function, 'function', 'cnpj.getInfo')
            .having((e) => e.rule, 'rule', 'cnpj.R5'),
      ),
    );
  });

  test('getInfo names R6 for a wrong second check digit', () {
    expect(
      () => cnpj.getInfo('18256702000105'),
      throwsA(
        isA<cnpj.BrasilInterfaceException>()
            .having((e) => e.kind, 'kind', cnpj.ErrorKind.invalidCheckDigit)
            .having((e) => e.rule, 'rule', 'cnpj.R6'),
      ),
    );
  });

  test('getInfo checks the shape first, with rule R1', () {
    expect(
      () => cnpj.getInfo('1122233300018'),
      throwsA(
        isA<cnpj.BrasilInterfaceException>()
            .having((e) => e.kind, 'kind', cnpj.ErrorKind.invalidInput)
            .having((e) => e.rule, 'rule', 'cnpj.R1'),
      ),
    );
  });
}
