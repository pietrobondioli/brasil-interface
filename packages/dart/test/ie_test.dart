import 'package:brasil_interface/ie.dart' as ie;
import 'package:brasil_interface/src/respond.dart';
import 'package:test/test.dart';

void main() {
  test('generate gives a valid SP commercial registration in both forms', () {
    for (var i = 0; i < 2000; i++) {
      final plain = ie.generate(uf: 'SP');
      expect(plain, matches(RegExp(r'^[0-9]{12}$')));
      expect(ie.isValid(plain, 'SP'), isTrue);

      final masked = ie.generate(uf: 'sp', formatted: true);
      expect(
        masked,
        matches(RegExp(r'^[0-9]{3}\.[0-9]{3}\.[0-9]{3}\.[0-9]{3}$')),
      );
      expect(ie.isValid(masked, 'SP'), isTrue);
    }
  });

  test('generate without uf draws a supported UF', () {
    for (var i = 0; i < 200; i++) {
      expect(ie.isValid(ie.generate(), 'SP'), isTrue);
    }
  });

  test('generate varies: 2000 draws give almost all different values', () {
    final values = {for (var i = 0; i < 2000; i++) ie.generate(uf: 'SP')};
    expect(values.length, greaterThan(1990));
  });

  test('generate is unsupported for each of the other 26 UFs', () {
    const others = [
      'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', //
      'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', //
      'SE', 'TO', //
    ];
    for (final uf in others) {
      expect(
        () => ie.generate(uf: uf),
        throwsA(
          isA<ie.BrasilInterfaceException>()
              .having((e) => e.kind, 'kind', ie.ErrorKind.unsupported)
              .having((e) => e.rule, 'rule', 'ie.R1'),
        ),
        reason: uf,
      );
    }
  });

  test('generate raises invalid_argument for a UF that is not one of 27', () {
    for (final uf in ['XX', 'S', 'SPP']) {
      expect(
        () => ie.generate(uf: uf),
        throwsA(
          isA<ie.BrasilInterfaceException>()
              .having((e) => e.kind, 'kind', ie.ErrorKind.invalidArgument)
              .having((e) => e.field, 'field', 'uf'),
        ),
        reason: uf,
      );
    }
  });

  test('generate raises invalid_argument for an unknown or bad option', () {
    for (final options in [
      '{"bogus":true}',
      '{"formatted":"yes"}',
      '{"uf":5}',
    ]) {
      final response = respond(
        '{"fn":"ie.generate","args":[],"options":$options}',
      );
      expect(response['error'], containsPair('kind', 'invalid_argument'));
    }
  });
}
