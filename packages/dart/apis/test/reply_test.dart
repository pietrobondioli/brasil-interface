// The reply reader on field shapes the replay fixtures do not send: a whole
// number written as a double, and a number, text or list of the wrong type.
import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/reply.dart';
import 'package:test/test.dart';

void main() {
  test('a decimal is in short form, and a whole one has no .0', () {
    final item = Item('x.y', {'whole': 13.0, 'rate': 13.75, 'big': 1e21});
    expect(item.decimal('whole'), '13');
    expect(item.decimal('rate'), '13.75');
    expect(
      () => item.decimal('big'),
      throwsA(isA<BrasilInterfaceApiException>()),
    );
  });

  test('a field of the wrong type is upstream', () {
    final item = Item('x.y', {'n': 2.5, 's': 1, 'd': 'x'});
    for (final read in <Object? Function()>[
      () => item.optInt('n'),
      () => item.text('s'),
      () => item.decimal('d'),
    ]) {
      expect(
        read,
        throwsA(
          isA<BrasilInterfaceApiException>().having(
            (e) => e.kind,
            'kind',
            ErrorKind.upstream,
          ),
        ),
      );
    }
  });
}
