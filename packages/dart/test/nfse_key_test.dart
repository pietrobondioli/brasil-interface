import 'package:brasil_interface/nfse_key.dart' as nfse_key;
import 'package:test/test.dart';

const _valid = '35503082299999999000191000000000012326100000045674';
const _alnum = '35503082212ABC34501DE350000000000001260700001A1B23';
const _cpf = '355030821000529982247250000000000001260700001A1B22';
const _series = '3550308229999999900019100000000001232610A000145678';
const _guide = '31062001251235800000112230000000173023019580208160';

Matcher _error(nfse_key.ErrorKind kind, String fn, String rule) => throwsA(
  isA<nfse_key.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.function, 'function', fn)
      .having((e) => e.rule, 'rule', rule),
);

void main() {
  test('accepts CNPJ, alphanumeric-CNPJ, CPF, letter-series, spaced and '
      'lower-case keys with the check digit right', () {
    expect(nfse_key.isValid(_valid), isTrue);
    expect(nfse_key.isValid(_alnum), isTrue);
    expect(nfse_key.isValid(_cpf), isTrue);
    expect(nfse_key.isValid(_series), isTrue);
    expect(nfse_key.isValid(_alnum.toLowerCase()), isTrue);
    expect(
      nfse_key.isValid('${_valid.substring(0, 7)} ${_valid.substring(7)}'),
      isTrue,
    );
  });

  test('rejects a wrong check digit, a wrong length, the NFS prefix, an empty '
      'string, or a bad federal identifier', () {
    expect(nfse_key.isValid(_guide), isFalse);
    expect(nfse_key.isValid('NFS$_valid'), isFalse);
    expect(nfse_key.isValid(_valid.substring(0, 49)), isFalse);
    expect(nfse_key.isValid(''), isFalse);
    expect(
      nfse_key.isValid('${_valid.substring(0, 8)}3${_valid.substring(9)}'),
      isFalse,
    );
    expect(
      nfse_key.isValid('${_cpf.substring(0, 12)}A${_cpf.substring(13)}'),
      isFalse,
    );
    expect(
      nfse_key.isValid('355030821123529982247250000000000001260700001A1B20'),
      isFalse,
    );
  });

  test('returns false, not an error, for a value over 256 code points', () {
    expect(nfse_key.isValid('1' * 257), isFalse);
  });

  test('parses to the 50-character canonical form without checking the check '
      'digit (R11)', () {
    expect(nfse_key.parse(_valid), _valid);
    expect(
      nfse_key.parse('${_valid.substring(0, 7)} ${_valid.substring(7)}'),
      _valid,
    );
    expect(nfse_key.parse(_guide), _guide);
    expect(nfse_key.parse(_alnum.toLowerCase()), _alnum);
  });

  test('names the rule each wrong shape breaks: length R1, a symbol R2, a '
      'letter or digit in a wrong place R4, a bad federal identifier R5', () {
    const fn = 'nfseKey.parse';
    expect(
      () => nfse_key.parse('${_valid}0'),
      _error(nfse_key.ErrorKind.invalidInput, fn, 'nfseKey.R1'),
    );
    expect(
      () => nfse_key.parse('NFS$_valid'),
      _error(nfse_key.ErrorKind.invalidInput, fn, 'nfseKey.R1'),
    );
    expect(
      () => nfse_key.parse('1' * 257),
      _error(nfse_key.ErrorKind.invalidInput, fn, 'nfseKey.R1'),
    );
    expect(
      () => nfse_key.parse('${_valid.substring(0, 7)}-${_valid.substring(7)}'),
      _error(nfse_key.ErrorKind.invalidInput, fn, 'nfseKey.R2'),
    );
    expect(
      () => nfse_key.parse('A${_valid.substring(1)}'),
      _error(nfse_key.ErrorKind.invalidInput, fn, 'nfseKey.R4'),
    );
    expect(
      () => nfse_key.parse('${_valid.substring(0, 8)}3${_valid.substring(9)}'),
      _error(nfse_key.ErrorKind.invalidInput, fn, 'nfseKey.R5'),
    );
    expect(
      () => nfse_key.parse('${_cpf.substring(0, 12)}A${_cpf.substring(13)}'),
      _error(nfse_key.ErrorKind.invalidInput, fn, 'nfseKey.R5'),
    );
    expect(
      () =>
          nfse_key.parse('355030821123529982247250000000000001260700001A1B20'),
      _error(nfse_key.ErrorKind.invalidInput, fn, 'nfseKey.R5'),
    );
  });

  test(
    'reads the fields of a valid key, with the year read as 20AA (R9, R10)',
    () {
      final info = nfse_key.getInfo(_valid);
      expect(info.municipalityCode, '3550308');
      expect(info.environment, '2');
      expect(info.federalIdKind, '2');
      expect(info.federalId, '80449521000160');
      expect(info.number, '0000000000123');
      expect(info.yearMonth, '2026-10');
      expect(info.series, '00000');
      expect(info.randomCode, '4567');
      expect(info.checkDigit, '4');
      final alnum = nfse_key.getInfo(_alnum);
      expect(alnum.federalId, '12ABC34501DE35');
      expect(alnum.series, '00001');
      expect(alnum.randomCode, 'A1B2');
      expect(alnum.checkDigit, '3');
      expect(nfse_key.getInfo(_cpf).federalIdKind, '1');
    },
  );

  test('getInfo throws invalid_check_digit (R8) for a wrong check digit and '
      'invalid_input (R5) for a bad federal identifier', () {
    expect(
      () => nfse_key.getInfo(_guide),
      _error(
        nfse_key.ErrorKind.invalidCheckDigit,
        'nfseKey.getInfo',
        'nfseKey.R8',
      ),
    );
    expect(
      () => nfse_key.getInfo(
        '355030821123529982247250000000000001260700001A1B20',
      ),
      _error(nfse_key.ErrorKind.invalidInput, 'nfseKey.getInfo', 'nfseKey.R5'),
    );
  });
}
