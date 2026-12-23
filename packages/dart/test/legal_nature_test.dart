import 'package:brasil_interface/legal_nature.dart' as legal_nature;
import 'package:test/test.dart';

Matcher _error(legal_nature.ErrorKind kind, String fn, String rule) => throwsA(
  isA<legal_nature.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.function, 'function', fn)
      .having((e) => e.rule, 'rule', rule),
);

void main() {
  test('accepts a code with or without the hyphen, and spaces at the ends and '
      'inside', () {
    expect(legal_nature.isValid('206-2'), isTrue);
    expect(legal_nature.isValid('2062'), isTrue);
    expect(legal_nature.isValid(' 2 06-2 '), isTrue);
    expect(legal_nature.isValid('\u00A02062\u3000'), isTrue);
  });

  test('counts the 256 code points before the trim', () {
    expect(legal_nature.isValid('2062${' ' * 252}'), isTrue);
    expect(legal_nature.isValid('${' ' * 253}2062'), isFalse);
  });

  test('rejects codes outside the table and wrong shapes', () {
    for (final v in [
      '1000',
      '0000',
      '2062x',
      '206.2',
      '206-',
      '20622',
      '206',
      '\uFF12\uFF10\uFF16\uFF12',
      '2\n062',
      '',
      '2_062',
    ]) {
      expect(legal_nature.isValid(v), isFalse, reason: v);
      expect(legal_nature.get(v), isNull, reason: v);
    }
  });

  test('is false for a value over the cap', () {
    expect(legal_nature.isValid('2062' * 65), isFalse);
  });

  test('get gives the record and the category of a code', () {
    final info = legal_nature.get('2062')!;
    expect(info.code, '2062');
    expect(info.description, 'Sociedade Empresária Limitada');
    expect(info.category, '2');
    expect(legal_nature.get('101-5')?.code, '1015');
  });

  test('getDescription is null outside the table', () {
    expect(legal_nature.getDescription('206'), isNull);
    expect(
      legal_nature.getDescription('206-2'),
      'Sociedade Empresária Limitada',
    );
  });

  test('format prints the hyphen and checks only the shape', () {
    expect(legal_nature.format('2062'), '206-2');
    expect(legal_nature.format('1000'), '100-0');
    expect(
      () => legal_nature.format('206.2'),
      _error(
        legal_nature.ErrorKind.invalidInput,
        'legalNature.format',
        'legalNature.R8',
      ),
    );
    expect(
      () => legal_nature.format('2' * 257),
      _error(
        legal_nature.ErrorKind.invalidInput,
        'legalNature.format',
        'legalNature.R8',
      ),
    );
  });

  test('parse gives the four digits and names R8 for a wrong shape', () {
    expect(legal_nature.parse('206-2'), '2062');
    expect(
      () => legal_nature.parse('20622'),
      _error(
        legal_nature.ErrorKind.invalidInput,
        'legalNature.parse',
        'legalNature.R8',
      ),
    );
  });

  test('generate gives one code of the table', () {
    for (var i = 0; i < 20; i++) {
      expect(legal_nature.isValid(legal_nature.generate()), isTrue);
    }
  });

  test('list gives the 92 records in code order', () {
    final codes = legal_nature.list().map((r) => r.code).toList();
    expect(codes, hasLength(92));
    expect(codes, [...codes]..sort());
  });

  test('listByCategory gives one category and trims it', () {
    expect(legal_nature.listByCategory('1'), hasLength(32));
    expect(legal_nature.listByCategory(' 4 '), hasLength(6));
    expect(legal_nature.listByCategory('${' ' * 256}1'), hasLength(32));
    expect(legal_nature.listByCategory('5').map((r) => r.category).toSet(), {
      '5',
    });
  });

  test('listByCategory rejects anything that is not 1 to 5', () {
    for (final v in ['0', '6', '', '15', '1.0', '\u0661']) {
      expect(
        () => legal_nature.listByCategory(v),
        _error(
          legal_nature.ErrorKind.invalidArgument,
          'legalNature.listByCategory',
          'legalNature.R10',
        ),
        reason: v,
      );
    }
  });
}
