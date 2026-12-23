import 'package:brasil_interface/phone.dart' as phone;
import 'package:test/test.dart';

/// An `invalid_input` error from [fn] that names [rule] and starts its message
/// with the spec id.
Matcher invalidInput(String fn, String rule) => throwsA(
  isA<phone.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', phone.ErrorKind.invalidInput)
      .having((e) => e.function, 'function', fn)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.message, 'message', startsWith(fn)),
);

void main() {
  test('isValid accepts fixed and mobile numbers with separators', () {
    expect(phone.isValid('11 3333-3333'), isTrue);
    expect(phone.isValid('(11) 99999-9999'), isTrue);
    expect(phone.isValid('1133333333'), isTrue);
  });

  test(
    'isValid rejects a bad DDD, a bad subscriber, a plus sign and garbage',
    () {
      expect(phone.isValid('10 99999-9999'), isFalse);
      expect(phone.isValid('11 66666-6666'), isFalse);
      expect(phone.isValid('1199999999'), isFalse);
      expect(phone.isValid('11 99999-999'), isFalse);
      expect(phone.isValid('+55 11 99999-9999'), isFalse);
      expect(phone.isValid(''), isFalse);
      expect(phone.isValid('11 abcd-efgh'), isFalse);
    },
  );

  test('isValid counts the 256 code point cap before the trim', () {
    expect(phone.isValid('${' ' * 244}11 3333-3333'), isTrue);
    expect(phone.isValid('${' ' * 245}11 3333-3333'), isFalse);
  });

  test('format gives the fixed and mobile masks', () {
    expect(phone.format('1133333333'), '11 3333-3333');
    expect(phone.format('(11) 99999-9999'), '11 99999-9999');
  });

  test('format names the failing rule (R2, R1, R4, R5)', () {
    expect(
      () => phone.format('+55 11 99999-9999'),
      invalidInput('phone.format', 'phone.R2'),
    );
    expect(
      () => phone.format('1133333'),
      invalidInput('phone.format', 'phone.R1'),
    );
    expect(
      () => phone.format('11 66666-6666'),
      invalidInput('phone.format', 'phone.R4'),
    );
    expect(
      () => phone.format('1199999999'),
      invalidInput('phone.format', 'phone.R5'),
    );
  });

  test('removeInternationalDialingCode drops +55 and the blanks after it', () {
    expect(
      phone.removeInternationalDialingCode('+55 (11) 99999-9999'),
      '(11) 99999-9999',
    );
    expect(
      phone.removeInternationalDialingCode('  +55  11 3333-3333  '),
      '11 3333-3333',
    );
  });

  test(
    'removeInternationalDialingCode keeps a value without +55, and a bare 55',
    () {
      expect(
        phone.removeInternationalDialingCode(' 11 3333-3333 '),
        '11 3333-3333',
      );
      expect(
        phone.removeInternationalDialingCode('55 11 3333-3333'),
        '55 11 3333-3333',
      );
    },
  );

  test('removeInternationalDialingCode raises R9 when nothing is left', () {
    const fn = 'phone.removeInternationalDialingCode';
    expect(
      () => phone.removeInternationalDialingCode(''),
      invalidInput(fn, 'phone.R9'),
    );
    expect(
      () => phone.removeInternationalDialingCode(' \t '),
      invalidInput(fn, 'phone.R9'),
    );
    expect(
      () => phone.removeInternationalDialingCode('+55'),
      invalidInput(fn, 'phone.R9'),
    );
    expect(
      () => phone.removeInternationalDialingCode('+55  '),
      invalidInput(fn, 'phone.R9'),
    );
  });

  test('generate gives a valid 11 digit mobile number, plain or formatted', () {
    final plain = RegExp(r'^[0-9]{2}9[0-9]{8}$');
    final formatted = RegExp(r'^[0-9]{2} 9[0-9]{4}-[0-9]{4}$');
    for (var i = 0; i < 100; i++) {
      final p = phone.generate();
      expect(plain.hasMatch(p), isTrue);
      expect(phone.isValid(p), isTrue);
      final f = phone.generate(formatted: true);
      expect(formatted.hasMatch(f), isTrue);
      expect(phone.isValid(f), isTrue);
    }
  });

  test('isValidLandline and isValidMobile split by the length (R13, R14)', () {
    expect(phone.isValidLandline('11 3333-3333'), isTrue);
    expect(phone.isValidLandline('11 99999-9999'), isFalse);
    expect(phone.isValidLandline('10 3333-3333'), isFalse);
    expect(phone.isValidMobile('11 99999-9999'), isTrue);
    expect(phone.isValidMobile('11 3333-3333'), isFalse);
    expect(phone.isValidMobile('10 99999-9999'), isFalse);
  });

  test('isValidService takes the CNG series only (R15, R16)', () {
    expect(phone.isValidService('300 123-4567'), isTrue);
    expect(phone.isValidService('900 123-4567'), isTrue);
    expect(phone.isValidService('100 123-4567'), isFalse);
    expect(phone.isValidService('0800 123 4567'), isFalse);
    expect(phone.isValidService('+8001234567'), isFalse);
    expect(phone.isValidService('190'), isFalse);
  });

  test('parse gives the canonical digits and names the rule it breaks', () {
    expect(phone.parse('(11) 99999-9999'), '11999999999');
    expect(phone.parse('10 3333-3333'), '1033333333');
    const fn = 'phone.parse';
    expect(
      () => phone.parse('+55 11 99999-9999'),
      invalidInput(fn, 'phone.R2'),
    );
    expect(() => phone.parse('1133333'), invalidInput(fn, 'phone.R1'));
    expect(() => phone.parse('11 66666-6666'), invalidInput(fn, 'phone.R4'));
    expect(() => phone.parse('1199999999'), invalidInput(fn, 'phone.R5'));
  });
}
