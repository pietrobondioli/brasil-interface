import 'package:brasil_interface/ie.dart' as ie;
import 'package:brasil_interface/src/respond.dart';
import 'package:test/test.dart';

void main() {
  test('generate gives a valid SP commercial registration in both forms', () {
    for (var i = 0; i < 2000; i++) {
      final plain = ie.generate('SP');
      expect(plain, matches(RegExp(r'^[0-9]{12}$')));
      expect(ie.isValid(plain, 'SP'), isTrue);

      final masked = ie.generate('sp', formatted: true);
      expect(
        masked,
        matches(RegExp(r'^[0-9]{3}\.[0-9]{3}\.[0-9]{3}\.[0-9]{3}$')),
      );
      expect(ie.isValid(masked, 'SP'), isTrue);
    }
  });

  test('generate is unsupported for each of the other 26 UFs', () {
    const others = [
      'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', //
      'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', //
      'SE', 'TO', //
    ];
    for (final uf in others) {
      expect(
        () => ie.generate(uf),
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
        () => ie.generate(uf),
        throwsA(
          isA<ie.BrasilInterfaceException>()
              .having((e) => e.kind, 'kind', ie.ErrorKind.invalidArgument)
              .having((e) => e.field, 'field', 'uf'),
        ),
        reason: uf,
      );
    }
  });

  test('generate raises invalid_argument for an unknown option', () {
    final response = respond(
      '{"fn":"ie.generate","args":["SP"],"options":{"bogus":true}}',
    );
    expect(response['error'], containsPair('kind', 'invalid_argument'));
  });
}
