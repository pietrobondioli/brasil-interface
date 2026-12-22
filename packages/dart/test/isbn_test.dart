import 'package:brasil_interface/isbn.dart' as isbn;
import 'package:test/test.dart';

Matcher _error(isbn.ErrorKind kind, String rule) => throwsA(
  isA<isbn.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('isbn.')),
);

void main() {
  test('accepts ISBN-13 with prefix 978 or 979 and the check digit right', () {
    expect(isbn.isValid('978-92-95055-12-4'), isTrue);
    expect(isbn.isValid('9780306406157'), isTrue);
    expect(isbn.isValid('9791032305690'), isTrue);
    expect(isbn.isValid('9780000000040'), isTrue);
  });

  test('rejects a wrong check digit', () {
    expect(isbn.isValid('9780306406158'), isFalse);
    expect(isbn.isValid('9780000000041'), isFalse);
  });

  test('accepts prefix 979 and rejects any other prefix', () {
    expect(isbn.isValid('9791032305690'), isTrue);
    expect(isbn.isValid('9770306406157'), isFalse);
    expect(isbn.isValid('1234567890123'), isFalse);
  });

  test('rejects ISBN-10, and any length other than 13', () {
    expect(isbn.isValid('0306406152'), isFalse);
    expect(isbn.isValid('030640615X'), isFalse);
    expect(isbn.isValid('978030640615'), isFalse);
    expect(isbn.isValid('97803064061577'), isFalse);
  });

  test(
    'removes hyphens and spaces, anywhere, and rejects other characters',
    () {
      expect(isbn.isValid('978-0-306-40615-7'), isTrue);
      expect(isbn.isValid('978 0306406157'), isTrue);
      expect(isbn.isValid('9780306406157 '), isTrue);
      expect(isbn.isValid('978.0306406157'), isFalse);
      expect(isbn.isValid('９７８０３０６４０６１５７'), isFalse);
    },
  );

  test('rejects an empty string and a value over the 256 code point cap', () {
    expect(isbn.isValid(''), isFalse);
    expect(isbn.isValid('   '), isFalse);
    expect(isbn.isValid('9' * 257), isFalse);
  });

  test(
    'formats as 13 digits with no hyphens, and does not check the digits',
    () {
      expect(isbn.format('978-92-95055-12-4'), '9789295055124');
      expect(isbn.format('978-0-306-40615-7'), '9780306406157');
      expect(isbn.format('9780306406158'), '9780306406158');
      expect(isbn.format('9770306406157'), '9770306406157');
    },
  );

  test(
    'parses to the 13-digit canonical form, and does not check the digits',
    () {
      expect(isbn.parse('978 92 95055 12 4'), '9789295055124');
      expect(isbn.parse('978-92-95055-12-4'), '9789295055124');
      expect(isbn.parse('9770306406157'), '9770306406157');
    },
  );

  test(
    'format and parse raise invalid_input (R1) for ISBN-10 and for empty',
    () {
      expect(
        () => isbn.format('0306406152'),
        _error(isbn.ErrorKind.invalidInput, 'isbn.R1'),
      );
      expect(
        () => isbn.parse('030640615X'),
        _error(isbn.ErrorKind.invalidInput, 'isbn.R1'),
      );
      expect(
        () => isbn.format(''),
        _error(isbn.ErrorKind.invalidInput, 'isbn.R1'),
      );
    },
  );

  test('gets the canonical form, prefix and check digit', () {
    final a = isbn.getInfo('9780306406157');
    expect(a.canonical, '9780306406157');
    expect(a.prefix, '978');
    expect(a.checkDigit, '7');

    final b = isbn.getInfo('9791032305690');
    expect(b.canonical, '9791032305690');
    expect(b.prefix, '979');
    expect(b.checkDigit, '0');

    final c = isbn.getInfo('978-92-95055-12-4');
    expect(c.canonical, '9789295055124');
    expect(c.checkDigit, '4');
  });

  test('gives check digit 0 when the weighted sum is a multiple of 10', () {
    expect(isbn.getInfo('9780000000040').checkDigit, '0');
  });

  test('a wrong prefix is R3, a wrong digit is R4', () {
    expect(
      () => isbn.getInfo('9770306406157'),
      _error(isbn.ErrorKind.invalidInput, 'isbn.R3'),
    );
    expect(
      () => isbn.getInfo('9780306406158'),
      _error(isbn.ErrorKind.invalidCheckDigit, 'isbn.R4'),
    );
    expect(
      () => isbn.getInfo(''),
      _error(isbn.ErrorKind.invalidInput, 'isbn.R1'),
    );
  });
}
