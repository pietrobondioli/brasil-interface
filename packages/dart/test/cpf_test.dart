import 'package:brasil_interface/cpf.dart' as cpf;
import 'package:test/test.dart';

void main() {
  test('accepts masked and bare forms and rejects a wrong check digit', () {
    expect(cpf.isValid('529.982.247-25'), isTrue);
    expect(cpf.isValid(' 52998224725 '), isTrue);
    expect(cpf.isValid('52998224726'), isFalse);
    expect(cpf.isValid('11111111111'), isFalse);
  });

  test('obfuscates positions 1-3 and 10-11 on request', () {
    expect(cpf.format('52998224725', obfuscate: true), '***.982.247-**');
    expect(cpf.format('52998224725'), '529.982.247-25');
  });

  test('generates values that pass isValid, masked or not', () {
    expect(cpf.isValid(cpf.generate()), isTrue);
    expect(
      cpf.generate(formatted: true),
      matches(RegExp(r'^\d{3}\.\d{3}\.\d{3}-\d{2}$')),
    );
  });

  test(
    'reports the fiscal region and rejects a bad check digit in getInfo',
    () {
      final info = cpf.getInfo('529.982.247-25');
      expect(info.fiscalRegion, '7');
      expect(info.states, ['ES', 'RJ']);
      expect(
        () => cpf.getInfo('52998224726'),
        throwsA(
          isA<cpf.BrasilInterfaceException>()
              .having((e) => e.kind, 'kind', cpf.ErrorKind.invalidCheckDigit)
              .having((e) => e.function, 'function', 'cpf.getInfo'),
        ),
      );
    },
  );

  test('throws invalid_input for a wrong shape', () {
    expect(
      () => cpf.parse('5299822472'),
      throwsA(
        isA<cpf.BrasilInterfaceException>().having(
          (e) => e.kind,
          'kind',
          cpf.ErrorKind.invalidInput,
        ),
      ),
    );
  });
}
