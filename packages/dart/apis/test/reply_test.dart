// The reply reader on field shapes the replay fixtures do not send: a decimal
// read from its text, and a number, text or list of the wrong type.
import 'dart:convert';

import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/http.dart';
import 'package:brasil_interface_apis/src/reply.dart';
import 'package:test/test.dart';

// The number key of one call. A reply cannot know it.
const _key = '5f0c2a9e';

void main() {
  test(
    'a decimal keeps the digits the reply sends, in short form (brasilApi.R18)',
    () {
      Item body(String json) =>
          Item('x.y', jsonDecode(numbersAsText('{"v": $json}', _key)), _key);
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
    expect(numbersAsText('{"v": "1e-3 and 2"}', _key), '{"v": "1e-3 and 2"}');
  });

  test('an optional key the reply does not have is upstream', () {
    final item = Item('x.y', <String, Object?>{});
    expect(
      () => item.optText('t'),
      throwsA(isA<BrasilInterfaceApiException>()),
    );
    expect(() => item.optInt('n'), throwsA(isA<BrasilInterfaceApiException>()));
  });

  test('a number after a 100 KB string or 1 MiB of escapes is text', () {
    final long = 'a' * 102400;
    final escapes = r'\n' * 524288;
    final body = Item(
      'x.y',
      jsonDecode(
        numbersAsText('{"s": "$long", "t": "$escapes", "v": 1.5}', _key),
      ),
      _key,
    );
    expect(body.decimal('v'), '1.5');
  });

  test('a decimal that is not a number marker is upstream', () {
    final items = [
      Item('x.y', {'v': 13.0}, _key),
      Item('x.y', {
        'v': {_key: '1', 'x': 2},
      }, _key),
      Item('x.y', {
        'v': {_key: 1},
      }, _key),
      Item('x.y', {
        'v': {'\u0001': '1'},
      }, _key),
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
        Item('x.y', jsonDecode(numbersAsText('{"v": $json}', _key)), _key);
    expect(body('2.$zeros').decimal('v'), '2');
    expect(body('2.${zeros}1').decimal('v'), '2.${zeros}1');
    final unclosed = '"${r'\"' * 100000}';
    expect(numbersAsText(unclosed, _key), unclosed);
  });
}
