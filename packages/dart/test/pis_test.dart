import 'package:brasil_interface/pis.dart' as pis;
import 'package:test/test.dart';

void main() {
  test('accepts masked and bare forms and rejects all zeros', () {
    expect(pis.isValid('100.27230.88-8'), isTrue);
    expect(pis.isValid('10027230880'), isFalse);
    expect(pis.isValid('00000000000'), isFalse);
  });

  test('formats the 11 digits as ddd.ddddd.dd-d', () {
    expect(pis.format('10027230888'), '100.27230.88-8');
  });

  test('generates values that pass isValid and are never all zeros', () {
    expect(pis.isValid(pis.generate()), isTrue);
    expect(pis.generate(), isNot('00000000000'));
  });
}
