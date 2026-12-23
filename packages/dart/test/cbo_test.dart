import 'package:brasil_interface/cbo.dart' as cbo;
import 'package:brasil_interface/src/generated/cbo_data.dart';
import 'package:test/test.dart';

Matcher _error(cbo.ErrorKind kind, String fn, String rule) => throwsA(
  isA<cbo.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.function, 'function', fn)
      .having((e) => e.rule, 'rule', rule),
);

void main() {
  test('accepts six digits or the printed form, with spaces anywhere', () {
    expect(cbo.parse('010105'), '010105');
    expect(cbo.parse('0101-05'), '010105');
    expect(cbo.parse(' 0101 - 05 '), '010105');
    expect(cbo.parse('010 105'), '010105');
    expect(cbo.parse('010105\n'), '010105');
  });

  test('format gives the printed mask and does not check the list', () {
    expect(cbo.format('612510'), '6125-10');
    expect(cbo.format('010106'), '0101-06');
  });

  test('a dot, a hyphen off its place or another symbol is cbo.R2', () {
    for (final value in [
      '0101.05',
      '010-105',
      '01010-5',
      '010105-',
      '0101\n05',
    ]) {
      expect(
        () => cbo.parse(value),
        _error(cbo.ErrorKind.invalidInput, 'cbo.parse', 'cbo.R2'),
        reason: value,
      );
    }
  });

  test(
    'a wrong length, a letter, a non-ASCII digit or an accent is cbo.R1',
    () {
      for (final value in [
        '01010',
        '0101050',
        '0101-5',
        '0101O5',
        '０１０１０５',
        '010105é',
        '',
        '   ',
      ]) {
        expect(
          () => cbo.format(value),
          _error(cbo.ErrorKind.invalidInput, 'cbo.format', 'cbo.R1'),
          reason: value,
        );
      }
    },
  );

  test('the cap comes before the symbol check and counts code points', () {
    const astral = '\u{1F642}';
    expect(cbo.isValid('010105${' ' * 250}'), isTrue);
    expect(cbo.isValid('010105${' ' * 251}'), isFalse);
    expect(
      () => cbo.parse('.${' ' * 256}'),
      _error(cbo.ErrorKind.invalidInput, 'cbo.parse', 'cbo.R1'),
    );
    expect(
      () => cbo.parse('.${astral * 129}'),
      _error(cbo.ErrorKind.invalidInput, 'cbo.parse', 'cbo.R2'),
    );
    expect(
      () => cbo.parse('.${astral * 256}'),
      _error(cbo.ErrorKind.invalidInput, 'cbo.parse', 'cbo.R1'),
    );
    expect(
      () => cbo.parse('01.A'),
      _error(cbo.ErrorKind.invalidInput, 'cbo.parse', 'cbo.R2'),
    );
  });

  test('isValid is false and get is null for a malformed value', () {
    expect(cbo.isValid('0101.05'), isFalse);
    expect(cbo.get('0101.05'), isNull);
  });

  test('get returns the record of a code in the list', () {
    final record = cbo.get('0101-05');
    expect(record?.code, '010105');
    expect(record?.title, 'Oficial general da aeronáutica');
    expect(cbo.get('251205')?.title, 'Economista');
    expect(cbo.get('010106'), isNull);
    expect(cbo.isValid('010106'), isFalse);
  });

  test('the table holds 2,694 codes, each valid with its title', () {
    expect(cboCbo, hasLength(2694));
    for (final (code, title) in cboCbo) {
      expect(cbo.isValid(code), isTrue, reason: code);
      final record = cbo.get(code);
      expect([record?.code, record?.title], [code, title]);
    }
  });
}
