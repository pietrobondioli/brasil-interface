import 'package:brasil_interface/nfe_key.dart' as nfe_key;
import 'package:test/test.dart';

const _valid = '35260711222333000181550010000000011000000013';
const _alnum = '35260712ABC34501DE35550010000000011100000008';
const _cpf = '35260700052998224725550010000000011100000009';
const _spaced = '3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013';
const _wrongDv = '35260711222333000181550010000000011000000014';

Matcher _error(nfe_key.ErrorKind kind, String fn, String rule) => throwsA(
  isA<nfe_key.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.function, 'function', fn)
      .having((e) => e.rule, 'rule', rule),
);

void main() {
  test('accepts numeric, alphanumeric-CNPJ, CPF-issuer, spaced and lower-case '
      'keys with the check digit right (R4, R5)', () {
    expect(nfe_key.isValid(_valid), isTrue);
    expect(nfe_key.isValid(_alnum), isTrue);
    expect(nfe_key.isValid(_cpf), isTrue);
    expect(nfe_key.isValid(_spaced), isTrue);
    expect(nfe_key.isValid(_alnum.toLowerCase()), isTrue);
  });

  test('rejects a wrong check digit, a wrong length, a symbol, a letter in a '
      'digit position and an empty string', () {
    expect(nfe_key.isValid(_wrongDv), isFalse);
    expect(nfe_key.isValid(_valid.substring(0, 43)), isFalse);
    expect(nfe_key.isValid('${_valid}0'), isFalse);
    expect(
      nfe_key.isValid('${_valid.substring(0, 4)}-${_valid.substring(4)}'),
      isFalse,
    );
    expect(nfe_key.isValid('A${_valid.substring(1)}'), isFalse);
    expect(nfe_key.isValid(''), isFalse);
  });

  test('returns false, not an error, for a value over 256 code points', () {
    expect(nfe_key.isValid('1' * 257), isFalse);
  });

  test('formats in groups of four separated by spaces, without checking the '
      'check digit (R8)', () {
    expect(nfe_key.format(_valid), _spaced);
    expect(
      nfe_key.format(_alnum.toLowerCase()),
      '3526 0712 ABC3 4501 DE35 5500 1000 0000 0111 0000 0008',
    );
    expect(
      nfe_key.format('${_valid.substring(0, 43)}4'),
      '${_spaced.substring(0, _spaced.length - 1)}4',
    );
  });

  test('names the rule each wrong shape breaks: length R1, a symbol R2, a '
      'letter or digit in a wrong place R4', () {
    const fn = 'nfeKey.format';
    expect(
      () => nfe_key.format(_valid.substring(0, 43)),
      _error(nfe_key.ErrorKind.invalidInput, fn, 'nfeKey.R1'),
    );
    expect(
      () => nfe_key.format(''),
      _error(nfe_key.ErrorKind.invalidInput, fn, 'nfeKey.R1'),
    );
    expect(
      () => nfe_key.format('1' * 257),
      _error(nfe_key.ErrorKind.invalidInput, fn, 'nfeKey.R1'),
    );
    expect(
      () => nfe_key.parse('${_valid.substring(0, 4)}-${_valid.substring(4)}'),
      _error(nfe_key.ErrorKind.invalidInput, 'nfeKey.parse', 'nfeKey.R2'),
    );
    expect(
      () => nfe_key.parse('A${_valid.substring(1)}'),
      _error(nfe_key.ErrorKind.invalidInput, 'nfeKey.parse', 'nfeKey.R4'),
    );
    expect(
      () => nfe_key.parse('\uff13${_valid.substring(1)}'),
      _error(nfe_key.ErrorKind.invalidInput, 'nfeKey.parse', 'nfeKey.R2'),
    );
  });

  test('parses to the 44-character canonical form without checking the check '
      'digit (R9)', () {
    expect(nfe_key.parse(_spaced), _valid);
    expect(nfe_key.parse(_alnum.toLowerCase()), _alnum);
    expect(nfe_key.parse(_wrongDv), _wrongDv);
  });

  test(
    'reads the fields of a valid key, with the year read as 20AA (R6, R7)',
    () {
      final info = nfe_key.getInfo(_valid);
      expect(info.uf, '35');
      expect(info.yearMonth, '2026-07');
      expect(info.issuer, '11222333000181');
      expect(info.model, '55');
      expect(info.series, '001');
      expect(info.number, '000000001');
      expect(info.emissionType, '1');
      expect(info.numericCode, '00000001');
      expect(info.checkDigit, '3');
      expect(nfe_key.getInfo(_alnum).issuer, '12ABC34501DE35');
      expect(nfe_key.getInfo(_alnum).numericCode, '10000000');
    },
  );

  test('getInfo throws invalid_check_digit (R5) for a wrong check digit and '
      'invalid_input (R1) for a wrong length', () {
    expect(
      () => nfe_key.getInfo(_wrongDv),
      _error(
        nfe_key.ErrorKind.invalidCheckDigit,
        'nfeKey.getInfo',
        'nfeKey.R5',
      ),
    );
    expect(
      () => nfe_key.getInfo(''),
      _error(nfe_key.ErrorKind.invalidInput, 'nfeKey.getInfo', 'nfeKey.R1'),
    );
  });
}
