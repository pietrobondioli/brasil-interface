import 'package:brasil_interface/cid10.dart' as cid10;
import 'package:test/test.dart';

Matcher _error(cid10.ErrorKind kind, String rule) => throwsA(
  isA<cid10.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('cid10.')),
);

void main() {
  test('accepts a code of the list, with or without the dot, in any case', () {
    expect(cid10.isValid('A00.0'), isTrue);
    expect(cid10.isValid('A000'), isTrue);
    expect(cid10.isValid(' a00.0 '), isTrue);
    expect(cid10.isValid('U80.1'), isTrue);
  });

  test('accepts a category with no subdivision, rejects one with them', () {
    expect(cid10.isValid('A09'), isTrue);
    expect(cid10.isValid('B99'), isTrue);
    expect(cid10.isValid('A00'), isFalse);
    expect(cid10.isValid('U80'), isFalse);
  });

  test('rejects a code not in the list or of the wrong shape', () {
    for (final value in [
      'A.00',
      'A0000',
      '1A00',
      'A0O.0',
      'Ａ00.0',
      'A!00',
      '',
      'A${'0' * 256}',
    ]) {
      expect(cid10.isValid(value), isFalse, reason: value);
    }
  });

  test('format gives AAA.D for four characters and AAA for three', () {
    expect(cid10.format('A00.0'), 'A00.0');
    expect(cid10.format('a000'), 'A00.0');
    expect(cid10.format('A.09'), 'A09');
    expect(cid10.format('A00'), 'A00');
  });

  test('parse gives the canonical form with no dot', () {
    expect(cid10.parse('A00.0'), 'A000');
    expect(cid10.parse(' U80.1 '), 'U801');
    expect(cid10.parse('a09'), 'A09');
  });

  test('a misplaced letter or digit is cid10.R1', () {
    expect(
      () => cid10.format('A0000'),
      _error(cid10.ErrorKind.invalidInput, 'cid10.R1'),
    );
    expect(
      () => cid10.parse('A0O.0'),
      _error(cid10.ErrorKind.invalidInput, 'cid10.R1'),
    );
  });

  test('a symbol is cid10.R2, a non-digit number is cid10.R1', () {
    expect(
      () => cid10.format('A!00'),
      _error(cid10.ErrorKind.invalidInput, 'cid10.R2'),
    );
    expect(
      () => cid10.parse('A\u00A700'),
      _error(cid10.ErrorKind.invalidInput, 'cid10.R2'),
    );
    expect(
      () => cid10.parse('A\u00B200'),
      _error(cid10.ErrorKind.invalidInput, 'cid10.R1'),
    );
  });

  test('a value over the cap is cid10.R1', () {
    expect(
      () => cid10.format('A${'0' * 300}'),
      _error(cid10.ErrorKind.invalidInput, 'cid10.R1'),
    );
  });

  test('get returns the record, with empty flags as null', () {
    final record = cid10.get('A00.0');
    expect(record?.code, 'A000');
    expect(
      record?.description,
      'Cólera devida a Vibrio cholerae 01, biótipo cholerae',
    );
    expect(
      [record?.classif, record?.restrSexo, record?.causaObito],
      [null, null, null],
    );
    expect(cid10.get('Z99.9'), isNotNull);
  });

  test('get returns the flags the source gives', () {
    List<String?> flags(String code) {
      final r = cid10.get(code);
      return [r?.classif, r?.restrSexo, r?.causaObito];
    }

    expect(flags('D630'), ['*', null, null]);
    expect(flags('A065'), ['+', null, null]);
    expect(flags('A34'), [null, 'F', null]);
    expect(flags('B260'), ['+', 'M', null]);
    expect(flags('A311'), [null, null, 'N']);
  });

  test('get is null for an absent or malformed key', () {
    for (final value in ['A00', '', '1A00']) {
      expect(cid10.get(value), isNull, reason: value);
    }
  });
}
