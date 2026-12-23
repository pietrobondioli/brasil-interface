import 'package:brasil_interface/iban.dart' as iban;
import 'package:test/test.dart';

const String valid = 'BR1800360305000010009795493C1';
const String holderZero = 'BR4500360305000010009795493C0';
const String typeOne = 'BR450036030500001000979549311';

Matcher _error(iban.ErrorKind kind, String rule) => throwsA(
  isA<iban.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('iban.')),
);

void main() {
  test('accepts a valid Brazilian IBAN, grouped or not, in any case', () {
    expect(iban.isValid(valid), isTrue);
    expect(iban.isValid('BR18 0036 0305 0000 1000 9795 493C 1'), isTrue);
    expect(iban.isValid('br1800360305000010009795493c1'), isTrue);
    expect(iban.isValid('BR9200000000000010000000001C1'), isTrue);
  });

  test('accepts any ASCII account type and holder', () {
    expect(iban.isValid(holderZero), isTrue);
    expect(iban.isValid(typeOne), isTrue);
  });

  test('rejects a wrong check pair and a bad mod-97', () {
    expect(iban.isValid('BR9800360305000010009795493C1'), isFalse);
    expect(iban.isValid('BR0000360305000010009795493C1'), isFalse);
    expect(iban.isValid('BR0100360305000010009795493C1'), isFalse);
    expect(iban.isValid('BR1800360305000020009795493C1'), isFalse);
  });

  test('rejects another country, a wrong length, a dotted value', () {
    expect(iban.isValid('PT1800360305000010009795493C1'), isFalse);
    expect(iban.isValid('BR1800360305000010009795493'), isFalse);
    expect(iban.isValid('BR1800360305000010009795493C10'), isFalse);
    expect(iban.isValid('BR18.0036.0305.0000.1000.9795.493C.1'), isFalse);
    expect(iban.isValid(''), isFalse);
  });

  test('format groups the canonical form in fours', () {
    expect(
      iban.format('br1800360305000010009795493c1'),
      'BR18 0036 0305 0000 1000 9795 493C 1',
    );
  });

  test('parse gives the 29-character canonical form', () {
    expect(iban.parse('BR18 0036 0305 0000 1000 9795 493C 1'), valid);
  });

  test('another country is iban.R2 and a wrong length is iban.R1', () {
    expect(
      () => iban.format('PT1800360305000010009795493C1'),
      _error(iban.ErrorKind.invalidInput, 'iban.R2'),
    );
    expect(
      () => iban.parse('BR1800360305000010009795493'),
      _error(iban.ErrorKind.invalidInput, 'iban.R1'),
    );
    expect(
      () => iban.getInfo(''),
      _error(iban.ErrorKind.invalidInput, 'iban.R1'),
    );
  });

  test('getInfo gives the ispb, branch, account, account type and holder', () {
    final info = iban.getInfo('BR9200000000000010000000001C1');
    expect(info.ispb, '00000000');
    expect(info.branch, '00001');
    expect(info.account, '0000000001');
    expect(info.accountType, 'C');
    expect(info.holder, '1');
    expect(iban.getInfo(holderZero).holder, '0');
    expect(iban.getInfo(typeOne).accountType, '1');
  });

  test(
    'getInfo names iban.R3 for a pair out of range, R4 for a bad mod-97',
    () {
      expect(
        () => iban.getInfo('BR0000360305000010009795493C1'),
        _error(iban.ErrorKind.invalidCheckDigit, 'iban.R3'),
      );
      expect(
        () => iban.getInfo('BR9800360305000010009795493C1'),
        _error(iban.ErrorKind.invalidCheckDigit, 'iban.R4'),
      );
    },
  );
}
