import 'package:brasil_interface/boleto.dart' as boleto;
import 'package:test/test.dart';

void main() {
  test('masks a bank barcode into its digitable line', () {
    expect(
      boleto.format('00196100000000123450000001234567890123456789'),
      '00190.00009 01234.567897 01234.567897 6 10000000012345',
    );
  });

  test('masks an arrecadacao barcode into four blocks with their DVs', () {
    expect(
      boleto.format('84670000001435900240200240500024384221010811'),
      '84670000001-7 43590024020-9 02405000243-5 84221010811-9',
    );
  });

  test('rejects an arrecadacao identifier outside 6 to 9 (R8)', () {
    expect(
      () => boleto.format('84030000001435900240200240500024384221010811'),
      throwsA(
        isA<boleto.BrasilInterfaceException>()
            .having((e) => e.kind, 'kind', boleto.ErrorKind.invalidInput)
            .having((e) => e.rule, 'rule', 'boleto.R8')
            .having((e) => e.function, 'function', 'boleto.format'),
      ),
    );
  });

  test('rejects a digitable line in format (R15)', () {
    expect(
      () => boleto.format(
        '00190.00009 01234.567897 01234.567897 6 10000000012345',
      ),
      throwsA(
        isA<boleto.BrasilInterfaceException>().having(
          (e) => e.rule,
          'rule',
          'boleto.R15',
        ),
      ),
    );
  });

  test('generates a bank barcode that passes isValid, or its line', () {
    final barcode = boleto.generate();
    expect(barcode, matches(RegExp(r'^[0-79][0-9]{43}$')));
    expect(boleto.isValid(barcode), isTrue);

    final line = boleto.generate(formatted: true);
    expect(
      line,
      matches(RegExp(r'^\d{5}\.\d{5} \d{5}\.\d{6} \d{5}\.\d{6} \d \d{14}$')),
    );
    expect(boleto.isValid(line), isTrue);
  });

  // DEC-301: 200 draws each, plain and formatted. Every value passes isValid,
  // and getInfo accepts it (it throws otherwise).
  test('generates 200 values each that getInfo accepts', () {
    for (var i = 0; i < 200; i++) {
      final barcode = boleto.generate();
      expect(boleto.isValid(barcode), isTrue);
      boleto.getInfo(barcode);

      final line = boleto.generate(formatted: true);
      expect(boleto.isValid(line), isTrue);
      boleto.getInfo(line);
    }
  });
}
