import 'package:brasil_interface/nbs.dart' as nbs;
import 'package:test/test.dart';

Matcher _error(nbs.ErrorKind kind, String fn, String rule) => throwsA(
  isA<nbs.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.function, 'function', fn)
      .having((e) => e.rule, 'rule', rule),
);

void main() {
  test('accepts the codes of the table, with the dots, without them, and with '
      'spaces at the ends', () {
    expect(nbs.isValid('1.0101.11.00'), isTrue);
    expect(nbs.isValid('101011100'), isTrue);
    expect(nbs.isValid(' 1 0101.11.00\n'), isTrue);
    expect(nbs.isValid('1.0101..11.00'), isTrue);
  });

  test('rejects a heading row, a code outside the table, a disputed code and a '
      'wrong shape', () {
    expect(nbs.isValid('1.0101.2'), isFalse);
    expect(nbs.isValid('1.0101.99.00'), isFalse);
    expect(nbs.isValid('1.0402.11.10'), isFalse);
    expect(nbs.isValid('1.0402.11.11'), isFalse);
    expect(nbs.isValid('2.0101.11.00'), isFalse);
    expect(nbs.isValid('1.0101.11'), isFalse);
    expect(nbs.isValid('1-0101-11-00'), isFalse);
    expect(nbs.isValid('\uFF11.0101.11.00'), isFalse);
    expect(nbs.isValid(''), isFalse);
  });

  test('returns false, not an error, for a value over 256 code points', () {
    expect(nbs.isValid('1' * 257), isFalse);
  });

  test('returns the code and the title of a code', () {
    final info = nbs.get('1.0101.11.00');
    expect(info, isNotNull);
    expect(info!.code, '101011100');
    expect(
      info.title,
      'Serviços de construção de edificações residenciais de um e dois '
      'pavimentos',
    );
    expect(
      nbs.get('1.2003.24.00')!.title,
      'Serviços de instalação de maquinários, equipamentos, instrumentos e '
      'aparelhos médico-hospitalares, óticos e de precisão',
    );
  });

  test('gives null for a heading row, a disputed code, a wrong shape and an '
      'empty string', () {
    expect(nbs.get('1.0101.2'), isNull);
    expect(nbs.get('1.0402.11.90'), isNull);
    expect(nbs.get('2.0101.11.00'), isNull);
    expect(nbs.get(''), isNull);
    expect(nbs.get('1' * 257), isNull);
  });

  test('formats as N.NNNN.NN.NN; nbs.R1 for a value of the wrong shape', () {
    expect(nbs.format('101011100'), '1.0101.11.00');
    expect(nbs.format(' 1.0101.11.00 '), '1.0101.11.00');
    expect(nbs.format('1.0402.11.10'), '1.0402.11.10');
    expect(
      () => nbs.format('1.0101.11'),
      _error(nbs.ErrorKind.invalidInput, 'nbs.format', 'nbs.R1'),
    );
    expect(
      () => nbs.format('2.0101.11.00'),
      _error(nbs.ErrorKind.invalidInput, 'nbs.format', 'nbs.R1'),
    );
    expect(
      () => nbs.format('1' * 257),
      _error(nbs.ErrorKind.invalidInput, 'nbs.format', 'nbs.R1'),
    );
  });

  test(
    'returns the nine-digit canonical form and does not check the table',
    () {
      expect(nbs.parse('1.0101.11.00'), '101011100');
      expect(nbs.parse('1.0402.11.10'), '104021110');
      expect(
        () => nbs.parse('2.0101.11.00'),
        _error(nbs.ErrorKind.invalidInput, 'nbs.parse', 'nbs.R1'),
      );
    },
  );
}
