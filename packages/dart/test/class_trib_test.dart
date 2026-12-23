import 'package:brasil_interface/class_trib.dart' as class_trib;
import 'package:test/test.dart';

void main() {
  test('accepts the six digits of a code, with spaces at any place and at the '
      'ends', () {
    expect(class_trib.isValid('000001'), isTrue);
    expect(class_trib.isValid(' 410999 '), isTrue);
    expect(class_trib.isValid('41 0999'), isTrue);
    expect(class_trib.isValid('000006'), isTrue);
  });

  test('rejects a code not on the page, a wrong length, a hyphen, a dot, a '
      'letter and an empty value', () {
    expect(class_trib.isValid('000007'), isFalse);
    expect(class_trib.isValid('999999'), isFalse);
    expect(class_trib.isValid('000-001'), isFalse);
    expect(class_trib.isValid('000.001'), isFalse);
    expect(class_trib.isValid('00001'), isFalse);
    expect(class_trib.isValid('0000\u00e91'), isFalse);
    expect(class_trib.isValid(''), isFalse);
  });

  test('returns the record of a code, with its CST', () {
    final info = class_trib.get('550029');
    expect(info, isNotNull);
    expect(info!.code, '550029');
    expect(info.description, 'Zona de Processamento de Exportação');
    expect(info.cst, '550');
    expect(info.validFrom, '2026-01-01');
    expect(info.validUntil, isNull);
    expect(class_trib.get('41 0999')?.code, '410999');
  });

  test('keeps an ended code valid, with its end date', () {
    expect(class_trib.isValid('220001'), isTrue);
    expect(class_trib.get('220001')?.validUntil, '2026-01-01');
  });

  test('gives null for an unknown code and for a malformed key', () {
    expect(class_trib.get('000007'), isNull);
    expect(class_trib.get('000-001'), isNull);
    expect(class_trib.get('0' * 257), isNull);
  });
}
