import 'package:brasil_interface/cfop.dart' as cfop;
import 'package:test/test.dart';

Matcher _error(cfop.ErrorKind kind, String fn, String rule) => throwsA(
  isA<cfop.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.function, 'function', fn)
      .having((e) => e.rule, 'rule', rule),
);

void main() {
  test('accepts the codes of the table, with the dot, without it, and with '
      'spaces at the ends', () {
    expect(cfop.isValid('5.102'), isTrue);
    expect(cfop.isValid('5102'), isTrue);
    expect(cfop.isValid(' 5 102 '), isTrue);
    expect(cfop.isValid('1.255'), isTrue);
    expect(cfop.isValid('5.949'), isTrue);
  });

  test('rejects the group rows, the groups 4 and 9, a wrong length, a '
      'fullwidth digit and a stray character', () {
    expect(cfop.isValid('1.100'), isFalse);
    expect(cfop.isValid('5.900'), isFalse);
    expect(cfop.isValid('4.102'), isFalse);
    expect(cfop.isValid('9.102'), isFalse);
    expect(cfop.isValid('5.99'), isFalse);
    expect(cfop.isValid('5.9999'), isFalse);
    expect(cfop.isValid('5,102'), isFalse);
    expect(cfop.isValid('\uFF15.\uFF11\uFF10\uFF12'), isFalse);
    expect(cfop.isValid(''), isFalse);
  });

  test('returns false, not an error, for a value over 256 code points', () {
    expect(cfop.isValid('5' * 257), isFalse);
  });

  test('returns the record of a code: the X.XXX form, the wording in force, '
      'the direction and the destination', () {
    final info = cfop.get('1.101');
    expect(info, isNotNull);
    expect(info!.code, '1.101');
    expect(info.description, 'Compra para industrialização ou produção rural.');
    expect(info.direction, 'inbound');
    expect(info.destination, 'state');

    final outbound = cfop.get('5102');
    expect(outbound!.code, '5.102');
    expect(outbound.direction, 'outbound');
    expect(outbound.destination, 'state');
    expect(cfop.get('2.101')!.destination, 'otherStates');
    expect(cfop.get('3.101')!.destination, 'abroad');
    expect(cfop.get('6.101')!.destination, 'otherStates');
  });

  test('gives the wording in force of 7.667 (Ajuste SINIEF 39/25)', () {
    final info = cfop.get('7.667');
    expect(info!.code, '7.667');
    expect(
      info.description,
      'Saída de combustíveis ou lubrificantes a consumidor ou usuário final.',
    );
    expect(info.direction, 'outbound');
    expect(info.destination, 'abroad');
  });

  test('gives null for a group row, an unknown code, a malformed key and an '
      'empty string', () {
    expect(cfop.get('1.100'), isNull);
    expect(cfop.get('4.102'), isNull);
    expect(cfop.get('5.9999'), isNull);
    expect(cfop.get('5,102'), isNull);
    expect(cfop.get(''), isNull);
    expect(cfop.get('5' * 257), isNull);
  });

  test('formats as X.XXX; R1 for a wrong length or a letter, R2 for another '
      'symbol', () {
    expect(cfop.format('5102'), '5.102');
    expect(cfop.format(' 5 102 '), '5.102');
    expect(cfop.format('9102'), '9.102');
    expect(
      () => cfop.format('510'),
      _error(cfop.ErrorKind.invalidInput, 'cfop.format', 'cfop.R1'),
    );
    expect(
      () => cfop.format('5x02'),
      _error(cfop.ErrorKind.invalidInput, 'cfop.format', 'cfop.R1'),
    );
    expect(
      () => cfop.format('5,102'),
      _error(cfop.ErrorKind.invalidInput, 'cfop.format', 'cfop.R2'),
    );
    expect(
      () => cfop.format('5' * 257),
      _error(cfop.ErrorKind.invalidInput, 'cfop.format', 'cfop.R1'),
    );
  });

  test('returns the 4-digit canonical form and does not check the table', () {
    expect(cfop.parse('5.102'), '5102');
    expect(cfop.parse('9.102'), '9102');
    expect(
      () => cfop.parse('5.9999'),
      _error(cfop.ErrorKind.invalidInput, 'cfop.parse', 'cfop.R1'),
    );
  });
}
