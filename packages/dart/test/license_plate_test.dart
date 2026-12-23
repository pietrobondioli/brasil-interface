import 'package:brasil_interface/license_plate.dart' as license_plate;
import 'package:test/test.dart';

Matcher _error(license_plate.ErrorKind kind, String rule) => throwsA(
  isA<license_plate.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule),
);

void main() {
  test('accepts both formats, with separators and in lower case', () {
    expect(license_plate.isValid('ABC1D23'), isTrue);
    expect(license_plate.isValid('ABC1234'), isTrue);
    expect(license_plate.isValid('ABC-1234'), isTrue);
    expect(license_plate.isValid(' ABC1D23 '), isTrue);
    expect(license_plate.isValid('abc1d23'), isTrue);
  });

  test('rejects a wrong length, a letter in a digit place, and symbols', () {
    expect(license_plate.isValid('ABC123'), isFalse);
    expect(license_plate.isValid('ABC12345'), isFalse);
    expect(license_plate.isValid('ABC1DE3'), isFalse);
    expect(license_plate.isValid('AB1C234'), isFalse);
    expect(license_plate.isValid('ABC.1234'), isFalse);
    expect(license_plate.isValid('ABC1Ç23'), isFalse);
    expect(license_plate.isValid('ABC١D23'), isFalse);
    expect(license_plate.isValid(''), isFalse);
  });

  test('formats legacy with a hyphen and keeps Mercosul', () {
    expect(license_plate.format('ABC1234'), 'ABC-1234');
    expect(license_plate.format('ABC 1234'), 'ABC-1234');
    expect(license_plate.format('abc1d23'), 'ABC1D23');
  });

  test('format names the rule of the characters or the layout it breaks', () {
    expect(
      () => license_plate.format('ABC/1234'),
      _error(license_plate.ErrorKind.invalidInput, 'licensePlate.R2'),
    );
    expect(
      () => license_plate.format('abc/1234'),
      _error(license_plate.ErrorKind.invalidInput, 'licensePlate.R2'),
    );
    expect(
      () => license_plate.format('ABC1Ç23'),
      _error(license_plate.ErrorKind.invalidInput, 'licensePlate.R3'),
    );
    expect(
      () => license_plate.format('AB1C234'),
      _error(license_plate.ErrorKind.invalidInput, 'licensePlate.R4'),
    );
    expect(
      () => license_plate.format('ABC123'),
      _error(license_plate.ErrorKind.invalidInput, 'licensePlate.R1'),
    );
    expect(
      () => license_plate.format(''),
      _error(license_plate.ErrorKind.invalidInput, 'licensePlate.R1'),
    );
  });

  test('a symbol gives R2 even after a non-Latin letter', () {
    expect(
      () => license_plate.format('ÇABC/1234'),
      _error(license_plate.ErrorKind.invalidInput, 'licensePlate.R2'),
    );
  });

  test('getFormat names the format of a valid plate', () {
    expect(license_plate.getFormat('ABC1D23').format, 'mercosul');
    expect(license_plate.getFormat('ABC-1234').format, 'legacy');
    expect(
      license_plate.getFormat('ABC1234').toString(),
      'LicensePlateFormat(format: legacy)',
    );
  });

  test('getFormat raises invalid_input with the rule that fails', () {
    expect(
      () => license_plate.getFormat('ABC1DE3'),
      _error(license_plate.ErrorKind.invalidInput, 'licensePlate.R4'),
    );
    expect(
      () => license_plate.getFormat('ABC123'),
      _error(license_plate.ErrorKind.invalidInput, 'licensePlate.R1'),
    );
  });

  test('convertToMercosul turns the 2nd digit into a letter (R10)', () {
    expect(license_plate.convertToMercosul('ABC1234'), 'ABC1C34');
    expect(license_plate.convertToMercosul('ABC-1234'), 'ABC1C34');
    expect(license_plate.convertToMercosul('ABC1034'), 'ABC1A34');
    expect(license_plate.convertToMercosul('ABC1934'), 'ABC1J34');
  });

  test('convertToMercosul leaves a Mercosul plate unchanged (R11)', () {
    expect(license_plate.convertToMercosul('abc1d23'), 'ABC1D23');
  });

  test('convertToMercosul raises invalid_input with the rule that fails', () {
    expect(
      () => license_plate.convertToMercosul(''),
      _error(license_plate.ErrorKind.invalidInput, 'licensePlate.R1'),
    );
    expect(
      () => license_plate.convertToMercosul('ABC1DE3'),
      _error(license_plate.ErrorKind.invalidInput, 'licensePlate.R4'),
    );
  });

  test('generates a plate of each format that passes isValid (R13)', () {
    final mercosul = license_plate.generate();
    expect(mercosul, matches(RegExp(r'^[A-Z]{3}[0-9][A-Z][0-9]{2}$')));
    expect(license_plate.isValid(mercosul), isTrue);

    final legacy = license_plate.generate(
      plateFormat: license_plate.PlateFormat.legacy,
    );
    expect(legacy, matches(RegExp(r'^[A-Z]{3}[0-9]{4}$')));
    expect(license_plate.isValid(legacy), isTrue);
  });

  test('generates the masked form when formatted is true', () {
    expect(
      license_plate.generate(
        formatted: true,
        plateFormat: license_plate.PlateFormat.legacy,
      ),
      matches(RegExp(r'^[A-Z]{3}-[0-9]{4}$')),
    );
    expect(
      license_plate.generate(formatted: true),
      matches(RegExp(r'^[A-Z]{3}[0-9][A-Z][0-9]{2}$')),
    );
  });

  test('parse gives the canonical form with no mask (R14)', () {
    expect(license_plate.parse('abc-1d23'), 'ABC1D23');
    expect(license_plate.parse('ABC-1234'), 'ABC1234');
    expect(license_plate.parse(' abc 1234 '), 'ABC1234');
  });

  test('parse names the rule it breaks (R1 to R4)', () {
    const kind = license_plate.ErrorKind.invalidInput;
    expect(
      () => license_plate.parse('ABC/1234'),
      _error(kind, 'licensePlate.R2'),
    );
    expect(
      () => license_plate.parse('ABC1Ç23'),
      _error(kind, 'licensePlate.R3'),
    );
    expect(
      () => license_plate.parse('ABC123'),
      _error(kind, 'licensePlate.R1'),
    );
    expect(
      () => license_plate.parse('ABC1DE3'),
      _error(kind, 'licensePlate.R4'),
    );
  });

  test('a symbol outranks a non-ASCII letter, as in ts (R2 before R3)', () {
    const kind = license_plate.ErrorKind.invalidInput;
    for (final check in [license_plate.format, license_plate.parse]) {
      expect(() => check('ABÇ!D23'), _error(kind, 'licensePlate.R2'));
      expect(() => check('ABÇ1D2'), _error(kind, 'licensePlate.R3'));
    }
  });
}
