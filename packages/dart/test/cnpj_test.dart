import 'package:brasil_interface/cnpj.dart' as cnpj;
import 'package:test/test.dart';

void main() {
  test('accepts numeric and alphanumeric forms, lower case included', () {
    expect(cnpj.isValid('11.222.333/0001-81'), isTrue);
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
}
