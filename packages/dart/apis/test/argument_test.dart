// Text arguments and the CEP checks that run before any request: a value that
// is not text, a city or street with a lone surrogate, and a CEP over the cap.
import 'package:brasil_interface_apis/brasil_api.dart' as brasil_api;
import 'package:brasil_interface_apis/cep.dart' as cep;
import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/generated/registry.dart';
import 'package:test/test.dart';

void main() {
  test('a text argument that is not a string is invalid_input', () async {
    for (final args in <List<Object?>>[
      [],
      [1],
      [null],
    ]) {
      await expectLater(
        registry['cep.getAddressInfo']!(
          args,
          const Options('cep.getAddressInfo', {}),
        ),
        throwsA(
          isA<BrasilInterfaceApiException>().having(
            (e) => e.kind,
            'kind',
            ErrorKind.invalidInput,
          ),
        ),
      );
    }
  });

  test(
    'a city or street that is not well-formed text is invalid_input',
    () async {
      await expectLater(
        cep.getInfoByAddress('SP', 'S\uD800ao', 'Paulista'),
        throwsA(
          isA<BrasilInterfaceApiException>().having(
            (e) => e.field,
            'field',
            'city',
          ),
        ),
      );
      await expectLater(
        cep.getInfoByAddress('SP', 'Sao', 'Paulista\uDC00'),
        throwsA(
          isA<BrasilInterfaceApiException>().having(
            (e) => e.field,
            'field',
            'street',
          ),
        ),
      );
    },
  );

  test(
    'a brasilApi key that is not well-formed is invalid_input (C-NORM-1)',
    () async {
      final calls = <Future<Object?> Function()>[
        () => brasil_api.cnpj('0000000000\uD80011'),
        () => brasil_api.ddd('1\uD800'),
        () => brasil_api.registroBrAvailability('exemplo\uD800.br'),
      ];
      for (final call in calls) {
        await expectLater(
          call(),
          throwsA(
            isA<BrasilInterfaceApiException>().having(
              (e) => e.kind,
              'kind',
              ErrorKind.invalidInput,
            ),
          ),
        );
      }
    },
  );

  test('a cep over 256 code points is invalid_input (C-NORM-8)', () async {
    await expectLater(
      cep.getAddressInfo('1' * 257),
      throwsA(
        isA<BrasilInterfaceApiException>().having(
          (e) => e.kind,
          'kind',
          ErrorKind.invalidInput,
        ),
      ),
    );
  });
}
