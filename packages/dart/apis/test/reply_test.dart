// The reply reader on field shapes the replay fixtures do not send: a decimal
// read from its text, and a number, text or list of the wrong type.
import 'dart:convert';

import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/http.dart';
import 'package:brasil_interface_apis/src/reply.dart';
import 'package:test/test.dart';

void main() {
  test(
    'a decimal keeps the digits the reply sends, in short form (brasilApi.R18)',
    () {
      Item body(String json) =>
          Item('x.y', jsonDecode(numbersAsText('{"v": $json}')));
      expect(body('13.0').decimal('v'), '13');
      expect(body('13.75').decimal('v'), '13.75');
      expect(body('13.50').decimal('v'), '13.5');
      expect(body('0.0000001').decimal('v'), '0.0000001');
      expect(body('-2').decimal('v'), '-2');
      expect(
        () => body('1e-3').decimal('v'),
        throwsA(isA<BrasilInterfaceApiException>()),
      );
    },
  );

  test('a digit field is exactly count digits once drop is removed', () {
    expect(
      Item('x.y', {'c': '84713.012'}).digits('c', 8, drop: '.'),
      '84713012',
    );
    expect(
      () => Item('x.y', {'c': '8471301'}).digits('c', 8),
      throwsA(isA<BrasilInterfaceApiException>()),
    );
    expect(
      () => Item('x.y', {'c': '8471301a'}).digits('c', 8),
      throwsA(isA<BrasilInterfaceApiException>()),
    );
  });

  test('numbersAsText leaves a number inside a string alone', () {
    expect(numbersAsText('{"v": "1e-3 and 2"}'), '{"v": "1e-3 and 2"}');
  });

  test('a decimal that is not a number marker is upstream', () {
    final items = [
      Item('x.y', {'v': 13.0}),
      Item('x.y', {
        'v': {'\u0001': '1', 'x': 2},
      }),
      Item('x.y', {
        'v': {'\u0001': 1},
      }),
    ];
    for (final item in items) {
      expect(
        () => item.decimal('v'),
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

  test('a long input is handled in linear time', () {
    final zeros = '0' * 100000;
    Item body(String json) =>
        Item('x.y', jsonDecode(numbersAsText('{"v": $json}')));
    expect(body('2.$zeros').decimal('v'), '2');
    expect(body('2.${zeros}1').decimal('v'), '2.${zeros}1');
    final unclosed = '"${r'\"' * 100000}';
    expect(numbersAsText(unclosed), unclosed);
  });
}
