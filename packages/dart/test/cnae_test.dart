import 'package:brasil_interface/cnae.dart' as cnae;
import 'package:test/test.dart';

Matcher _error(cnae.ErrorKind kind, String fn, String rule) => throwsA(
  isA<cnae.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.function, 'function', fn)
      .having((e) => e.rule, 'rule', rule),
);

final String _capOk = '4929902${' ' * 249}';

void main() {
  test('accepts seven digits or the printed form, with spaces anywhere', () {
    for (final v in [
      '4929902',
      '4929-9/02',
      ' 4929902 ',
      '49 29902',
      '4929 -9/ 02',
      '9700500',
      _capOk,
    ]) {
      expect(cnae.isValid(v), isTrue, reason: v);
    }
  });

  test(
    'rejects a code outside the table, a wrong count and a stray character',
    () {
      for (final v in [
        '0111300',
        '0000000',
        '',
        '   ',
        '492990',
        '49299022',
        '49.29902',
        '4929-9-02',
        '4929-9/0',
        '4929x02',
        '\uFF14\uFF19\uFF12\uFF19\uFF19\uFF10\uFF12',
        '4929\n902',
        '4929.9x2',
        '$_capOk ',
      ]) {
        expect(cnae.isValid(v), isFalse, reason: v);
      }
    },
  );

  test('a value over 256 code points is false, never a throw', () {
    expect(cnae.isValid('4' * 257), isFalse);
    expect(cnae.get('4' * 257), isNull);
  });

  test('get returns the record as the source serves it', () {
    final info = cnae.get('4929-9/02')!;
    expect(info.code, '4929902');
    expect(
      info.description,
      'TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE '
      'FRETAMENTO, INTERMUNICIPAL, INTERESTADUAL E INTERNACIONAL',
    );
  });

  test('get keeps the trailing space of a description as served', () {
    expect(
      cnae.get('5611205')!.description,
      'BARES E OUTROS ESTABELECIMENTOS ESPECIALIZADOS EM SERVIR BEBIDAS, COM '
      'ENTRETENIMENTO ',
    );
  });

  test('get is null for a code outside the table and a malformed value', () {
    expect(cnae.get('0111300'), isNull);
    expect(cnae.get('49.29902'), isNull);
    expect(cnae.get(''), isNull);
  });

  test('format gives the printed form and parse the seven digits', () {
    expect(cnae.format('4929902'), '4929-9/02');
    expect(cnae.format('4929-9/02'), '4929-9/02');
    expect(cnae.format('0000000'), '0000-0/00');
    expect(cnae.parse('4929-9/02'), '4929902');
    expect(cnae.parse('\u00A04929 902\u00A0'), '4929902');
    expect(cnae.parse(_capOk), '4929902');
  });

  test('names the rule a bad value breaks, in the order of R6', () {
    const cases = {
      '49.29902': 'cnae.R3',
      '49.29-9-02': 'cnae.R3',
      '4929-9-02': 'cnae.R3',
      '4929-9/0': 'cnae.R3',
      '4929_902': 'cnae.R3',
      '4929x02': 'cnae.R1',
      '4929É02': 'cnae.R1',
      '\uFF14\uFF19\uFF12\uFF19\uFF19\uFF10\uFF12': 'cnae.R1',
      '4929\n902': 'cnae.R1',
      '492990': 'cnae.R1',
      '': 'cnae.R1',
    };
    cases.forEach((v, rule) {
      expect(
        () => cnae.parse(v),
        _error(cnae.ErrorKind.invalidInput, 'cnae.parse', rule),
        reason: v,
      );
      expect(
        () => cnae.format(v),
        _error(cnae.ErrorKind.invalidInput, 'cnae.format', rule),
        reason: v,
      );
    });
    expect(
      () => cnae.parse('$_capOk '),
      _error(cnae.ErrorKind.invalidInput, 'cnae.parse', 'cnae.R1'),
    );
  });
}
