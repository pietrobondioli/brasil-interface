import 'package:brasil_interface/legal_process.dart' as legal_process;
import 'package:test/test.dart';

/// An `invalid_input` error from [fn] that names [rule] and starts its message
/// with the spec id.
Matcher invalidInput(String fn, String rule) => throwsA(
  isA<legal_process.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', legal_process.ErrorKind.invalidInput)
      .having((e) => e.function, 'function', fn)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.message, 'message', startsWith(fn)),
);

void main() {
  test(
    'isValid accepts a number with correct check digits, plain or masked',
    () {
      expect(legal_process.isValid('0122386-69.2025.1.00.0000'), isTrue);
      expect(legal_process.isValid('01223866920251000000'), isTrue);
    },
  );

  test('isValid accepts the r = 0 and r = 1 alternative check digits (R5)', () {
    expect(legal_process.isValid('0000073-01.2025.8.26.0000'), isTrue);
    expect(legal_process.isValid('0000086-00.2025.8.26.0000'), isTrue);
    expect(legal_process.isValid('0000060-99.2025.8.26.0000'), isTrue);
  });

  test('isValid rejects a wrong check digit, a wrong shape and garbage', () {
    expect(legal_process.isValid('0122386-70.2025.1.00.0000'), isFalse);
    expect(legal_process.isValid('0122386-69.2025.1.00.000'), isFalse);
    expect(legal_process.isValid('0122386/69.2025.1.00.0000'), isFalse);
    expect(legal_process.isValid('0122386-69.2025.1.00.000a'), isFalse);
    expect(legal_process.isValid(''), isFalse);
  });

  test(
    'format gives the NNNNNNN-DD.AAAA.J.TR.OOOO mask without checking DD',
    () {
      expect(
        legal_process.format('01223866920251000000'),
        '0122386-69.2025.1.00.0000',
      );
      expect(
        legal_process.format('0122386-70.2025.1.00.0000'),
        '0122386-70.2025.1.00.0000',
      );
    },
  );

  test(
    'format raises invalid_input with rule R1 for a value of the wrong shape',
    () {
      expect(
        () => legal_process.format('0122386/69.2025.1.00.0000'),
        invalidInput('legalProcess.format', 'legalProcess.R1'),
      );
      expect(
        () => legal_process.format('1234'),
        invalidInput('legalProcess.format', 'legalProcess.R1'),
      );
    },
  );

  test(
    'generate gives 20 digits with correct check digits, plain or masked',
    () {
      final plain = RegExp(r'^[0-9]{20}$');
      final masked = RegExp(
        r'^[0-9]{7}-[0-9]{2}\.[0-9]{4}\.[0-9]\.[0-9]{2}\.[0-9]{4}$',
      );
      for (var i = 0; i < 100; i++) {
        final p = legal_process.generate();
        expect(plain.hasMatch(p), isTrue);
        expect(legal_process.isValid(p), isTrue);
        final m = legal_process.generate(formatted: true);
        expect(masked.hasMatch(m), isTrue);
        expect(legal_process.isValid(m), isTrue);
      }
    },
  );

  test('parse gives the 20 digits and checks the shape only', () {
    expect(
      legal_process.parse('0122386-69.2025.1.00.0000'),
      '01223866920251000000',
    );
    expect(
      legal_process.parse('0122386-70.2025.1.00.0000'),
      '01223867020251000000',
    );
    expect(
      () => legal_process.parse('0122386-69.2025.1.00.000'),
      invalidInput('legalProcess.parse', 'legalProcess.R1'),
    );
  });

  test('getInfo splits the parts and keeps leading zeros', () {
    final info = legal_process.getInfo('0122386-69.2025.1.00.0000');
    expect(info.sequence, '0122386');
    expect(info.checkDigits, '69');
    expect(info.year, '2025');
    expect(info.branch, '1');
    expect(info.court, '00');
    expect(info.unit, '0000');
  });

  test('getInfo names R4 when the mod 97 check is not 1', () {
    expect(
      () => legal_process.getInfo('01223866820251000000'),
      throwsA(
        isA<legal_process.BrasilInterfaceException>()
            .having(
              (e) => e.kind,
              'kind',
              legal_process.ErrorKind.invalidCheckDigit,
            )
            .having((e) => e.function, 'function', 'legalProcess.getInfo')
            .having((e) => e.rule, 'rule', 'legalProcess.R4'),
      ),
    );
  });

  test('getInfo checks the shape first, with rule R1', () {
    expect(
      () => legal_process.getInfo('0122386'),
      invalidInput('legalProcess.getInfo', 'legalProcess.R1'),
    );
  });
}
