import 'package:brasil_interface/currency.dart' as currency;
import 'package:test/test.dart';

Matcher _error(String rule) => throwsA(
  isA<currency.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', currency.ErrorKind.invalidInput)
      .having((e) => e.rule, 'rule', rule),
);

void main() {
  test('parse gives the canonical form of a display amount', () {
    expect(currency.parse(r'R$ 1.234,56'), '1234.56');
    expect(currency.parse('1.234,56'), '1234.56');
    expect(currency.parse(r'R$ 1234567,89'), '1234567.89');
    expect(currency.parse(r'R$ 0,50'), '0.50');
    expect(currency.parse(r'R$ 00,00'), '0.00');
    expect(currency.parse('  R\$ 12,00\t'), '12.00');
  });

  test('parse rejects another shape under R20', () {
    for (final bad in [r'R$1.234,56', '1234.56', r'R$ 0,5', r'R$ 1,234']) {
      expect(() => currency.parse(bad), _error('currency.R20'));
    }
  });

  test('parse rejects misplaced thousands dots under R21', () {
    for (final bad in ['12.34,56', r'R$ 1.2345,67', '1.23.4,56']) {
      expect(() => currency.parse(bad), _error('currency.R21'));
    }
  });

  test('parse rejects a sign and a value over the cap under R23', () {
    for (final bad in ['-1,00', r'R$ -1,00', '1' * 300]) {
      expect(() => currency.parse(bad), _error('currency.R23'));
    }
  });
}
