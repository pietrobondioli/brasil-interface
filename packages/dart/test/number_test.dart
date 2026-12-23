import 'package:brasil_interface/number.dart' as number;
import 'package:test/test.dart';

Matcher _error(number.ErrorKind kind, String rule) => throwsA(
  isA<number.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', 'number.convertToWords'),
);

void main() {
  test('writes small numbers with the join e', () {
    expect(number.convertToWords('0'), 'zero');
    expect(number.convertToWords('19'), 'dezenove');
    expect(number.convertToWords('21'), 'vinte e um');
    expect(number.convertToWords('101'), 'cento e um');
    expect(number.convertToWords('999'), 'novecentos e noventa e nove');
  });

  test('writes thousands, millions and billions', () {
    expect(number.convertToWords('1205'), 'mil duzentos e cinco');
    expect(number.convertToWords('1001'), 'mil e um');
    expect(number.convertToWords('1101'), 'mil cento e um');
    expect(number.convertToWords('1000100'), 'um milhão e cem');
    expect(number.convertToWords('2000000'), 'dois milhões');
    expect(number.convertToWords('2000000000'), 'dois bilhões');
  });

  test('fourteen takes either spelling', () {
    expect(number.convertToWords('14'), 'quatorze');
    expect(
      number.convertToWords('14', fourteen: number.Fourteen.catorze),
      'catorze',
    );
    expect(
      number.convertToWords('214', fourteen: number.Fourteen.catorze),
      'duzentos e catorze',
    );
  });

  test('feminine turns the units and the hundreds feminine before mil', () {
    const feminine = number.Gender.feminine;
    expect(number.convertToWords('1', gender: feminine), 'uma');
    expect(number.convertToWords('2', gender: feminine), 'duas');
    expect(number.convertToWords('202', gender: feminine), 'duzentas e duas');
    expect(number.convertToWords('2000', gender: feminine), 'duas mil');
    expect(number.convertToWords('2000000', gender: feminine), 'dois milhões');
  });

  test('strips spaces and leading zeros', () {
    expect(number.convertToWords('  007  '), 'sete');
    expect(number.convertToWords('000'), 'zero');
  });

  test('rejects a value that is not digits (R1)', () {
    for (final bad in ['', '   ', '1 2', '1,5', '-1', '1a']) {
      expect(
        () => number.convertToWords(bad),
        _error(number.ErrorKind.invalidInput, 'number.R1'),
      );
    }
  });

  test('rejects a value over 256 code points (R2)', () {
    expect(
      () => number.convertToWords('1' * 257),
      _error(number.ErrorKind.invalidInput, 'number.R2'),
    );
  });

  test('rejects ten to the twelfth and more (R10)', () {
    expect(
      () => number.convertToWords('1000000000000'),
      _error(number.ErrorKind.outOfRange, 'number.R10'),
    );
  });
}
