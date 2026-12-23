import 'package:brasil_interface/service_item.dart' as service_item;
import 'package:test/test.dart';

void main() {
  test('accepts the subitems with a wording, with a space inside and at the '
      'ends', () {
    expect(service_item.isValid('1.01'), isTrue);
    expect(service_item.isValid('40.01'), isTrue);
    expect(service_item.isValid('1.03'), isTrue);
    expect(service_item.isValid(' 1.02 '), isTrue);
    expect(service_item.isValid('1. 02'), isTrue);
  });

  test(
    'rejects a vetoed subitem, a leading zero, an item out of range, a wrong '
    'shape and a stray character',
    () {
      expect(service_item.isValid('3.01'), isFalse);
      expect(service_item.isValid('01.01'), isFalse);
      expect(service_item.isValid('41.01'), isFalse);
      expect(service_item.isValid('1.1'), isFalse);
      expect(service_item.isValid('1.0100'), isFalse);
      expect(service_item.isValid('1-01'), isFalse);
      expect(service_item.isValid('1.0a'), isFalse);
      expect(service_item.isValid('\uFF11.\uFF10\uFF11'), isFalse);
      expect(service_item.isValid('1.01.'), isFalse);
    },
  );

  test('returns false, not an error, for a value over 256 code points', () {
    expect(service_item.isValid('1.01${' ' * 253}'), isFalse);
  });

  test('returns the subitem with the wording in force', () {
    final info = service_item.get('1.01');
    expect(info, isNotNull);
    expect(info!.code, '1.01');
    expect(info.description, 'Análise e desenvolvimento de sistemas.');
    expect(service_item.get(' 1.02 ')!.description, 'Programação.');
    expect(
      service_item.get('1.03')!.description,
      startsWith('Processamento, armazenamento ou hospedagem'),
    );
  });

  test(
    'gives null for a vetoed subitem, a wrong shape and an empty string',
    () {
      expect(service_item.get('3.01'), isNull);
      expect(service_item.get('01.01'), isNull);
      expect(service_item.get('41.01'), isNull);
      expect(service_item.get(''), isNull);
    },
  );
}
